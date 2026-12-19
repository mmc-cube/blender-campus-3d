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
        check(o.get("evidence_note") == b["basis"], f"Missing model note: {b['id']}")
        check(
            math.dist(o.location[:2], b["xy"]) < 0.001, f"Stale coordinates: {b['id']}"
        )
        z, top = limits(o)
        check(abs(z - b.get("ground_z", 0)) < 0.01 and top > z, f"{b['id']} at {z}")
        check(not o.data.validate(), f"Mesh errors: {b['id']}")
        check(o.get("evidence_note") == b.get("basis"), f"Lost caveat: {b['id']}")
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
    # A calibrated mast must survive both LODs. Keep the portico opening
    # through the entire depth of the archway on the common platform.
    check(abs(limits(lib)[1] - 60) < 0.15, "Missing or truncated mast")
    annex = scene.objects["LIB_ANNEX"]
    check(abs(limits(annex)[1] - 10.4) < 0.2, "Wrong annex silhouette")
    connector = scene.objects["CONN_LIB"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    axis = connector.matrix_world.to_3x3() @ Vector((0, 1, 0))
    for x in (-2.7, -1.2, 0, 1.2, 2.7):
        for z in (0.6, 1.66, 2.23):
            start = connector.matrix_world @ Vector((x, -8, z))
            hit, loc, _, _, wall, _ = scene.ray_cast(
                depsgraph, start, axis, distance=16
            )
            check(not hit, f"Archway blocked by {wall} at {loc}")
    for x in (-12.3, -11.8, 11.9, 12.34, 12.8):
        for y in (-3.86, 3.86):
            start = connector.matrix_world @ Vector((x, y, 9))
            hit, loc, _, _, obj, _ = scene.ray_cast(
                depsgraph, start, Vector((0, 0, -1)), distance=2.2
            )
            check(
                hit and obj in (lib, connector, annex),
                f"Uncovered end of arcade {x, y}, {loc}",
            )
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
        hatch, _, _, face = gate.ray_cast(
            Vector((side * 54.25 + 0.08, -8, 1.4)), Vector((0, 1, 0))
        )
        check(
            hatch
            and gate.data.materials[gate.data.polygons[face].material_index].name
            == "Gate_Officer",
            "South service window is obstructed",
        )
        west = scene.objects["WEST_GATE"]
        for x in (10.85, 13.45, 16.32, 18.2, 19.4):
            for z in (0.32, 1.6, 3.75):
                a = west.matrix_world @ Vector((side * x, -16, z))
                direction = west.matrix_world.to_3x3() @ Vector((0, 1, 0))
                hit, loc, _, _, obj, _ = scene.ray_cast(
                    depsgraph, a, direction, distance=22
                )
                check(not hit, f"West opening blocked: {side * x}, {z}, {obj}, {loc}")
    paving = scene.objects["Water_Plazas_Roads"]
    terrain = scene.objects["Campus_Base"]
    check(not terrain.data.validate(), "Invalid terrain after excavating water")
    # A downward ray on each side alone misses a paper-thin lawn wall left
    # between touching Boolean cuts. Test below grade across each join too.
    for lake in data["waters"]:
        if "surface_z" not in lake:
            continue
        ring = lake["points_xy"]
        for j in lake.get("open_edges", []):
            a, b = Vector(ring[j]), Vector(ring[(j + 1) % len(ring)])
            u = (b - a).normalized()
            across = Vector((u.y, -u.x, 0))
            center = ((a + b) / 2).to_3d()
            for s in (-1, 1):
                start = center + s * across
                hit, pos, _, obj_index = paving.ray_cast(
                    start + Vector((0, 0, -0.09)), Vector((0, 0, -1))
                )
                check(
                    hit
                    and abs(pos.z - lake["surface_z"]) < 0.01
                    and paving.data.materials[
                        paving.data.polygons[obj_index].material_index
                    ].name
                    == "Water",
                    f"Recessed water missing {lake['name']}: {pos}",
                )
                check(
                    not terrain.ray_cast(
                        start + Vector((0, 0, -0.6)), -s * across, distance=2
                    )[0],
                    f"Submerged wall at {lake['name']}: {j}",
                )
    terrace = next(p for p in data["plazas"] if p.get("quay"))
    x, y = terrace["xy"]
    w, d = terrace["size_wh"]
    for lo, hi in terrace["quay"]["flights"]:
        t = math.radians((lo + hi) / 2)
        levels = []
        for k in (0.40, 0.415, 0.421, 0.427, 0.433, 0.439, 0.445, 0.451, 0.457, 0.48):
            origin = Vector((x + w * k * math.cos(t), y + d * k * math.sin(t), 1.95))
            hit, pos, normal, _, obj, _ = scene.ray_cast(
                depsgraph, origin, Vector((0, 0, -1)), distance=4
            )
            check(
                hit and obj == paving and normal.z > 0.95,
                f"Bad quay surface {k}: {obj}/{pos}",
            )
            levels.append(pos.z)
        check(
            abs(levels[0] - levels[-1] - terrace["quay"]["drop"]) < 0.012
            and all(
                0.13 < b - a < 0.17 for a, b in zip(levels[:0:-1], levels[-2:0:-1])
            ),
            f"Flat plaza buried the stairs: {levels}",
        )
    # Shared miter at the returning walk: the old rounded end missed the
    # side of the path on a narrow strip around the nominal join.
    for dx in (-0.05, 0, 0.05):
        hit, pos, normal, _ = paving.ray_cast(
            Vector((116.1123 + dx, 92.6249, 0.3)), Vector((0, 0, -1))
        )
        check(
            hit and abs(pos.z - 0.184) < 0.001 and normal.z > 0.99,
            f"Open return walk: {pos}",
        )
    # The hedge steps down outside the annex. A single flat deck or
    # a water gap through the beds fails all three cross-sections.
    for f, expected in ((0.15, 0.131), (0.26, -0.629), (0.69, -1.129)):
        u = 7 + f * (20 - 7)
        hit, pos, norm, face = paving.ray_cast(
            Vector((u, 75 - f, 0.21)), Vector((0, 0, -1))
        )
        check(
            hit and norm.z > 0.95 and abs(pos.z - expected) < 0.01,
            f"Bad planted shelf {f}: {pos}",
        )
    for road in data["roads"]:
        for start, end in road.get("bridges", []):
            a, b = (Vector(road["points_xy"][i]) for i in (start, end))
            x, y = (a + b) * 0.5
            # The crown is a deck, not another path laid on top of a flat shortcut.
            hit, loc, normal, _ = paving.ray_cast(
                Vector((x, y, 1.1)), Vector((0, 0, -1))
            )
            check(
                hit and loc.z > 0.91 and normal.z > 0.95, f"Bridge deck: {road['name']}"
            )
            check(
                not paving.ray_cast(
                    Vector((x, y, 0.36)), Vector((0, 0, -1)), distance=0.24
                )[0],
                f"Duplicate flat path below bridge: {road['name']}",
            )
    for key in ("MEI_3", "SCI"):
        obj = scene.objects[key]
        for x in (-8, 0, 8):
            for y in (-6, 0, 6):
                check(
                    not obj.ray_cast(Vector((x, y, 62)), Vector((0, 0, -1)))[0],
                    f"Filled courtyard: {key}, {x}, {y}",
                )
    check(
        not scene.objects["TRAINING"].ray_cast(
            Vector((-21.5, -4, 18)), Vector((0, 0, -1))
        )[0],
        "Missing southwest chamfer",
    )
    # Both landing recesses, the deck over the road and its supports are
    # model geometry, not a promise of a public gate into either building.
    # The 8.5 m bridge terminates in a 5 m blind recess at the stand.
    # On the outer strips it must meet the west wall, not pass through.
    for y in (-30.08, -22.74):
        for z in (5.32, 6.73, 7.54):
            # The northern strip starts outside the recessed hall wall.
            start = Vector((304.1, y, z))
            if y == -22.74:
                hit, loc, _, _, obj, _ = scene.ray_cast(
                    depsgraph, start, Vector((-1, 0, 0)), distance=2.1
                )
                check(
                    hit and obj.name == "GYM" and abs(loc.x - 303.48) < 0.01,
                    f"Missing north hall reveal: {obj} at {loc}",
                )
            hit, loc, _, _, obj, _ = scene.ray_cast(
                depsgraph, start, Vector((1, 0, 0)), distance=25.3
            )
            check(
                hit and obj.name == "STAND" and abs(loc.x - 326.625) < 0.01,
                f"Gym return or stand jamb mismatch: {obj} at {loc}",
            )
    for y in (-28.2, -26.4, -24.6):
        for z in (5.32, 6.73, 7.54):
            hit, loc, _, _, obj, _ = scene.ray_cast(
                depsgraph, Vector((302, y, z)), Vector((1, 0, 0)), distance=27.4
            )
            check(not hit, f"Gym connector blocked by {obj} at {loc}")
        for x in (302.4, 305.67, 318, 326.8, 329.6):
            hit, loc, _, _, obj, _ = scene.ray_cast(
                depsgraph, Vector((x, y, 6.2)), Vector((0, 0, -1)), distance=1.25
            )
            check(hit and abs(loc.z - 5.12) < 0.01, f"Deck gap ({x},{y}): {obj}, {loc}")
    # At the western seat only the connector owns the finished floor.
    # Cast against the gym alone to also detect coincident slabs under it.
    gym = scene.objects["GYM"]
    for y in (-30.56, -28.2, -25.76, -25.74, -24.5, -22.24):
        for x in (305.06, 305.29, 305.55):
            p = gym.matrix_world.inverted() @ Vector((x, y, 5.2))
            hit, pos, norm, _ = gym.ray_cast(p, Vector((0, 0, -1)))
            check(
                hit and abs(pos.z - 4.69) < 0.01 and norm.z > 0.99,
                f"Missing or doubled bridge bearing at {x}/{y}: {pos}",
            )
    # Check the stand and gallery separately: a coincident top or an
    # overlong slab hidden in the wall would pass a scene-level ray.
    stand, connector = scene.objects["STAND"], scene.objects["CONN_GYM"]
    for x in (326.64, 327.55, 328.44):
        for y in (-30.1, -28.89, -26.4, -23.91, -22.71):
            in_recess = abs(y + 26.4) < 2.5
            point = Vector((x, y, 5.22))
            down = Vector((0, 0, -1))
            hit, loc, _, _ = connector.ray_cast(
                connector.matrix_world.inverted() @ point, down
            )
            check(hit == in_recess, f"Deck enters jamb or misses landing at {point}")
            if in_recess:
                check(abs((connector.matrix_world @ loc).z - 5.12) < 0.002, "Low deck")
                hit, loc, _, _ = stand.ray_cast(
                    stand.matrix_world.inverted() @ point, down
                )
                check(
                    hit and abs((stand.matrix_world @ loc).z - 4.69) < 0.002,
                    f"Stand seat intrudes into deck at {point}",
                )
    for x in (312.4, 314.6, 316.9):
        hit, loc, _, _, obj, _ = scene.ray_cast(
            depsgraph, Vector((x, -36, 4)), Vector((0, 1, 0)), distance=20
        )
        check(not hit, f"Road under gallery blocked: {obj}, {loc}")

    hall = scene.objects["HALL"]
    for x, y, z in (
        (0, 4.69, 26.1),
        (11, 4.69, 23.01),
        (13, 18, 21.46),
        (0, -24, 20.7),
        (22, 4.69, 20.7),
        (-22, 4.69, 20.7),
        (0, 26, 20.7),
    ):
        hit, loc, normal, _ = hall.ray_cast(Vector((x, y, 32)), Vector((0, 0, -1)))
        check(
            hit and abs(loc.z - z) < 0.11 and normal.z > 0.85,
            f"Missing cross roof at {x, y}: {loc}, {normal}",
        )
    for x in (-24.5, 24.5):
        west = scene.objects["WEST_GATE"]
        hit, loc, _, _ = west.ray_cast(Vector((x, 0, 16)), Vector((0, 0, -1)))
        check(hit and abs(loc.z - 12.58) < 0.02, f"Missing raised west bay {x}")
        hit = west.ray_cast(Vector((x, -7, 7.15)), Vector((0, 1, 0)), distance=14)[0]
        check(not hit, f"Blocked west clerestory: {x}")

    print("Scene OK:", filename)

# Recessed screens, not an uninterrupted blank wall in the NW gym view.
gym = scene.objects["GYM"]


def front_sample(obj, origin, direction):
    hit, p, _, f = obj.ray_cast(Vector(origin), Vector(direction))
    return (
        obj.data.materials[obj.data.polygons[f].material_index].name if hit else None,
        p,
    )


hits = [
    front_sample(gym, (-29 + i * 0.05, -2, 11.1), (0, -1, 0))[0] for i in range(296)
]
check(
    "Arena_Louver" in hits
    and "Glass_Arena" in hits
    and hits.count("Arena_Louver") > 55,
    f"Missing return screen below gym fascia: {set(hits)}",
)
for y in [-29.8 + i * 48 * 0.088 for i in range(-4, 5)]:
    mat, pt = front_sample(gym, (-40, y, 11.72), (1, 0, 0))
    check(
        mat == "Arena_Fascia" and pt.x < -31.5,
        f"Missing projecting gym fin at {y}: {mat}, {pt}",
    )
# On the six-storey block a short rise in the white fascia traverses the long
# wing; it must not be a single flat strip all along the elevation.
mei = scene.objects["MEI_1"]
pitch = (19.5 - 0.36) / 6
for i, at in ((2, 0.47), (3, 0.33), (4, 0.48), (5, 0.63)):
    row = [
        front_sample(
            mei, (27.45 - 42.7 * (j + 0.5) / 100, 20, pitch * (i - 0.082)), (0, -1, 0)
        )[0]
        for j in range(100)
    ]
    gap = [j for j, mat in enumerate(row) if mat != "Mei_Ivory"]
    check(
        24 <= len(gap) <= 33 and abs(sum(gap) / len(gap) - 100 * at) < 3,
        f"Mei 1 fascia step {i}: {gap}",
    )

# The two annex arches have different heights, glazing *behind* the
# taper, and canopies projecting beyond it. Check the solids, not labels.
# Probe inside a pane, not along a central mullion or a panel joint.
for angle, rise in ((-90.5, 7.35), (-85.5, 7.49), (-14.5, 4.65), (-9.5, 4.65)):
    radial = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
    for dz, expected in ((-0.44, "Glass_Azure"), (0.45, "Copper_Tile")):
        hit, loc, _, face = annex.ray_cast(
            16 * radial + Vector((0, 0, rise + dz)), -radial
        )
        mat = (
            annex.data.materials[annex.data.polygons[face].material_index].name
            if hit
            else None
        )
        check(mat == expected, f"Wrong annex arch: {angle}/{rise + dz} -> {mat}")
    hit, loc, normal, _ = annex.ray_cast(
        13.7 * radial + Vector((0, 0, 4)), Vector((0, 0, -1))
    )
    check(
        hit and 2.72 < loc.z < 2.8 and normal.z > 0.95,
        f"Missing canopy at {angle}: {loc}",
    )
signs = [obj for obj in gate.children if obj.get("campus_part") == "inscription"]
check(len(signs) == 1, "South gate inscription missing")
sign = signs[0]
corners = [
    gate.matrix_world.inverted() @ sign.matrix_world @ Vector(p) for p in sign.bound_box
]
check(
    abs(
        max(p.z for p in corners) - min(p.z for p in corners) - gate_plan["sign_height"]
    )
    < 0.025
    and all(
        abs(p.x) < gate_plan["stone_wh"][0] / 2 and 0.65 < p.z < gate_plan["stone_top"]
        for p in corners
    ),
    "Clipped gate inscription",
)
check(
    min(p.y for p in corners)
    < -gate_plan["stone_wh"][1] / 2
    < max(p.y for p in corners),
    "Buried or detached gate lettering",
)
for v in signs[0].data.vertices:
    ndc = world_to_camera_view(scene, scene.objects["South"], sign.matrix_world @ v.co)
    check(0.01 < ndc.x < 0.99 and 0.01 < ndc.y < 0.99, "South inscription not in shot")
for key in ("WEST_GATE", "GYM", "MEI_FOOD", "QINXUE"):
    subject = scene.objects[key]
    check(
        any(o.get("campus_part") == "inscription" for o in subject.children),
        f"Missing lettering: {key}",
    )
food = scene.objects["MEI_FOOD"]
for height in (0.71, 1.64, 2.45):
    for y in (0.35, 1.12, 1.87):
        hit, loc, _, facet = food.ray_cast(Vector((-25, y, height)), Vector((1, 0, 0)))
        check(
            hit and abs(loc.x + 18.05) < 0.01,
            f"Dining entrance sealed: {y}, {height}, {loc}",
        )
        check(
            food.data.materials[food.data.polygons[facet].material_index].name
            == "Mei_Vestibule",
            "Missing recessed reveal",
        )
        hit, loc, _, _ = food.ray_cast(Vector((-25, -y, height)), Vector((1, 0, 0)))
        check(hit and loc.x < -21.7, f"Missing right door: {y}, {height}")
west = scene.objects["WEST_GATE"]
# The outer bays are also open obliquely, not just along a normal ray.
for side in (-1, 1):
    eye = Vector((0.15, -25.135, 1.904))
    ray = Vector((side * 22.65, -3, 6.53)) - eye
    check(
        not west.ray_cast(eye, ray.normalized(), distance=ray.length * 1.28)[0],
        f"Opaque upper side bay: {side}",
    )
    mat, _ = front_sample(west, (side * 24, -7, 2), (0, 1, 0))
    check(mat == "West_Glass", f"Missing lower glass: {side}/{mat}")
for y, expected in (
    (-4.7, "Mei_Pier"),
    (4.455, "Mei_Glass"),
    (2.875, "Mei_Glass"),
    (-2.875, "Mei_Glass"),
):
    mat, _ = front_sample(food, (-25, y, 1.8), (1, 0, 0))
    check(mat == expected, f"Wrong dining window group at {y}: {mat}")
board = [o for o in west.children if o.name.startswith("WEST_GATE_Plaque")]
check(len(board) == 1, "Vertical west sign missing")
# Raised strokes must be attached to the plate, but project beyond its face.
letters = [board[0].matrix_local @ v.co for v in board[0].data.vertices]
check(
    all(8.56 < p.x < 9.46 and 1.46 < p.z < 5.70 for p in letters)
    and min(p.y for p in letters) < -3.108 < max(p.y for p in letters) < -3.084,
    "West plaque lettering outside or detached from panel",
)
# The light roof walk lies below the drum collar and above the lake eave.
for a in (-68.3, -42.2, -11.7):
    t = math.radians(a)
    for r in (22.4, 26.5, 29.7):
        mat, pos = front_sample(lib, (r * math.cos(t), r * math.sin(t), 50), (0, 0, -1))
        check(
            mat == "Library_Terrace" and 30.8 < pos.z < 33.0,
            f"Broken roof walk {a}/{r}: {mat} {pos.z}",
        )
# The three lower lights project at the bottom, unlike the fixed lights.
for bay in (138, 142, 150):
    t = math.tau * (bay + 0.5) / 192
    radial = Vector((math.cos(t), math.sin(t), 0))
    depths = []
    for z in (1.43, 2.02):
        mat, pos = front_sample(lib, 36 * radial + Vector((0, 0, z)), -radial)
        check(mat == "Glass_Casement", f"Missing projected light: {bay}/{z}: {mat}")
        depths.append(radial.dot(pos))
    check(0.18 < depths[0] - depths[1] < 0.22, f"Flat or inverted leaf: {depths}")
for bay in (172, 177, 183, 189):
    t = math.tau * (bay + 0.5) / 192
    radial = Vector((math.cos(t), math.sin(t), 0))
    for z, expected in ((3.0, "Glass_Smoke"), (4.1, "Glass_Clear")):
        mat, pos = front_sample(lib, 36 * radial + Vector((0, 0, z)), -radial)
        check(mat == expected, f"Broken spandrel at {bay}/{z}: {mat}")

# Cast from the water side through the tube and its centre: a filled
# disc, missing loop or bracket placed across the walk is not a match.
cx, cy = terrace["xy"]
w, d = terrace["size_wh"]
# Posts 40, 51 and 71 on the 99-bay arc, near the three DSC_1860 marks.
for station in (40, 51, 71):
    a = -118 + 154 * station / 99
    t = math.radians(a)
    p = Vector((cx + w * 0.494 * math.cos(t), cy + d * 0.494 * math.sin(t), -0.53))
    n = Vector((d * math.cos(t), w * math.sin(t), 0)).normalized()
    for dz in (0, 0.333, -0.333):
        mat, pos = front_sample(paving, p + n + Vector((0, 0, dz)), -n)
        check((mat == "Quay_Ring") == bool(dz), f"Rail loop mismatch: {a}/{dz}: {mat}")
        if dz:
            check(0.2 < (pos - p).dot(n) < 0.24, f"Misplaced rail ring: {pos}")
# Test the outer surfaces, not just the presence of a material in the mesh.
# Vertical doors and upright lights must not lean with the flared shell.
for angle, levels, expected in (
    (-21.6, (0.6, 2.1), "Library_Lake_Doors"),
    (-56.7, (0.6, 2.1), "Library_Lake_Doors"),
    (16.4, (0.6, 2.1), "Library_Lake_Doors"),
    (-27.3, (1.66, 5.2), "Glass_"),
    (30.6, (5.12, 7.63), "Glass_"),
    (-21.9, (9.78, 12.72), "Glass_"),
):
    t = math.radians(angle)
    radial = Vector((math.cos(t), math.sin(t), 0))
    radii = []
    for z in levels:
        mat, pos = front_sample(lib, 40 * radial + Vector((0, 0, z)), -radial)
        check(mat and mat.startswith(expected), f"Blocked glazing {angle}/{z}: {mat}")
        radii.append(radial.dot(pos))
    check(abs(radii[0] - radii[1]) < 0.01, f"Leaning glass {angle}: {radii}")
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
