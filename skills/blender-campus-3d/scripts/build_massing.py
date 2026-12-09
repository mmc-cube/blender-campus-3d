"""
Phase 2 Gate: Build terrain, roads, plazas, and color-coded white-box massing directly
from campus_layout.json, save massing.blend, and render a top-down + corner verification still.

Usage:
  blender --background --python build_massing.py -- \
    --layout campus_layout.json --blend build/massing.blend --preview build/massing_check.png
"""
import bpy
import bmesh
import json
import math
import sys
import argparse
from mathutils import Vector


CAT_RGB = {
    "land":  (0.88, 0.72, 0.32, 1.0),
    "teach": (0.76, 0.80, 0.84, 1.0),
    "dorm":  (0.84, 0.75, 0.70, 1.0),
    "sport": (0.72, 0.36, 0.28, 1.0),
}

COLLECTIONS = [
    "01_Terrain_Roads",
    "02_Hero_Landmarks",
    "03_Teaching_Zones",
    "04_Dorms_Living",
    "05_Sports_Grounds",
    "06_Foliage_Props",
]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--layout", required=True)
    p.add_argument("--blend", required=True)
    p.add_argument("--preview", required=True)
    return p.parse_args(argv)


def get_mat(name, rgba, rough=0.75):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
    return m


def ensure_collections():
    cols = {}
    root = bpy.context.scene.collection
    for cname in COLLECTIONS:
        c = bpy.data.collections.get(cname) or bpy.data.collections.new(cname)
        if c.name not in root.children:
            root.children.link(c)
        cols[cname] = c
    return cols


def link_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def add_box(name, cx, cy, z0, w, d, h, rot_deg, mat, col):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, z0 + h * 0.5))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, d, h)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_deg))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    link_to(obj, col)
    return obj


def main():
    args = parse_args()
    data = json.load(open(args.layout, "r", encoding="utf-8"))

    # Clean startup scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cols = ensure_collections()

    bounds = data["bounds_m"]
    cx = 0.5 * (bounds["x_min"] + bounds["x_max"])
    cy = 0.5 * (bounds["y_min"] + bounds["y_max"])
    span_x = bounds["x_max"] - bounds["x_min"]
    span_y = bounds["y_max"] - bounds["y_min"]
    zmin = bounds.get("z_min", 0.0)

    # 1. Base ground lawn
    mat_lawn = get_mat("Massing_Lawn", (0.28, 0.42, 0.22, 1.0), rough=0.90)
    add_box("Base_Terrain_Lawn", cx, cy, zmin - 1.0, span_x * 1.15, span_y * 1.15, 1.0, 0.0, mat_lawn, cols["01_Terrain_Roads"])

    # 2. Plazas
    mat_plaza = get_mat("Massing_Plaza", (0.72, 0.72, 0.70, 1.0), rough=0.65)
    for pl in data.get("plazas", []):
        px, py = pl["xy"]
        pw, pd = pl["size_wh"]
        add_box(f"Plaza_{pl['name']}", px, py, pl.get("ground_z", 0.05), pw, pd, 0.15, 0.0, mat_plaza, cols["01_Terrain_Roads"])

    # 3. Roads (simple ribbon segments)
    mat_road = get_mat("Massing_Road", (0.20, 0.21, 0.23, 1.0), rough=0.55)
    for rd in data.get("roads", []):
        pts = rd["points_xy"]
        rw = rd.get("width", 10.0)
        rz = rd.get("ground_z", 0.06)
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]; x1, y1 = pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            seg_len = math.hypot(dx, dy)
            if seg_len < 0.1:
                continue
            ang = math.degrees(math.atan2(dy, dx))
            add_box(f"Road_{rd['name']}_{i}", 0.5*(x0+x1), 0.5*(y0+y1), rz, seg_len, rw, 0.12, ang, mat_road, cols["01_Terrain_Roads"])

    # 4. Color-coded building massing
    for b in data.get("buildings", []):
        cat = b.get("cat", "teach")
        tier = b.get("tier", "standard")
        if tier == "hero":
            col = cols["02_Hero_Landmarks"]
        elif cat == "teach":
            col = cols["03_Teaching_Zones"]
        elif cat == "dorm":
            col = cols["04_Dorms_Living"]
        elif cat == "sport":
            col = cols["05_Sports_Grounds"]
        else:
            col = cols["03_Teaching_Zones"]

        mat = get_mat(f"Massing_{cat}", CAT_RGB.get(cat, (0.8, 0.8, 0.8, 1.0)))
        bx, by = b["xy"]
        bw, bd = b["size_wh"]
        bh = b.get("height", 18.0)
        bz = b.get("ground_z", 0.0)
        rot = b.get("rotation_deg", 0.0)
        add_box(f"Mass_{b['id']}", bx, by, bz, bw, bd, bh, rot, mat, col)

    # Save massing.blend
    bpy.ops.wm.save_as_mainfile(filepath=args.blend)

    # Quick bright top-down preview render
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x = 1600
    s.render.resolution_y = 1000
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "Standard"
    s.eevee.taa_render_samples = 8

    world = bpy.data.worlds.new("MassWorld")
    s.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.95, 0.97, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.2

    sun_d = bpy.data.lights.new("MassSun", type="SUN")
    sun_d.energy = 2.0
    sun_o = bpy.data.objects.new("MassSun", sun_d)
    sun_o.rotation_euler = (math.radians(30), math.radians(15), math.radians(-30))
    s.collection.objects.link(sun_o)

    cam_d = bpy.data.cameras.new("MassCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = max(span_x, span_y * 1.6) * 1.12
    cam_o = bpy.data.objects.new("MassCam", cam_d)
    cam_o.location = (cx, cy, 400.0)
    cam_o.rotation_euler = (0.0, 0.0, 0.0)
    s.collection.objects.link(cam_o)
    s.camera = cam_o

    s.render.filepath = args.preview
    bpy.ops.render.render(write_still=True)
    print(f"MASSING_DONE: blend={args.blend} | preview={args.preview}")


if __name__ == "__main__":
    main()
