"""Campus edge, water, pavement and reproducible trees with footprint clearances."""

import itertools
import math
import random
from collections import defaultdict

import bmesh
import bpy
from geometry import Mesh, material, offset_path
from layout import basins, boundary, outlines, quay_profile
from public_space import lakefront, lamps, planters, plaza_detail
from waterfront import bridge, crosswalks, pergola_arc, planted_edge, shoreline


def base(data, col):
    edge = boundary(data)
    z = min([0] + [b.get("ground_z", 0) for b in data["buildings"]])
    m = Mesh()
    m.prism(edge, z - 10, 7, material("Base_Slate", "415563"))
    m.prism(edge, z - 3, 0.58, material("Base_Brass", "d3ab6c"))
    m.line(edge, 1.1, 0.04, material("Edging", "eee6cc"), True, base=0)
    # Do not feed the plinth's overlapping courses to the difference solver.
    m.link("Campus_Plinth", col)
    m = Mesh()
    m.prism(edge, z - 2.42, 2.42 - z, material("Lawn", "97b66c", 0.92))
    terrain = m.link("Campus_Base", col)
    # z_min is a scene bound, not a ground elevation. Cut out sunken fields
    # instead of suspending every other building above a lowered base.
    cuts = [
        (b.get("ground_z", 0), outlines(b))
        for b in data["buildings"]
        if b.get("ground_z", 0) < 0
    ]
    cuts.extend((z - 0.23, [ring]) for z, ring in basins(data.get("waters", [])))
    for level, rings in cuts:
        for ring in rings:
            cutter = Mesh()
            cutter.prism(ring, level, 1 - level, material("Lawn", "97b66c"))
            obj = cutter.link("Excavation", col)
            mod = terrain.modifiers.new("Recess", "BOOLEAN")
            mod.object = obj
            mod.operation = "DIFFERENCE"
            bpy.context.view_layer.objects.active = terrain
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(obj, do_unlink=True)
    return terrain


