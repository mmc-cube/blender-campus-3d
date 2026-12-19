"""Package a checked classroom build, without source photos or browser transcripts."""

import argparse
import base64
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

if __package__:
    from . import classroom
else:
    import classroom

START = "00_点击上课.html"
PROMPT = "课堂练习_中轴题.txt"
PLAN = "本次分镜.json"
PRACTICE = "01_核对豆包分镜.html"
GUIDE = """先完整解压到本地，双击 00_点击上课.html。不要在 ZIP 或聊天窗口里预览。
课件内嵌图片和分镜，不依赖网络、脚本或显卡。点击放大，Esc 返回。
标准三维 index.html 与轻量三维 lite.html 需要 WebGL 2。打不开请回到课件。
本次分镜是已校验的 JSON 数据，不代表任何特定模型的原始回答或实测结果。
在 01_核对豆包分镜.html 复制练习题，去豆包聊天发送，粘贴回答并核对。
该练习页需要 JavaScript，只在本机判断中轴题，不能证明回复来自哪个模型。
核对通过时，仅当包内正好是中轴题，才提供已渲染三幕的播放入口。
从源码重做时，用双击_豆包复现.cmd，按 examples/wuxi/豆包复现.md 准备环境。
校园为教学示意模型，不是现场照片、竣工图或实际通行指南。
"""


def picture(path, caption, number, *, width=1920):
    with Image.open(path) as source:
        source.thumbnail((width, width), Image.Resampling.LANCZOS)
        data = io.BytesIO()
        source.convert("RGB").save(
            data, "JPEG", quality=92, optimize=True, subsampling=0
        )
    encoded = base64.b64encode(data.getvalue()).decode("ascii")
    alt = escape(caption)
    # Both views inherit one embedded image. No JS or external image fetch.
    return f"""<figure style="--photo:url(data:image/jpeg;base64,{encoded})">
      <button class="still" popovertarget="pic-{number}" aria-label="放大：{alt}">
        <span role="img" aria-label="{alt}"></span>
      </button>
      <figcaption>{alt}</figcaption>
      <div id="pic-{number}" popover>
        <button popovertarget="pic-{number}" popovertargetaction="hide" aria-label="关闭大图">
          <span role="img" aria-label="{alt}"></span>
        </button>
      </div>
    </figure>"""


def handout(out, plan, text, prompt):
    shots = classroom.parse_plan(text)
    cards = []
    for i, shot in enumerate(shots, 1):
        name = shot["地点"]
        light = shot["光照"]
        camera = classroom.CAMERAS[name]
        weather = classroom.WEATHER[light]
        path = (
            out / f"renders/detail_{camera}.png"
            if weather == "day"
            else out / f"renders/lesson/{i:02}/campus_{weather}.png"
        )
        title = f"{i:02}　{name} · {light}"
        to = f"#shot-{i + 1}" if i < len(shots) else "#practice"
        link = "下一幕 ↓" if i < len(shots) else "分镜练习 ↓"
        cards.append(
            f'<section id="shot-{i}">'
            + picture(path, title, i)
            + f'<a class="next" href="{to}">{link}</a></section>'
        )
    exhibits = []
    by_id = {item["id"]: item for item in plan["buildings"]}
    for view in plan["views"]:
        name = view["name"]
        if not re.fullmatch("[a-zA-Z0-9_]+", name):
            raise ValueError(f"未知机位：{name}")
        note = by_id.get(view.get("feature"), {}).get("basis", "")
        caption = view["caption"] + ("　/　" + note if note else "")
        exhibits.append(
            picture(out / f"renders/previews/{name}.jpg", caption, name, width=1440)
        )
    template = (classroom.ROOT / "web/handout.html").read_text(encoding="utf8")
    return (
        template.replace("<!--SHOTS-->", "\n".join(cards))
        .replace("<!--GALLERY-->", "\n".join(exhibits))
        .replace("<!--PLAN-->", escape(text))
        .replace("<!--PROMPT-->", escape(prompt))
    )


def practice(text, prompt):
    axis = classroom.ASSIGNMENTS["axis"]
    pairs = [(s["地点"], s["光照"]) for s in classroom.parse_plan(text)]
    template = (classroom.ROOT / "web/practice.html").read_text(encoding="utf8")
    config = json.dumps({"axis": axis, "matches": pairs == axis})
    return template.replace("/*CONFIG*/", config).replace(
        "<!--PROMPT-->", escape(prompt)
    )


def package(out, destination):
    out, destination = out.resolve(), destination.absolute()
    if destination.suffix.lower() != ".zip" or destination.exists():
        raise ValueError("请指定不存在的 ZIP 路径，已有文件不会被覆盖")
    plan_file = out / "proofs/lesson.json"
    text = plan_file.read_text(encoding="utf8")
    classroom.parse_plan(text)
    # Validate the scene/blueprint, embedded models and stills before selecting files.
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(classroom.ROOT / "tests/check_delivery.py"),
            str(out),
            str(classroom.LAYOUT),
        ],
        check=True,
    )
    plan = json.loads(classroom.LAYOUT.read_text(encoding="utf-8-sig"))
    prompt = (classroom.HERE / "classroom_prompt.txt").read_text(encoding="utf8")
    page = handout(out, plan, text, prompt)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        tmp = Path(work) / "portable.zip"
        with ZipFile(tmp, "x", compression=ZIP_DEFLATED) as archive:
            archive.writestr(START, page)
            archive.writestr(PRACTICE, practice(text, prompt))
            archive.writestr("上课先读.txt", GUIDE)
            archive.writestr(PROMPT, prompt)
            archive.writestr(PLAN, text)
            for name in ("index.html", "lite.html", "maps/2d_map_labeled.png"):
                archive.write(out / name, name)
        with ZipFile(tmp) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"课堂包校验失败：{bad}")
        with tmp.open("rb") as source, destination.open("xb") as target:
            shutil.copyfileobj(source, target)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="从已生成的无锡学院课堂目录制作离线随身包"
    )
    parser.add_argument("lesson", type=Path)
    parser.add_argument("zip_path", type=Path)
    args = parser.parse_args()
    try:
        saved = package(args.lesson, args.zip_path)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print("PORTABLE_OK:", saved)
