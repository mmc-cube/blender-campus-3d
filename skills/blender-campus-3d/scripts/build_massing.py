"""Phase 3. Save a lit, camera-ready massing file and render plan + optional four corners."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble import export_model
from campus import build
from layout import load_layout
from render_weather_presets import add_sun, set_solid_world
from scene_tools import camera, configure, render, save


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layout", required=True)
    p.add_argument("--blend", required=True)
    p.add_argument("--preview", required=True)
    p.add_argument("--corners", type=Path)
    p.add_argument(
        "--glb", type=Path, help="Small uncompressed fallback for the offline viewer"
    )
    p.add_argument("--samples", type=int, default=8)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    scene = build(load_layout(args.layout), detail=False, layout_path=args.layout)
    if args.glb:
        export_model(args.glb, draco=False)
    configure(scene, 1600, 1440, args.samples)
    scene.view_settings.view_transform = "AgX"
    set_solid_world(scene, (0.84, 0.91, 1, 1), 0.82)
    add_sun(scene, "MassSun", 3.1, (1, 0.93, 0.82), 3, (-0.66, 0.42, -0.79))
    camera(scene, "MassCam")
    save(scene, args.blend)
    render(scene, args.preview)
    if args.corners:
        configure(scene, 960, 680, args.samples)
        for name, angle in zip(("SW", "SE", "NE", "NW"), (-45, 45, 135, 225)):
            camera(scene, name, angle, 38)
            render(scene, args.corners / (name + ".png"))


if __name__ == "__main__":
    main()
