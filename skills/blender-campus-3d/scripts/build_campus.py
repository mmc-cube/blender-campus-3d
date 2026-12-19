"""One command from a measured plan to a Blender master, GLB, proofs and maps."""

import argparse
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

from layout import load_layout
from map_labels import labeled_map, sheet
from PIL import Image
from verify_layout_overlay import load_cn_font, overlay

SCRIPTS = Path(__file__).resolve().parent


def verify_glb(path, data, draco=True):
    with path.open("rb") as f:
        magic, version, size, length, chunk = struct.unpack("<4sIII4s", f.read(20))
        if (magic, version, size, chunk) != (b"glTF", 2, path.stat().st_size, b"JSON"):
            raise ValueError("Invalid GLB header")
        doc = json.loads(f.read(length))
    ids = {n.get("extras", {}).get("campus_id") for n in doc["nodes"] if "mesh" in n}
    missing = {b["id"] for b in data["buildings"]} - ids
    if (
        missing
        or ("KHR_draco_mesh_compression" in doc.get("extensionsUsed", [])) != draco
    ):
        raise ValueError(
            f"Unexpected GLB compression or missing campus IDs: {path}, {missing}"
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--layout", type=Path, default=Path("examples/wuxi/campus_layout.json")
    )
    p.add_argument("--out", type=Path, default=Path("build"))
    p.add_argument("--map", help="Optional local, calibrated reference image")
    p.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    p.add_argument("--engine", choices=("eevee", "cycles"), default="eevee")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--width", type=int, default=2400)
    p.add_argument("--height", type=int, default=1500)
    p.add_argument(
        "--web", action="store_true", help="Also assemble the standalone Three.js page"
    )
    args = p.parse_args()
    if not shutil.which(args.blender):
        p.error("Blender not found. Set BLENDER or use --blender <path-to-executable>")
    if min(args.samples, args.width, args.height) < 1:
        p.error("Width, height and samples must be positive")
    web = SCRIPTS.parents[2] / "web"
    if args.web and (
        not shutil.which("node")
        or any(
            not (web / "node_modules" / name).is_dir() for name in ("three", "esbuild")
        )
    ):
        p.error(
            "Install the viewer dependencies first: npm ci --prefix web --ignore-scripts"
        )
    load_cn_font(18)
    data = load_layout(args.layout)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def blender(script, *options, scene=None):
        cmd = [args.blender, "-b", "--factory-startup", "--python-exit-code", "1"]
        if scene:
            cmd.append(scene)
        cmd += ["-P", SCRIPTS / script, "--", *options]
        print("Building:", script, flush=True)
        subprocess.run(list(map(str, cmd)), check=True)

    models, maps, proofs, renders = [
        out / folder for folder in ("models", "maps", "proofs", "renders")
    ]
    previews = renders / "previews"
    for directory in (models, maps, proofs, previews):
        directory.mkdir(exist_ok=True, parents=True)
    overlay(data, args.map).save(proofs / "verify_layout_phase1.png")
    corners = proofs / "massing"
    master, model = models / "Master.blend", models / "campus_draco.glb"
    portable = models / "campus.glb"
    lite = models / "massing.glb"
    blender(
        "build_massing.py",
        "--layout",
        args.layout.resolve(),
        "--blend",
        proofs / "massing.blend",
        "--glb",
        lite,
        "--preview",
        proofs / "massing_top.png",
        "--corners",
        corners,
    )
    sheet(
        [corners / (key + ".png") for key in ("SW", "SE", "NE", "NW")],
        proofs / "massing_corners.png",
        ["西南", "东南", "东北", "西北"],
    )
    blender(
        "assemble.py",
        "--layout",
        args.layout.resolve(),
        "--blend",
        master,
        "--glb",
        model,
        "--plain-glb",
        portable,
    )
    verify_glb(lite, data, draco=False)
    verify_glb(model, data)
    verify_glb(portable, data, draco=False)
    blender(
        "render_ortho_2d_map.py",
        "--out",
        maps / "2d_map.png",
        "--projection",
        maps / "map_projection.json",
        "--width",
        2400,
        "--height",
        1900,
        scene=master,
    )
    labeled_map(data, maps)
    with Image.open(maps / "2d_map_labeled.png") as image:
        image.convert("RGB").save(
            previews / "map.jpg", quality=94, subsampling=0, optimize=True
        )
    views = [v["name"] for v in data.get("views", [])]
    blender(
        "render_weather_presets.py",
        "--out-dir",
        renders,
        "--width",
        args.width,
        "--height",
        args.height,
        "--engine",
        args.engine,
        "--samples",
        args.samples,
        "--views",
        ",".join(views),
        scene=master,
    )
    sheet(
        [
            renders / ("campus_" + name + ".png")
            for name in ("morning", "sunset", "snow", "rain_night")
        ],
        renders / "weather.png",
        ["清晨晴空", "金色黄昏", "冬日雪景", "灯火雨夜"],
    )
    if views:
        sheet(
            [renders / ("detail_" + name + ".png") for name in views],
            renders / "details.png",
            [v.get("caption", v["name"]) for v in data["views"]],
        )
    cover = renders / ("detail_" + views[0] + ".png" if views else "campus_morning.png")
    with Image.open(cover) as image:
        image.thumbnail((880, 550), Image.Resampling.LANCZOS)
        image.convert("RGB").save(previews / "cover.jpg", quality=88, optimize=True)
    for view in data.get("views", []):
        # Keep full PNGs separate from the single-file viewer and static portfolio.
        with Image.open(renders / f"detail_{view['name']}.png") as image:
            image.thumbnail((1920, 1440), Image.Resampling.LANCZOS)
            image.convert("RGB").save(
                previews / (view["name"] + ".jpg"), quality=92, optimize=True
            )
    if args.web:
        subprocess.run(
            ["node", web / "build.mjs", out, args.layout.resolve()], check=True
        )
    print("Completed:", out)


if __name__ == "__main__":
    main()
