"""
Blender 5.3+ Bright Distortion-Free 2D Orthographic Campus Map Renderer.
Usage:
  blender --background Master.blend --python render_ortho_2d_map.py -- \
    --out campus_2d_ortho.png --width 2400 --height 1600 --bg dark
"""
import bpy
import math
import sys
import argparse
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="Output PNG path")
    p.add_argument("--width", type=int, default=2400)
    p.add_argument("--height", type=int, default=1600)
    p.add_argument("--bg", choices=["dark", "light"], default="dark")
    p.add_argument("--margin", type=float, default=1.12, help="Framing margin multiplier")
    return p.parse_args(argv)


def scene_xy_bounds():
    xs, ys, zs = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if "horizon" in o.name.lower() or "apron" in o.name.lower():
            continue
        for b in o.bound_box:
            v = o.matrix_world @ Vector(b)
            xs.append(v.x); ys.append(v.y); zs.append(v.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def main():
    args = parse_args()
    xmin, xmax, ymin, ymax, zmin, zmax = scene_xy_bounds()
    cx = 0.5 * (xmin + xmax)
    cy = 0.5 * (ymin + ymax)
    span_x = (xmax - xmin) * args.margin
    span_y = (ymax - ymin) * args.margin
    aspect = args.width / float(args.height)
    ortho_w = max(span_x, span_y * aspect)

    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x = args.width
    s.render.resolution_y = args.height
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"

    # Standard bright map color space (avoids AgX darkening on flat 2D maps)
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0.05

    ee = s.eevee
    ee.taa_render_samples = 16
    if hasattr(ee, "use_raytracing"): ee.use_raytracing = False
    if hasattr(ee, "use_shadows"): ee.use_shadows = False

    world = s.world or bpy.data.worlds.new("OrthoMapWorld")
    s.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg_n.inputs["Strength"].default_value = 1.45
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])

    sun_data = bpy.data.lights.new("OrthoSun", type="SUN")
    sun_data.energy = 1.6
    sun_data.color = (1.0, 0.99, 0.96)
    sun_obj = bpy.data.objects.new("OrthoSun", sun_data)
    sun_obj.rotation_euler = (math.radians(15), math.radians(10), math.radians(-25))
    s.collection.objects.link(sun_obj)

    # Backdrop safely below lowest terrain (zmin - 2.0)
    bpy.ops.mesh.primitive_plane_add(size=max(6000.0, ortho_w * 4.0), location=(cx, cy, zmin - 2.0))
    apron = bpy.context.active_object
    apron.name = "OrthoMapBackdrop"
    amat = bpy.data.materials.new("OrthoMapBgMat")
    bsdf = amat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        if args.bg == "dark":
            bsdf.inputs["Base Color"].default_value = (0.004, 0.006, 0.010, 1.0)
        else:
            bsdf.inputs["Base Color"].default_value = (0.94, 0.95, 0.94, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.98
    apron.data.materials.append(amat)

    cam_data = bpy.data.cameras.new("OrthoMapCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_w
    cam_data.clip_start = 1.0
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("OrthoMapCam", cam_data)
    cam_obj.location = (cx, cy, zmax + 500.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    s.collection.objects.link(cam_obj)
    s.camera = cam_obj

    s.render.filepath = args.out
    bpy.ops.render.render(write_still=True)
    print(f"ORTHO_2D_DONE: {args.out} | center=({cx:.1f},{cy:.1f}) | ortho_w={ortho_w:.1f}m | zmin={zmin:.1f}m")


if __name__ == "__main__":
    main()
