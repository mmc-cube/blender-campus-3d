"""Render a true north-up orthographic base and optionally write its exact projection."""

import argparse
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import select_lod
from layout import map_frame
from render_weather_presets import add_sun, clear_lights, set_solid_world
from scene_tools import camera, configure, mesh_bounds, render


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--projection", type=Path)
    p.add_argument("--width", type=int, default=2400)
    p.add_argument("--height", type=int, default=1600)
    p.add_argument("--bg", choices=["dark", "light"], default="dark")
    p.add_argument("--margin", type=float, default=1.12)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    s = bpy.context.scene
    configure(s, args.width, args.height, 16)
    select_lod(False)
    bounds = mesh_bounds(s)
    frame = map_frame(bounds, args.width, args.height, args.margin)
    clear_lights()
    for obj in s.objects:
        if obj.get("backdrop"):
            obj.hide_render = True
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    set_solid_world(s, (1, 1, 1, 1), 0.76)
    light = add_sun(s, "OrthoSun", 2, (1, 0.99, 0.96), 3, (-0.2, 0.3, -1))
    light.data.use_shadow = False
    cx, cy = frame["center"]
    span = args.width * frame["meters_per_px"]
    camera(s, "OrthoMapCam", target=(cx, cy, bounds[5]), span=span)
    bpy.ops.mesh.primitive_plane_add(
        size=4 * max(span, frame["meters_per_px"] * args.height), location=(cx, cy, bounds[4] - 2)
    )
    backdrop = bpy.context.active_object
    mat = bpy.data.materials.new("OrthoBackdrop")
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    emit = nt.nodes.new("ShaderNodeEmission")
    dark = (0.007, 0.024, 0.042, 1)
    emit.inputs["Color"].default_value = dark if args.bg == "dark" else (0.91, 0.94, 0.94, 1)
    nt.links.new(emit.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    backdrop.data.materials.append(mat)
    render(s, args.out)
    if args.projection:
        args.projection.parent.mkdir(parents=True, exist_ok=True)
        args.projection.write_text(json.dumps(frame, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