def pave(data, col, detail):
    m = Mesh()
    shrubs = []
    water = material("Water", "284c48", 0.05, 0.12)
    stone = material("Embankment", "f3e3c4")
    lakes = data.get("waters", [])
    bed = min([0] + [l["surface_z"] - 0.18 for l in lakes if "surface_z" in l])
    for z, ring in basins(lakes):
        m.prism(ring, z - 0.18, 0.18, water)
    for i, lake in enumerate(lakes):
        shape = lake["points_xy"]
        bottom = lake["surface_z"] - 0.18 if "surface_z" in lake else 0
        if "surface_z" not in lake:
            m.prism(shape, 0, 0.055 + i * 0.01, water)
        z = 0.084 + i * 0.006
        joins = sorted(lake.get("open_edges", []))
        if not joins:
            m.line(shape, 0.69, z, stone, True, base=bottom)
        else:
            # Keep shared water edges open instead of putting a kerb across a river.
            for a, b in itertools.pairwise(joins + [joins[0] + len(shape)]):
                bank = (shape + shape)[a + 1 : b + 1]
                if len(bank) > 1:
                    m.line(bank, 0.69, z, stone, base=bottom)
        if detail:
            shoreline(m, lake, shrubs)
    pave_mat = material("Plaza_Stone", "d9cbb8")
    for i, plaza in enumerate(data.get("plazas", [])):
        level = plaza.get("ground_z", 0) + 0.13 + i * 0.001
        surface = pave_mat
        if plaza.get("style") == "lawn":
            surface = material("Lawn_Axis", "8bae52")
        if plaza.get("style") == "gate_apron":
            surface = material("Road_Asphalt", "65727b", 0.77)
            level = 0.241
        if "quay" in plaza:
            poly = plaza["outline_xy"]
            upper, _ = quay_profile(plaza)
            lower = level - plaza["quay"]["drop"]
            m.prism(poly, bed, lower - bed, surface)
            m.line(poly, 0.48, lower + 0.012, stone, True, base=bed)
            m.prism(upper, lower, level - lower, surface)
            lakefront(m, plaza, level, stone, shrubs, detail)
            if "planted_edge" in plaza["quay"]:
                planted_edge(m, plaza, bed, level, shrubs, detail)
            continue
        foundation = bed if plaza.get("style") == "east_landing" else 0
        for poly in outlines(plaza):
            m.prism(poly, foundation, level - foundation, surface)
            if detail and plaza.get("style") == "east_landing":
                # The roadway sits on the paved crossing. No gate arch or guard
                # equipment guessed from the overhead image.
                for a, b in itertools.pairwise(poly + [poly[0]]):
                    if math.dist(a, b) > 30:
                        m.beam((*a, level + 0.07), (*b, level + 0.07), 0.16, stone)
            m.line(poly, 0.84, level + 0.012, stone, True, base=min(0, level))
        if detail:
            plaza_detail(m, plaza, level, stone, shrubs)
    road = material("Road_Asphalt", "65727b", 0.77)
    kerb = material("Sidewalk", "c6c4ba", 0.83)
    line = material("Road_Marking", "fff7d6")
    if detail:
        # A paved apron runs to the entrances without covering the internal gardens.
        for b in data["buildings"]:
            if b.get("template", "slab") != "slab" or b.get("ground_z", 0) != 0:
                continue
            for j, ring in enumerate(outlines(b)):
                m.line(ring, 5.24, 0.097 + j * 0.002, kerb, True, base=0)
                m.line(
                    offset_path(ring, -2.49, True), 0.17, 0.113 + j * 0.002, stone, True
                )
    streets = [
        (r, a, b, (r.get("width", 10) / 2 + 0.62) ** 2)
        for r in data.get("roads", [])
        if r.get("kind") != "walk"
        for a, b in itertools.pairwise(r["points_xy"])
    ]
    gate_aprons = [
        poly
        for pl in data.get("plazas", [])
        if pl.get("style") in ("south_entry", "gate_apron", "east_landing")
        for poly in outlines(pl)
    ]
    for r in data.get("roads", []):
        path, w, z = r["points_xy"], r.get("width", 10), r.get("ground_z", 0)
        walk = r.get("kind") == "walk"
        if walk:
            spans = r.get("bridges", [])
            returning = not spans and path[-1] != path[0] and path[-1] in path[1:-3]
            if returning:
                m.returning_walk(path, w, z + 0.18, kerb, base=min(0, z))
            else:
                m.line(
                    path, w, z + 0.18, kerb, base=min(0, z), gaps={a for a, _ in spans}
                )
                if detail and "terraced_edge" not in r:
                    # Slim granite edging borders along walkways (leaves bridge gaps & returning loops clean).
                    gap_set = {a for a, _ in spans}
                    for side in (-1, 1):
                        rim = offset_path(path, side * (w / 2 + 0.07))
                        m.line(rim, 0.14, z + 0.188, stone, base=min(0, z), gaps=gap_set)
            for a, b in spans:
                midpoint = [(u + v) / 2 for u, v in zip(path[a], path[b])]
                foot = min(
                    [0]
                    + [
                        l["surface_z"] - 0.18
                        for l in lakes
                        if "surface_z" in l and inside(midpoint, l["points_xy"])
                    ]
                )
                bridge(
                    m,
                    path[a],
                    path[b],
                    w,
                    z,
                    detail=detail,
                    foot=foot,
                    pickets=r.get("pickets", False),
                )
            if detail and "terraced_edge" in r:
                # Curved stone courses inside the paved lakeside path, following
                # the measured arc instead of a second guessed circular centre.
                i, j = r["terraced_edge"]
                bend = path[i : j + 1]
                for k in range(4):
                    edge = w / 2 + k * 0.63
                    rim = offset_path(bend, -edge)
                    inner = offset_path(bend, -edge - 0.62)
                    m.prism(rim + inner[::-1], bed, 0.174 - k * 0.027 - bed, kerb)
                    m.line(inner, 0.092, 0.178 - k * 0.027, stone)
            continue
        m.line(path, w + 3, z + 0.205, kerb, base=min(0, z))
        m.line(path, w, z + 0.237, road, base=z + 0.205)
        if detail:
            crosswalks(m, r, z, line)

            # Clip road paint, raised curbs and light poles at junctions, including T-junctions.
            def free(p, road=r):
                if (
                    road.get("approach")
                    and math.dist(p, road["points_xy"][0]) < road["approach"]
                ):
                    return False
                return not any(
                    other is not road and distance2(p, a, b) < gap
                    for other, a, b, gap in streets
                )

            # Precompute zebra crossing centres to drop raised curbs cleanly at pedestrian ramps.
            crossing_pts = []
            for seg_idx, metres in r.get("crossings", []):
                ca, cb = path[seg_idx : seg_idx + 2]
                clen = max(1e-6, math.hypot(cb[0] - ca[0], cb[1] - ca[1]))
                crossing_pts.append(
                    (
                        ca[0] + (cb[0] - ca[0]) * metres / clen,
                        ca[1] + (cb[1] - ca[1]) * metres / clen,
                    )
                )

            def curb_free(p, road=r, crossings=crossing_pts, half_w=w / 2):
                if not free(p, road):
                    return False
                if any(inside(p, poly) for poly in gate_aprons):
                    return False
                # Stay outside cross-street sidewalk zones too, not only carriageway edges.
                if any(
                    other is not road
                    and distance2(p, a, b) < (other.get("width", 10) / 2 + 2.2) ** 2
                    for other, a, b, _ in streets
                ):
                    return False
                # Drop raised curbs neatly around crosswalks so pedestrian ramps stay flush.
                ramp_r2 = (half_w + 3.6) ** 2
                return not any(
                    (p[0] - cx) ** 2 + (p[1] - cy) ** 2 < ramp_r2
                    for cx, cy in crossings
                )

            lamp_runs = []
            for side in (-1, 1):
                pts = offset_path(path, side * (w / 2 - 0.34))
                for a, b in itertools.pairwise(pts):
                    for segment in clear_runs(a, b, free):
                        m.line(segment, 0.135, z + 0.257, line)
                # Raised granite curbstone (z+0.320) & flanking pedestrian sidewalk (z+0.305)
                # with skirts grounded all the way to min(0, z) (0 mm skirt gap anywhere).
                walk_pts = offset_path(path, side * (w / 2 + 0.86))
                curb_pts = offset_path(path, side * (w / 2 + 0.11))
                for (wa, wb), (ka, kb) in zip(
                    itertools.pairwise(walk_pts), itertools.pairwise(curb_pts)
                ):
                    for seg in clear_runs(wa, wb, curb_free):
                        if math.dist(seg[0], seg[-1]) < 2.2:
                            continue
                        m.line(seg, 1.24, z + 0.305, kerb, base=min(0, z))
                        lamp_runs.append((side, seg))
                    for seg in clear_runs(ka, kb, curb_free):
                        if math.dist(seg[0], seg[-1]) < 2.2:
                            continue
                        m.line(seg, 0.22, z + 0.320, stone, base=min(0, z))
            if w >= 7:
                # Seat every cantilever streetlamp directly at exact raised sidewalk z + 0.305.
                lamps(m, r, z + 0.305, free, runs=lamp_runs)
                for j, ((x, y), (a, b)) in enumerate(itertools.pairwise(path)):
                    length = math.hypot(a - x, b - y)
                    for t in range(3, int(length) - 2, 7):
                        if any(
                            abs(t - pos) < 4.4 and j == idx
                            for idx, pos in r.get("crossings", [])
                        ):
                            continue
                        if not all(
                            free((x + (a - x) * u / length, y + (b - y) * u / length))
                            for u in (t - 1.6, t + 1.6)
                        ):
                            continue
                        m.box(
                            x + (a - x) * t / length,
                            y + (b - y) * t / length,
                            z + 0.245,
                            3.2,
                            0.17,
                            0.023,
                            line,
                            math.degrees(math.atan2(b - y, a - x)),
                        )
    if m.faces:
        m.link("Water_Plazas_Roads", col)
    return shrubs


