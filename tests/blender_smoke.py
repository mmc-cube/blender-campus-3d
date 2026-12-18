"""After building Wuxi: blender -b --python-exit-code 1 -P tests/blender_smoke.py -- build"""

import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/blender-campus-3d/scripts"))
from building_templates import make_slab_building
from grove import select_lod
from landscape import inside, tree_sites
from layout import boundary, load_layout, outlines

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
data = load_layout(ROOT / "examples/wuxi/campus_layout.json")
ids = {b["id"] for b in data["buildings"]}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def limits(obj):
    z = [(obj.matrix_world @ Vector(v)).z for v in obj.bound_box]
    return min(z), max(z)


# Regression: joining around the body pivot used to sink exactly half the building.
bpy.ops.wm.read_factory_settings(use_empty=True)
for z in (-2.5, 0, 4.75):
    slab = make_slab_building(
        "Slab", (18, 31), (60, 18), 22, ground_z=z, rotation_deg=-32
    )
    bpy.context.view_layer.update()
    bottom, top = limits(slab)
    check(
        abs(bottom - z) < 0.001 and 22 <= top - bottom < 23,
        f"Slab at {z}: {bottom}..{top}",
    )

for filename in ("proofs/massing.blend", "models/Master.blend"):
    bpy.ops.wm.open_mainfile(filepath=str(out / filename))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    check(
        scene.camera is not None and scene.world is not None,
        f"{filename} not renderable",
    )
    check(
        ids == {o.get("campus_id") for o in scene.objects if "campus_id" in o},
        "Missing ID",
    )
    for b in data["buildings"]:
        o = scene.objects[b["id"]]
        check(o.type == "MESH" and len(o.data.polygons) > 0, b["id"])
        check(
            math.dist(o.location[:2], b["xy"]) < 0.001, f"Stale coordinates: {b['id']}"
        )
        z, top = limits(o)
        check(abs(z - b.get("ground_z", 0)) < 0.01 and top > z, f"{b['id']} at {z}")
        check(not o.data.validate(), f"Mesh errors: {b['id']}")
    for x, y in boundary(data):
        p = world_to_camera_view(scene, scene.camera, Vector((x, y, 0)))
        check(0 < p.x < 1 and 0 < p.y < 1, f"Cropped: {filename} {p}")
    lib = scene.objects["LIB"]
    check("Library_Doors" in lib.data.materials, "No modeled library entrance")
    door_slot = lib.data.materials.find("Library_Doors")
    centers = [
        poly.center for poly in lib.data.polygons if poly.material_index == door_slot
    ]
    check(
        centers and all(p.x < -19 and p.y > 0 and p.z > 4 for p in centers),
        "Doors are not on the west plaza landing",
    )
    # Rays through the entrance at eye height above the landing must reach a door,
    # not an uncut cylinder behind a sign or a decorative arch.
    direction = Vector(
        (math.cos(math.radians(161.25)), math.sin(math.radians(161.25)), 0)
    )
    lateral = Vector((-direction.y, direction.x, 0))
    hits = []
    for offset in (-2.5, -1.2, -0.45, 0.45, 1.2, 2.5):
        hit, loc, normal, face = lib.ray_cast(
            direction * 42 + lateral * offset + Vector((0, 0, 6.23)), -direction
        )
        hits.append(hit and lib.data.polygons[face].material_index == door_slot)
    check(sum(hits) >= 4, f"Blocked library doors: {hits}")
    gate = scene.objects["SOUTH_GATE"]
    gate_plan = next(b for b in data["buildings"] if b["id"] == "SOUTH_GATE")
    slot = gate.data.materials.find("Gate_Monument")
    stone_x = [
        gate.data.vertices[i].co.x
        for f in gate.data.polygons
        if f.material_index == slot
        for i in f.vertices
    ]
    check(
        slot >= 0
        and stone_x
        and abs(max(stone_x) - min(stone_x) - gate_plan["stone_wh"][0]) < 0.01,
        "Wrong monument width",
    )
    # The side buildings and each gate post must leave both driveways open.
    for side in (-1, 1):
        # The model shows the retractable screens partly open. Test an actual
        # 1.8 m corridor from the forecourt through the screening and planting.
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for x in (25.25, 25.7, 26.15, 26.6, 27.05):
            for z in (0.43, 1.2, 2.08):
                origin = gate.matrix_world @ Vector((side * x, -12, z))
                hit, loc, _, _, obj, _ = scene.ray_cast(
                    depsgraph, origin, Vector((0, 1, 0)), distance=75
                )
                check(not hit, f"Blocked south walk: {side * x}, {z}, {obj}, {loc}")
        for x in (34, 36, 38, 40, 41):
            hit = gate.ray_cast(Vector((side * x, -15, 1.25)), Vector((0, 1, 0)))[0]
            check(not hit, f"Blocked entrance lane: {side * x}")
        check(
            gate.ray_cast(Vector((side * 54, -12, 2)), Vector((0, 1, 0)))[0],
            "Missing gatehouse",
        )
    print("Scene OK:", filename)
