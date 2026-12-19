"""Use a chat model's shot list, not its code, to direct an offline Wuxi demo."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPTS = ROOT / "skills/blender-campus-3d/scripts"
LAYOUT = HERE / "campus_layout.json"
CAMERAS = {
    "南门": "South",
    "南门西侧门卫": "SouthGuard",
    "南门东侧门卫": "SouthGuardEast",
    "西大门": "WestGate",
    "东门与实训中心": "EastGate",
    "图书馆至勤学楼": "LibraryNorth",
    "勤学楼": "Qinxue",
    "体育馆": "Gym",
    "梅园餐厅入口": "MeiyuanEntry",
    "主体育场看台": "Grandstand",
    "桃园田径场与运动馆": "Taoyuan",
    "梅园餐厅与学生公寓": "Meiyuan",
    "科教中心与东门新楼": "Science",
    "滨江大礼堂": "Hall",
    "主体育场": "Athletics",
    "图书馆主入口": "LibraryEntry",
    "图书馆临湖面": "Library",
    "大学生活动中心": "Activity",
    "李园学生公寓": "Residence",
}
WEATHER = {"日间": "day", "黄昏": "sunset", "雪景": "snow", "雨夜": "rain_night"}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复的 JSON 字段：{key}")
        result[key] = value
    return result


ASSIGNMENTS = {
    "axis": [("南门", "日间"), ("滨江大礼堂", "黄昏"), ("主体育场", "雪景")],
    "lake": [("图书馆主入口", "日间"), ("南门", "黄昏"), ("图书馆临湖面", "雪景")],
}


def parse_plan(text, assignment=None):
    """Accept plain JSON or a single Markdown fence, never evaluate model text."""
    if len(text) > 8192:
        raise ValueError("分镜过长。请只保留一个 JSON 对象。")
    text = text.lstrip("\ufeff").strip()
    fenced = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE
    )
    data = json.loads(
        fenced.group(1) if fenced else text, object_pairs_hook=unique_fields
    )
    if not isinstance(data, dict) or set(data) != {"shots"}:
        raise ValueError("只接受包含 shots 的对象")
    items = data["shots"]
    if not isinstance(items, list) or not 1 <= len(items) <= 6:
        raise ValueError("shots 必须是 1 至 6 个镜头的数组")
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict) or set(item) != {"地点", "光照"}:
            raise ValueError(f"镜头 {i} 仅允许“地点”和“光照”")
        for key, choices in (("地点", CAMERAS), ("光照", WEATHER)):
            if not isinstance(item[key], str) or item[key] not in choices:
                raise ValueError(f"镜头 {i} 的{key}须从以下选择：{'、'.join(choices)}")
        if item in items[: i - 1]:
            raise ValueError(f"镜头 {i} 与前面重复，请改变地点或光照")
    if assignment:
        expected = ASSIGNMENTS[assignment]
        if len(items) != len(expected):
            raise ValueError(f"{assignment} 课堂题需要 {len(expected)} 个镜头")
        for i, (item, want) in enumerate(zip(items, expected, strict=True), 1):
            if (item["地点"], item["光照"]) != want:
                raise ValueError(
                    f"镜头 {i} 的地点或光照不符合 {assignment} 题意，请核对顺序"
                )
    return items


def write_lesson(out, shots, images):
    template = (ROOT / "web/lesson.html").read_text(encoding="utf8")
    cards = []
    for i, (shot, image) in enumerate(zip(shots, images, strict=True), 1):
        caption = escape(shot["地点"] + " · " + shot["光照"])
        target, label = (i + 1, "下一幕 ↓") if i < len(shots) else (1, "回到开场 ↑")
        href = image.relative_to(out).as_posix()
        cards.append(f"""<section id="shot-{i}">
          <a href="{href}" class="still"><img src="{href}" alt="{caption}"></a>
          <div><small>{i:02} / {len(shots):02}</small><h2>{caption}</h2>
          <a href="#shot-{target}">{label}</a></div></section>""")
    (out / "proofs/lesson.json").write_text(
        json.dumps({"shots": shots}, ensure_ascii=False, indent=2), encoding="utf8"
    )
    page = out / "00_课堂演示.html"
    page.write_text(template.replace("<!--SHOTS-->", "\n".join(cards)), encoding="utf8")
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan", type=Path, required=True, help="聊天模型返回的 UTF-8 JSON 文件"
    )
    parser.add_argument(
        "--check-only", action="store_true", help="只核对分镜，不运行 Blender"
    )
    parser.add_argument(
        "--assignment",
        choices=ASSIGNMENTS,
        help="核对固定课堂题。略去时只验证分镜格式与可用性",
    )
    parser.add_argument("--out", type=Path, default=ROOT / "build/classroom")
    parser.add_argument("--blender", default=os.getenv("BLENDER", "blender"))
    quality = parser.add_mutually_exclusive_group()
    quality.add_argument(
        "--final", action="store_true", help="使用 2880×1800 / 48 采样上限"
    )
    quality.add_argument(
        "--exhibit", action="store_true", help="展映版 3840×2400 / 64 采样上限"
    )
    parser.add_argument("--map", type=Path, help="可选：已与本例校准的正北底图")
    args = parser.parse_args()
    try:
        if args.plan.stat().st_size > 32768:
            raise ValueError("只接受简短的 UTF-8 分镜文件")
        shots = parse_plan(args.plan.read_text(encoding="utf-8-sig"), args.assignment)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(f"未开始构建，请修正分镜：{error}")
    for i, item in enumerate(shots, 1):
        print(f"{i}. {item['地点']} / {item['光照']}", flush=True)
    if args.check_only:
        return
    out = args.out.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("输出目录必须为空，请用 --out 指定新目录，已有成果不会被覆盖")
    blender = shutil.which(args.blender)
    if not blender:
        parser.error("未找到 Blender，请用 --blender 指定可执行文件")
    blender = str(Path(blender).resolve())
    if args.exhibit:
        width, height, samples = "3840", "2400", "64"
    elif args.final:
        width, height, samples = "2880", "1800", "48"
    else:
        width, height, samples = "1440", "900", "12"
    options = [
        "--engine",
        "cycles",
        "--width",
        width,
        "--height",
        height,
        "--samples",
        samples,
    ]

    def run(*command):
        subprocess.run(list(map(str, command)), cwd=ROOT, check=True)

    python = [sys.executable, "-B"]
    base = [blender, "-b", "--factory-startup", "--python-exit-code", "1"]
    source = ["--map", args.map.resolve()] if args.map else []
    run(
        *python,
        SCRIPTS / "build_campus.py",
        "--layout",
        LAYOUT,
        "--blender",
        blender,
        "--web",
        "--out",
        out,
        *options,
        *source,
    )
    images = []
    for i, item in enumerate(shots, 1):
        view = CAMERAS[item["地点"]]
        preset = WEATHER[item["光照"]]
        if preset == "day":
            # Preserve the west-facing library entrance's calibrated day light.
            image = out / f"renders/detail_{view}.png"
        else:
            folder = out / f"renders/lesson/{i:02}"
            run(
                *base,
                out / "models/Master.blend",
                "-P",
                SCRIPTS / "render_weather_presets.py",
                "--",
                "--out-dir",
                folder,
                "--camera",
                view,
                "--presets",
                preset,
                *options,
            )
            image = folder / f"campus_{preset}.png"
        images.append(image)
    page = write_lesson(out, shots, images)
    run(*base, "-P", ROOT / "tests/blender_smoke.py", "--", out)
    run(*python, ROOT / "tests/check_delivery.py", out, LAYOUT)
    print("CLASSROOM_OK:", page)


if __name__ == "__main__":
    main()