def clear_runs(a, b, free):
    """Sample for cuts, emitting one strip per uninterrupted stretch, not per sample."""
    steps = max(1, math.ceil(math.dist(a, b) / 0.5))
    start = None
    for i in range(steps + 1):
        p = (a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps)
        if free(p):
            if start is None:
                start = p
            last = p
        elif start is not None:
            if start != last:
                yield [start, last]
            start = None
    if start is not None and start != last:
        yield [start, last]


def inside(p, poly):
    x, y = p
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            hit = not hit
    return hit


def distance2(p, a, b):
    x, y = p[0] - a[0], p[1] - a[1]
    u, v = b[0] - a[0], b[1] - a[1]
    t = min(1, max(0, (x * u + y * v) / max(1e-9, u * u + v * v)))
    return (x - t * u) ** 2 + (y - t * v) ** 2


def tree_sites(data, seed=42):
    """Spatially indexed setbacks; candidates on both verges first, then informal groves."""
    rng = random.Random(seed)
    edge = boundary(data)
    cells = defaultdict(list)
    trees = defaultdict(list)

    def cell(p):
        return math.floor(p[0] / 24), math.floor(p[1] / 24)

    def avoid(poly, gap):
        x, y = zip(*poly)
        i, j = cell((min(x) - gap, min(y) - gap))
        u, v = cell((max(x) + gap, max(y) + gap))
        for a in range(i, u + 1):
            for b in range(j, v + 1):
                cells[a, b].append((poly, gap**2))

    def accept(p):
        i, j = cell(p)
        if not inside(p, edge):
            return False
        for poly, limit in cells[i, j]:
            if len(poly) > 2 and inside(p, poly):
                return False
            if any(
                distance2(p, a, b) <= limit for a, b in zip(poly, poly[1:] + poly[:1])
            ):
                return False
        for u in range(i - 1, i + 2):
            for v in range(j - 1, j + 2):
                if any(math.dist(p, t) < 6.6 for t in trees[u, v]):
                    return False
        trees[i, j].append(p)
        return True

    for a, b in zip(edge, edge[1:] + edge[:1]):
        avoid([a, b], 4)
    for item in data.get("plazas", []) + data["buildings"]:
        for poly in outlines(item):
            avoid(poly, 4)
    for lake in data.get("waters", []):
        avoid(lake["points_xy"], 3.5)
        if lake.get("pergola"):
            for p, q in itertools.pairwise(pergola_arc(lake["pergola"])):
                avoid([p, q], 3.6)
    for r in data.get("roads", []):
        for a, b in zip(r["points_xy"], r["points_xy"][1:]):
            avoid(
                [a, b], r.get("width", 10) / 2 + (2.8 if r.get("kind") == "walk" else 4)
            )
    for r in data.get("roads", []):
        if r.get("kind") == "walk":
            continue
        for side in (-1, 1):
            pts = offset_path(r["points_xy"], side * (r.get("width", 10) / 2 + 5.25))
            for (x, y), (u, v) in itertools.pairwise(pts):
                n = max(1, round(math.hypot(u - x, v - y) / 9.5))
                for k in range(n):
                    t = (k + 0.5) / n
                    accept((x + (u - x) * t, y + (v - y) * t))

    for plaza in data.get("plazas", []):
        for p in planters(plaza):
            trees[cell(p)].append(p)
            if plaza.get("axis_border"):
                curb = (p[0] + math.copysign(6.42, p[0] - plaza["xy"][0]), p[1] + 2.1)
                trees[cell(curb)].append(curb)
    x, y = zip(*edge)
    x0, x1, y0, y1 = min(x), max(x), min(y), max(y)
    for _ in range(min(18000, int((x1 - x0) * (y1 - y0) / 113))):
        u, v = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if math.sin(0.04 * u) + math.sin(0.055 * v) > 0.9 and rng.random() < 0.79:
            continue
        accept((u, v))
    # Local canopy controls should not reseed unrelated roads or the north park.
    sites = [
        (u, v, 0)
        for group in trees.values()
        for u, v in group
        if tree_scale(data, (u, v))
    ]
    # Preserve all procedural placements: add the photographed terrace
    # plantings last, above the raised bed, not down on the water plane.
    for i, plaza in enumerate(data.get("plazas", [])):
        for angle in plaza.get("quay", {}).get("trees_deg", []):
            t = math.radians(angle)
            x, y = plaza["xy"]
            w, d = plaza["size_wh"]
            p = x + w * 0.43 * math.cos(t), y + d * 0.43 * math.sin(t)
            if tree_scale(data, p):
                sites.append((*p, plaza.get("ground_z", 0) + 0.38 + i * 0.001))
    return sites + [
        (*item["xy"], 0.42)
        for lake in data.get("waters", [])
        for item in lake.get("islands", [])
        if item.get("style") == "copse"
    ]


