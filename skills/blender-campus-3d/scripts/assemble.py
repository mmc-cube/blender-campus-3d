"""Construct Master.blend and optional Draco GLB, with stable per-building node IDs."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus import build
from layout import load_layout
from render_weather_presets import lighting
from scene_tools import camera, perspective, save
from surfaces import apply_finishes


def export_model(path, draco=True):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(
            obj.type == "MESH" and obj.visible_get() and not obj.get("backdrop")
        )
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        use_selection=True,
        export_extras=True,
        export_draco_mesh_compression_enable=draco,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=18,
        export_draco_normal_quantization=10,
    )
    if (
        "FINISHED" not in result
        or (b"KHR_draco_mesh_compression" in path.read_bytes()) != draco
    ):
        raise RuntimeError(f"Unexpected glTF compression (draco={draco}) for {path}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layout", required=True)
    p.add_argument("--blend", required=True)
    p.add_argument("--glb")
    p.add_argument(
        "--plain-glb", help="Portable plain GLB for the worker-free offline viewer"
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = load_layout(args.layout)
    scene = build(data, detail=True, layout_path=args.layout)
    if args.glb:
        export_model(args.glb)
    if args.plain_glb:
        export_model(args.plain_glb, draco=False)
    bpy.ops.object.select_all(action="DESELECT")
    apply_finishes()
    lighting(scene, "morning", 2400, 1500, 32, cycles=True)
    for view in data.get("views", []):
        if "eye" in view:
            cam = perspective(scene, view)
        else:
            cam = camera(
                scene,
                view["name"],
                view["azimuth"],
                view["elevation"],
                view["target"],
                view["span"],
            )
        cam["campus_lighting"] = view.get("lighting", "morning")
        cam["caption"] = view.get("caption", view["name"])
    camera(scene, "Campus", -21, 42)
    library = next(
        (b for b in data["buildings"] if b.get("template") == "library"), None
    )
    if library:
        scene["library_light_ring"] = [*library["xy"], library["size_wh"][0] * 0.4]
    save(scene, args.blend)
    print(
        "ASSEMBLED", len(data["buildings"]), "features,", scene["tree_count"], "trees"
    )


if __name__ == "__main__":
    main()
