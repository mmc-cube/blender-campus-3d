"""
Reusable Generic Parameterized Campus Architecture Templates (Blender 5.3+ bpy).
Use inside standalone building scripts so peripheral/standard buildings never bloat context.
"""
import bpy
import math
import random


def make_pbr_mat(name, rgba, rough=0.65, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
    return m


def _link(obj, col):
    if col is None:
        return
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_slab_building(
    name,
    xy,
    size_wh,
    height,
    ground_z=0.0,
    rotation_deg=0.0,
    floors=5,
    wall_rgb=(0.62, 0.26, 0.18),
    trim_rgb=(0.88, 0.87, 0.84),
    roof_rgb=(0.70, 0.42, 0.28),
    roof_type="flat",
    collection=None,
):
    """Generic multi-story teaching/dorm slab with recessed window bands and roof parapet."""
    cx, cy = xy
    w, d = size_wh
    mat_wall = make_pbr_mat(f"{name}_Wall", (*wall_rgb, 1.0), rough=0.45)
    mat_trim = make_pbr_mat(f"{name}_Trim", (*trim_rgb, 1.0), rough=0.50)
    mat_glass = make_pbr_mat(f"{name}_Glass", (0.14, 0.24, 0.30, 1.0), rough=0.10, metallic=0.15)
    mat_roof = make_pbr_mat(f"{name}_Roof", (*roof_rgb, 1.0), rough=0.55)

    created = []
    # Main core body
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, height * 0.5))
    body = bpy.context.active_object
    body.name = f"{name}_Body"
    body.scale = (w, d, height)
    body.data.materials.append(mat_wall)
    created.append(body)

    # Window horizontal ribbon bands per floor
    fl_h = height / max(1, floors)
    for fi in range(floors):
        z_mid = (fi + 0.52) * fl_h
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, z_mid))
        win = bpy.context.active_object
        win.name = f"{name}_WinF{fi+1}"
        win.scale = (w * 0.96, d + 0.12, fl_h * 0.52)
        win.data.materials.append(mat_glass)
        created.append(win)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, (fi + 0.08) * fl_h))
        ledge = bpy.context.active_object
        ledge.name = f"{name}_LedgeF{fi+1}"
        ledge.scale = (w + 0.25, d + 0.25, fl_h * 0.12)
        ledge.data.materials.append(mat_trim)
        created.append(ledge)

    # Roof cap
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, height + 0.4))
    roof = bpy.context.active_object
    roof.name = f"{name}_Roof"
    roof.scale = (w + 0.4, d + 0.4, 0.8)
    roof.data.materials.append(mat_roof)
    created.append(roof)

    # Join & place in world coordinates
    bpy.ops.object.select_all(action="DESELECT")
    for o in created:
        o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = name
    body.location = (cx, cy, ground_z)
    body.rotation_euler = (0.0, 0.0, math.radians(rotation_deg))
    _link(body, collection)
    return body


def make_sports_court(
    name,
    xy,
    size_wh=(28.0, 15.0),
    ground_z=0.0,
    outer_rgb=(0.14, 0.48, 0.34),
    inner_rgb=(0.76, 0.32, 0.20),
    collection=None,
):
    """Generic outdoor basketball/tennis court slab."""
    cx, cy = xy
    w, d = size_wh
    mat_out = make_pbr_mat(f"{name}_Out", (*outer_rgb, 1.0), rough=0.42)
    mat_in = make_pbr_mat(f"{name}_In", (*inner_rgb, 1.0), rough=0.40)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, ground_z + 0.06))
    outer = bpy.context.active_object
    outer.name = f"{name}_Outer"
    outer.scale = (w, d, 0.12)
    outer.data.materials.append(mat_out)
    _link(outer, collection)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, ground_z + 0.13))
    inner = bpy.context.active_object
    inner.name = f"{name}_Inner"
    inner.scale = (w * 0.86, d * 0.82, 0.04)
    inner.data.materials.append(mat_in)
    _link(inner, collection)
    return outer, inner


def scatter_trees(points_xyz, seed=42, collection=None):
    """Lightweight procedural stylized trees along avenues/lawns."""
    rng = random.Random(seed)
    mat_trunk = make_pbr_mat("Tree_Trunk", (0.28, 0.20, 0.14, 1.0), rough=0.88)
    leaf_mats = [
        make_pbr_mat("Tree_Leaf_G1", (0.22, 0.44, 0.14, 1.0), rough=0.78),
        make_pbr_mat("Tree_Leaf_G2", (0.30, 0.50, 0.16, 1.0), rough=0.78),
        make_pbr_mat("Tree_Leaf_Au", (0.64, 0.48, 0.14, 1.0), rough=0.78),
    ]
    objs = []
    for idx, (x, y, z) in enumerate(points_xyz):
        h = rng.uniform(5.5, 8.5)
        r = rng.uniform(2.0, 3.2)
        bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.22, depth=h * 0.45, location=(x, y, z + h * 0.225))
        tr = bpy.context.active_object
        tr.name = f"TreeTrunk_{idx}"
        tr.data.materials.append(mat_trunk)
        _link(tr, collection)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x, y, z + h * 0.68))
        cr = bpy.context.active_object
        cr.name = f"TreeCrown_{idx}"
        cr.scale = (1.0, 1.0, rng.uniform(0.82, 1.15))
        cr.data.materials.append(rng.choice(leaf_mats))
        _link(cr, collection)
        objs.extend([tr, cr])
    return objs