def tree_scale(data, p):
    """Overlapping evidence: a clear opening takes priority over low canopy."""
    return min(
        (
            zone["scale"]
            for zone in data.get("planting_zones", [])
            if inside(p, zone["outline_xy"])
        ),
        default=1,
    )


def plant(points, seed, col, *, scales=None):
    rng = random.Random(seed)
    bark = material("Bark", "514437")
    palette = ["376d50", "53864a", "659640", "85a545", "b8bc52", "d7a243", "448464"]
    leaves = [material("Leaf_" + s, s, 0.86) for s in palette]
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    bm.verts.index_update()
    sphere = [tuple(v.co) for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    batches, canopies = [], []
    for i, (x, y, z) in enumerate(points):
        if i % 240 == 0:
            batches.append(Mesh())
            canopies.append([])
        m = batches[-1]
        size = scales[i] if scales is not None else 1
        h, r = rng.uniform(6.3, 11) * size, rng.uniform(2.35, 3.42) * size
        m.cylinder(x, y, z, 0.25 * size, h * 0.58, bark, 6, 0.16 * size)
        leaf = rng.choices(leaves, [19, 24, 20, 18, 8, 4, 11])[0]
        # Retain planting centres in metres for the browser, independent of
        # how Draco reorders, indexes or quantises the proxy triangles.
        canopies[-1].extend((x, y, z, r, h, leaves.index(leaf)))
        for j in range(5):
            theta = j * math.pi / 2 + i * 2.4
            u, v = (
                (x + r * 0.48 * math.cos(theta), y + r * 0.48 * math.sin(theta))
                if j < 4
                else (x, y)
            )
            level = 0.61 + rng.uniform(-0.08, 0.08) if j < 4 else 0.79
            # Keep the proxy crown out of pedestrian headroom on short trees.
            level = max(level, 0.298 + 2.35 * size / h)
            crown = [
                (u + r * a * 0.76, v + r * b * 0.76, z + h * (level + 0.298 * c))
                for a, b, c in sphere
            ]
            m.add(crown, faces, leaf if j != 3 else rng.choice(leaves[:4]))
    objects = [m.link(f"Trees_{i:02d}", col) for i, m in enumerate(batches)]
    for obj, specs in zip(objects, canopies):
        obj["crown_specs"] = specs
        for poly in obj.data.polygons:
            if len(poly.vertices) == 3:
                poly.use_smooth = True
    return objects