signs = [obj for obj in gate.children if obj.get("campus_part") == "inscription"]
check(len(signs) == 1, "South gate inscription missing")
sign = signs[0]
corners = [
    gate.matrix_world.inverted() @ sign.matrix_world @ Vector(p) for p in sign.bound_box
]
check(
    all(
        abs(p.x) < gate_plan["stone_wh"][0] / 2 and 0.65 < p.z < gate_plan["height"]
        for p in corners
    ),
    "Clipped gate inscription",
)
check(
    min(p.y for p in corners) < -gate_plan["stone_wh"][1] / 2, "Buried gate lettering"
)
for v in signs[0].data.vertices:
    ndc = world_to_camera_view(scene, scene.objects["South"], sign.matrix_world @ v.co)
    check(0.01 < ndc.x < 0.99 and 0.01 < ndc.y < 0.99, "South inscription not in shot")
check("Library_Lake_Doors" in lib.data.materials, "Missing lake-facing doors")
check(
    sum(c.get("campus_part") == "inscription" for c in lib.children) == 2,
    "Stone relief missing",
)
for view in data["views"]:
    cam = scene.objects.get(view["name"])
    check(cam and cam.type == "CAMERA", "Missing camera")
    check(
        cam.get("campus_lighting") == view.get("lighting", "morning"),
        f"Stale lighting: {cam.name}",
    )
    if "eye" in view:
        check(
            cam.data.type == "PERSP" and math.dist(cam.location, view["eye"]) < 1e-3,
            f"View {cam.name}",
        )
        p = world_to_camera_view(scene, cam, Vector(view["target"]))
        check(
            math.dist(p.xy, (0.5, 0.5)) < 0.001 and p.z > 0,
            f"Off-center: {cam.name} {p}",
        )
        if "feature" not in view:
            continue  # Context studies have no single building envelope.
        hero = scene.objects[view["feature"]]
        # Use real vertices, not the empty corners of the oval track and round drum.
        if "focus_material" in view:
            # A detail can intentionally crop the roof or outlying gatehouses.
            slot = hero.data.materials.find(view["focus_material"])
            indices = {
                i
                for poly in hero.data.polygons
                if poly.material_index == slot
                for i in poly.vertices
            }
            check(slot >= 0 and indices, f"Missing camera subject: {cam.name}")
            vertices = [hero.data.vertices[i] for i in indices]
        else:
            vertices = hero.data.vertices
        for vertex in vertices:
            p = world_to_camera_view(scene, cam, hero.matrix_world @ vertex.co)
            check(
                0.01 < p.x < 0.99 and 0.01 < p.y < 0.99,
                f"Detail clipped: {cam.name} {p}",
            )
canopies = bpy.data.collections["Canopies • Render"]
trees = [obj for obj in canopies.objects if obj.name.startswith("Tree")]
check(
    len(trees) == scene["tree_count"] and len({o.data for o in trees}) <= 6,
    "Canopy instancing",
)
for high in (True, False, True):
    select_lod(high)
    check(
        canopies.hide_render != high and scene.objects["Trees_00"].hide_render == high,
        "Double canopy",
    )
check(
    all(
        bpy.data.images.get(s + ".jpg") and bpy.data.images[s + ".jpg"].packed_file
        for s in (
            "concrete_pavement_02",
            "grass_ground",
            "clean_asphalt",
            "granite_tile_03",
            "grey_plaster",
            "sky",
        )
    ),
    "Missing finish maps",
)
points = tree_sites(data)
check(
    len(points) == scene["tree_count"] and points == tree_sites(data),
    "Non-reproducible planting",
)
rings = [ring for b in data["buildings"] for ring in outlines(b)]
for x, y, z in points:
    check(not any(inside((x, y), poly) for poly in rings), f"Tree in building: {x, y}")
check(
    all(not m.filepath or m.packed_file for m in bpy.data.images if m.users),
    "External images",
)
bpy.ops.wm.read_factory_settings(use_empty=True)
result = bpy.ops.import_scene.gltf(filepath=str(out / "models/campus_draco.glb"))
check("FINISHED" in result, "GLB import")
bpy.context.view_layer.update()
scene = bpy.context.scene
check("Studio_Backdrop" not in scene.objects, "Studio plane in GLB")
check(
    "Trees_00" in scene.objects
    and "Tree" not in scene.objects
    and "Shrub" not in scene.objects,
    "Wrong GLB LOD",
)
check(ids <= {o.get("campus_id") for o in scene.objects}, "Incomplete Draco round trip")
specs = [o["crown_specs"] for o in scene.objects if "crown_specs" in o]
check(sum(map(len, specs)) == 6 * len(points), "Missing tree centres for the viewer")
for b in data["buildings"]:
    obj = scene.objects[b["id"]]
    check(
        len(obj.data.polygons) and math.dist(obj.location[:2], b["xy"]) < 0.01, b["id"]
    )
print(f"BLENDER_SMOKE_OK: {len(ids)} features / {len(points)} trees / GLB reimport")
