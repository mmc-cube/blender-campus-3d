"""Architectural pavement, raised planters and street lighting."""

import itertools
import math
from pathlib import Path

import bpy
from geometry import material, offset_path
from layout import chinese_font, ellipse, quay_profile
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from quay_fixtures import beds, rail_ring
from south_gate import forecourt
from street_detail import bench, border, lantern, oval, pedestrian


def planters(plaza):
    if plaza.get("style") not in ("lawn", "promenade"):
        return
    x, y = plaza["xy"]
    w, d = plaza["size_wh"]
    for s in (-1, 1):
        for t in range(0, int(d) - 4, 9):
            yield x + s * (w / 2 - 3), y - d / 2 + t + 2


def lakefront(m, plaza, z, stone, shrubs, detail):
    x, y = plaza["xy"]
    w, d = plaza["size_wh"]
    _, (first, last) = quay_profile(plaza)
    drop, flights = plaza["quay"]["drop"], plaza["quay"]["flights"]
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    grout = material("Quay_Joint", "a79e91")
    tread = material("Quay_Granite", "dedad1")
    riser = material("Quay_Riser", "848688", 0.72)

    def radial(a, k):
        t = math.radians(a)
        return x + w * k * math.cos(t), y + d * k * math.sin(t)

    def arc(a, b, k):
        return ellipse(x, y, w * k, d * k, abs(b - a), a, b - a)

    # The building landing is the upper datum. Descend to a continuous
    # walk instead of adding a hump on top of an uncut flat plaza.
    count = max(2, round(drop / 0.15))
    step = drop / count
    stride = (0.46 - 0.412) / count
    lower = z - drop
    for a, b in flights:
        for i in range(count):
            k = 0.46 - i * stride
            h = step * (i + 1)
            m.prism(arc(a, b, k) + arc(b, a, k - stride), lower, h, tread)
            if detail:
                # A pale projecting nosing shades the darker riser below.
                # Use the exposed step height, not a stack of full-depth slabs.
                m.line(
                    arc(a, b, k + 0.00008),
                    0.021,
                    lower + h - 0.03,
                    riser,
                    base=lower + h - step,
                )
                m.line(
                    arc(a, b, k - 0.00021),
                    0.112,
                    lower + h + 0.003,
                    stone,
                    base=lower + h - 0.031,
                )
                for j in range(a + 1 + i % 2, b, 2):
                    m.line(
                        [radial(j, k - 0.0008), radial(j, k - stride)],
                        0.017,
                        lower + h + 0.002,
                        grout,
                    )
    banks = zip([first] + [b for _, b in flights], [a for a, _ in flights] + [last])
    beds(m, plaza["quay"], banks, radial, arc, z, shrubs, detail)
    if not detail:
        return
    # Radial joints on the apron terminate at the head of each flight.
    for k in (0.33, 0.37, 0.401):
        m.line(arc(first, last, k), 0.026, z + 0.003, grout)
    for a in range(first, last + 1, 4):
        m.line([radial(a, 0.323), radial(a, 0.412)], 0.022, z + 0.003, grout)
    for k in (0.464, 0.478, 0.491):
        m.line(arc(first, last, k), 0.039, lower + 0.005, grout)
    for a in range(first, last + 1, 3):
        m.line([radial(a, 0.464), radial(a, 0.491)], 0.027, lower + 0.004, grout)
    for a in (-108, -73, 12, 14):
        pedestrian(m, *radial(a, 0.376), z, 30 + a, a)

    # XYJG1: paired bright uprights and fine horizontal rails continue past
    # the stairs. Offset only the first end post by +0.8 deg so it seats cleanly
    # on the lower walk clear of the upper terrace cheek (keeps stations 1..99 exact).
    previous = None
    z = lower
    segments = max(1, round((last - first) / 1.55))
    rings = {
        round((a - first) * segments / (last - first))
        for a in plaza["quay"].get("rings_deg", [])
    }
    for i in range(segments + 1):
        a = first + 0.8 if i == 0 else first + (last - first) * i / segments
        u, v = radial(a, 0.494)
        if i in rings:
            rail_ring(m, radial(a - 0.1, 0.494), radial(a + 0.1, 0.494), u, v, z)
        m.box(u, v, z, 0.21, 0.22, 0.085, steel, a)
        for delta in (-0.048, 0.048):
            p, q = radial(a + delta, 0.494)
            m.box(p, q, z + 0.085, 0.075, 0.044, 0.875, steel, a)
        if previous is not None:
            for h in (0.18, 0.37, 0.56, 0.75, 0.96):
                m.beam(
                    (*previous, z + h),
                    (u, v, z + h),
                    0.061 if h == 0.96 else 0.019,
                    steel,
                )
        previous = (u, v)


def flagstaff(m, x, y, z, stone):
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    m.box(x, y, z, 17.8, 3.4, 0.25, stone)
    m.box(x, y, z + 0.25, 16.85, 2.7, 0.19, stone)
    for s in (-1, 0, 1):
        m.cylinder(x + 3.45 * s, y, z, 0.12, 21.96 - abs(s), steel, 12, 0.063)
        m.cylinder(x + 3.45 * s, y, z, 0.193, 1.38, steel, 12)
    red = material("Flag", "ca231c")
    gold = material("Flag_Stars", "ffdd50")

    # The cloth recedes into the wind instead of always facing the camera.
    def cloth(u, v):
        return (
            x - 0.74 * u,
            y + 0.51 * u + 0.25 * math.sin(4 * u + v * 0.41),
            z + 21.74 - v - 0.17 * u + 0.11 * math.sin(3 * u),
        )

    for i in range(30):
        a = i * 0.1
        for j in range(4):
            t = j * 0.5
            m.face(
                [
                    cloth(a, t),
                    cloth(a + 0.1, t),
                    cloth(a + 0.1, t + 0.5),
                    cloth(a, t + 0.5),
                ],
                red,
            )
    for u, v, r in [
        (0.5, 0.5, 0.3),
        (1, 0.2, 0.1),
        (1.2, 0.4, 0.1),
        (1.2, 0.7, 0.1),
        (1, 0.9, 0.1),
    ]:
        pts = []
        angle = math.atan2(0.5 - v, 0.5 - u) if r < 0.2 else -math.pi / 2
        for k in range(10):
            a = angle + math.pi * k / 5
            radius = r * (0.38 if k % 2 else 1)
            p, q, h = cloth(u + radius * math.cos(a), v + radius * math.sin(a))
            pts.append((p - 0.036, q - 0.031, h))
        m.face(pts, gold)


def _boulder_font(text, col):
    """Pick an offline Chinese running-script calligraphy font covering all glyphs."""
    candidates = [
        "C:/Windows/Fonts/STXINGKA.TTF",
        "C:/Windows/Fonts/FZSTK.TTF",
        "C:/Windows/Fonts/STKAITI.TTF",
        "C:/Windows/Fonts/simkai.ttf",
        chinese_font(inscription=True),
    ]
    for cand in candidates:
        if not cand or not Path(cand).is_file():
            continue
        font = bpy.data.fonts.load(str(Path(cand).resolve()))
        ok = True
        for ch in set(text):
            if ch.isspace():
                continue
            probe = bpy.data.curves.new("_BoulderFontProbe", "FONT")
            probe.body = ch
            probe.font = font
            pobj = bpy.data.objects.new("_BoulderFontProbe", probe)
            col.objects.link(pobj)
            bpy.context.view_layer.update()
            covered = pobj.dimensions.x > 0.05 and pobj.dimensions.y > 0.05
            bpy.data.objects.remove(pobj, do_unlink=True)
            bpy.data.curves.remove(probe)
            if not covered:
                ok = False
                break
        if ok:
            return font
    return None


def _boulder_inscription(m, rings, x, y, z):
    """Conform carved crimson lettering '无锡大学（筹）' flush onto Hall_Boulder's south face."""
    main_text, sub_text = "无锡大学", "（筹）"
    col = bpy.context.scene.collection
    font = _boulder_font(main_text + sub_text, col)
    if font is None:
        return

    # Build exact BVH of the lofted boulder surface for conformal south-face seating.
    n = len(rings[0])
    b_verts = [Vector(p) for ring in rings for p in ring]
    b_faces = []
    for r_idx in range(len(rings) - 1):
        base0, base1 = r_idx * n, (r_idx + 1) * n
        for i in range(n):
            j = (i + 1) % n
            b_faces.append((base0 + i, base0 + j, base1 + j, base1 + i))
    bvh = BVHTree.FromPolygons(b_verts, b_faces)

    def make_mesh(body, spacing, scale_hint=None):
        curve = bpy.data.curves.new("_BoulderTextCurve", "FONT")
        curve.body = body
        curve.font = font
        curve.align_x = "LEFT"
        curve.align_y = "CENTER"
        curve.space_character = spacing
        curve.resolution_u = 3
        if scale_hint is not None:
            curve.extrude = 0.014 / scale_hint
            curve.bevel_depth = 0.0035 / scale_hint
            curve.bevel_resolution = 1
        tobj = bpy.data.objects.new("_BoulderTextObj", curve)
        col.objects.link(tobj)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(
            tobj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        )
        bpy.data.objects.remove(tobj, do_unlink=True)
        bpy.data.curves.remove(curve)
        return mesh

    # Measure flat glyph bounds first so bevel/extrude are isotropic in metres and
    # the '(筹)' suffix sits snugly beside '无锡大学' (matching 34.jpg / 20.jpg).
    probe_main = make_mesh(main_text, 1.18)
    probe_sub = make_mesh(sub_text, 0.74)
    if not probe_main.vertices or not probe_sub.vertices:
        bpy.data.meshes.remove(probe_main)
        bpy.data.meshes.remove(probe_sub)
        return
    m_xs = [v.co.x for v in probe_main.vertices]
    m_ys = [v.co.y for v in probe_main.vertices]
    s_xs = [v.co.x for v in probe_sub.vertices]
    sub_ratio = 0.88
    gap_u = 0.18
    total_w = (max(m_xs) - min(m_xs)) + gap_u + (max(s_xs) - min(s_xs)) * sub_ratio
    total_h = max(0.01, max(m_ys) - min(m_ys))
    bpy.data.meshes.remove(probe_main)
    bpy.data.meshes.remove(probe_sub)

    scale = min(4.30 / max(0.01, total_w), 0.62 / total_h)
    mesh_main = make_mesh(main_text, 1.18, scale)
    mesh_sub = make_mesh(sub_text, 0.74, scale * sub_ratio)

    m_xs = [v.co.x for v in mesh_main.vertices]
    m_ys = [v.co.y for v in mesh_main.vertices]
    s_xs = [v.co.x for v in mesh_sub.vertices]
    s_ys = [v.co.y for v in mesh_sub.vertices]
    main_w = max(m_xs) - min(m_xs)
    sub_w = (max(s_xs) - min(s_xs)) * sub_ratio
    full_w = main_w + gap_u + sub_w
    left_origin = -full_w / 2
    main_mid_y = (min(m_ys) + max(m_ys)) / 2
    sub_mid_y = (min(s_ys) + max(s_ys)) / 2

    # Optically centered on the boulder's broad south face clear above the boxwood hedge (34.jpg/20.jpg).
    cx = x - 0.08
    cz = z + 1.44
    ray_dir = Vector((0.0, 1.0, 0.0))
    carved_red = material("Hall_Boulder_Text", "9e201c", 0.44)

    for mesh_part, x_start, x_min, y_mid, mult in (
        (mesh_main, left_origin, min(m_xs), main_mid_y, 1.0),
        (mesh_sub, left_origin + main_w + gap_u, min(s_xs), sub_mid_y, sub_ratio),
    ):
        projected = []
        for v in mesh_part.vertices:
            wx = cx + (x_start + (v.co.x - x_min) * mult) * scale
            wz = cz + ((v.co.y - y_mid) * mult) * scale
            relief = v.co.z * (scale * mult) + 0.003
            hit_loc, hit_norm, _, _ = bvh.ray_cast(Vector((wx, y - 4.0, wz)), ray_dir)
            if hit_loc is None:
                hit_loc, hit_norm, _, _ = bvh.find_nearest(Vector((wx, y - 1.05, wz)))
            if hit_norm.y > 0:
                hit_norm = -hit_norm
            p = hit_loc + hit_norm.normalized() * relief
            projected.append((p.x, p.y, p.z))

        clean_faces = []
        for poly in mesh_part.polygons:
            ids = tuple(poly.vertices)
            if len(ids) < 3:
                continue
            p0 = Vector(projected[ids[0]])
            area = 0.0
            for idx in range(1, len(ids) - 1):
                a = Vector(projected[ids[idx]]) - p0
                b = Vector(projected[ids[idx + 1]]) - p0
                area += 0.5 * a.cross(b).length
            if area >= 1e-8:
                clean_faces.append(ids)
        bpy.data.meshes.remove(mesh_part)
        if clean_faces:
            m.add(projected, clean_faces, carved_red)


def hall_island(m, x, y, z, stone, shrubs):
    """Front-on and snow photographs (34.jpg/20.jpg): flattened stone with carved crimson
    '无锡大学（筹）' inscription, trimmed boxwood, marigold/burgundy borders and low bushy
    flanking evergreen shrubs.
    """
    boulder = material("Garden_Stone", "dfc697", 0.86)
    green = material("Hedge", "60782b", 0.91)
    burgundy = material("Plant_5b212c", "5b212c", 0.87)
    # Keep the surveyed 10.42 x 9.02 m footprint on axis.
    m.box(x, y, z, 10.42, 9.02, 0.215, stone)
    m.box(x, y, z + 0.215, 10.16, 8.64, 0.115, green)

    # Rounded shoulders and a broad, almost flat face, not an egg-shaped prop.
    def section(k, w, d, dx):
        pts = []
        for i in range(40):
            a = math.pi * i / 20
            c, s = math.cos(a), math.sin(a)
            f = 1 + 0.014 * math.sin(5 * a) + 0.012 * math.sin(9 * a)
            pts.append(
                (
                    x + dx + w * f * math.copysign(abs(c) ** 0.68, c),
                    y + d * math.copysign(abs(s) ** 0.5, s),
                    z + k,
                )
            )
        return pts

    rings = [
        section(k * 0.71 + 0.096, w * 0.71, d * 0.81, dx * 0.71)
        for k, w, d, dx in (
            (0.33, 4.48, 1.39, 0),
            (0.94, 4.45, 1.4, -0.02),
            (1.81, 4.2, 1.28, -0.12),
            (2.43, 3.77, 1.12, -0.21),
            (2.81, 3.07, 0.99, -0.36),
            (3.03, 1.8, 0.78, -0.39),
            (3.10, 1.21, 0.65, -0.46),
        )
    ]
    for lower, upper in itertools.pairwise(rings):
        m.loft(lower, upper, boulder)
    _boulder_inscription(m, rings, x, y, z)

    # Crisp trimmed rectangular boxwood hedges front and back of the stone (34.jpg).
    for side in (-1, 1):
        m.box(x, y + side * 2.24, z + 0.33, 8.45, 0.92, 0.48, green)
        for i in range(14):
            p = (x + 0.58 * (i - 6.5), y + side * 2.24, z + 0.60)
            shrubs.append((p, (0.44, 0.52, 0.30), "4b641c"))

    # Low bushy multi-lobed evergreen shrubs flanking the stone (replaces bare lollipop sticks per 34.jpg).
    for sign in (-1, 1):
        u, v = x + sign * 4.18, y + 2.36
        # Dense basal skirt + broad rounded evergreen dome down to the hedge bed.
        base_pos = (u, v, z + 0.72)
        base_rad = (1.16, 1.10, 0.52)
        crown_pos = (u, v, z + 1.28)
        crown_rad = (1.36, 1.26, 0.92)
        shrubs.append((base_pos, base_rad, "3a531e"))
        shrubs.append((crown_pos, crown_rad, "4b6422"))
        oval(m, *base_pos, *(val * 0.92 for val in base_rad), green, 10, 0.08)
        oval(m, *crown_pos, *(val * 0.92 for val in crown_rad), green, 12, 0.08)

    # Deep burgundy loropetalum outer framing border + vivid golden marigold inner ribbon (34.jpg).
    def row(length, cx, cy, step, depth, height, color, along_y=False):
        mat = material("Plant_" + color, color, 0.87)
        for i in range(length):
            s = (i + 0.5 - length / 2) * step
            radius = step * 0.74
            rz = height * (1 + 0.10 * math.sin(i * 89.3))
            pos = (cx, cy + s) if along_y else (cx + s, cy)
            center = (*pos, z + 0.33 + rz * 0.45)
            sizes = (depth, radius, rz) if along_y else (radius, depth, rz)
            shrubs.append((center, sizes, color))
            oval(m, *center, *sizes, mat, 8, 0.08)

    # Trimmed burgundy outer edging strip + soft foliage sprays.
    for sign in (-1, 1):
        m.box(x + sign * 4.82, y, z + 0.33, 0.44, 8.20, 0.21, burgundy)
        row(19, x + sign * 4.82, y, 0.43, 0.25, 0.15, "5b212c", True)
    m.box(x, y - 4.06, z + 0.33, 9.50, 0.44, 0.21, burgundy)
    row(22, x, y - 4.06, 0.416, 0.25, 0.15, "5b212c")
    # Bright vivid marigold floral ribbon just inside the burgundy border.
    for j, tint in enumerate(("e5a618", "f2c024", "d89412")):
        row(28, x, y - 3.68 + j * 0.33, 0.32, 0.24, 0.19, tint)


def square_light(m, x, y, z):
    # Hall foreground: two narrow vertical lights flank a recessed metal bar.
    frame = material("Stainless", "aaafb0", 0.26, 0.78)
    glow = material("Lamp", "ffedba")
    dark = material("Aluminium", "485663", 0.33, 0.58)
    m.box(x, y, z, 0.75, 0.71, 0.94, frame)
    m.box(x, y, z + 0.94, 0.52, 0.51, 4, dark)
    for side in (-1, 1):
        m.box(x + side * 0.305, y, z + 0.94, 0.09, 0.62, 4, frame)
        for face in (-1, 1):
            m.box(x + side * 0.138, y + face * 0.27, z + 1.29, 0.114, 0.036, 2.94, glow)
    for face in (-1, 1):
        m.box(x, y + face * 0.29, z + 0.94, 0.063, 0.067, 4, frame)
    m.box(x, y, z + 4.94, 0.83, 0.8, 0.104, dark)
    m.box(x, y, z + 5.044, 1.06, 0.98, 0.076, frame)


def plaza_detail(m, plaza, level, stone, shrubs):
    style = plaza.get("style")
    x, y = plaza["xy"]
    w, d = plaza["size_wh"]
    accent = material("Pave_Trim", "b4a998")
    if style == "forum":
        cx, cy = x - 5.1, y - 4.6
        m.prism(ellipse(cx, cy, 13.4, 10.5, 72), level, 0.26, stone)
        m.prism(
            ellipse(cx, cy, 13.08, 10.13, 72),
            level + 0.26,
            0.16,
            material("Lawn_Axis", "8bae52"),
        )
        m.line(ellipse(cx, cy, 14.5, 11.6, 72), 0.27, level + 0.02, accent, True)
        # Keep all 5 inner forum beds squarely inside the (13.08, 10.13) elliptical turf at exact level + 0.42.
        for i in range(5):
            border(
                m,
                shrubs,
                cx + 8.7 * math.cos(i * 1.25),
                cy + 6.1 * math.sin(i * 1.25),
                level + 0.42,
                3.8,
                90 + math.degrees(i * 1.25),
                i,
                width=1.48,
            )
        for i, (u, v) in enumerate(
            ((4, -18), (5, -17.6), (-12, 9), (-11, 10), (11, 4))
        ):
            pedestrian(m, x + u, y + v, level, 54 * i, i + 2)
        for u, v in ((-16, 8), (8, -16), (-21, 4), (14, -13)):
            lantern(m, x + u, y + v, level, 4.16)
        for i in range(5):
            bench(m, x - 23 + i * 2.68, y + 7 + i * 1.89, level, 38)
        for s in (-1, 1):
            border(m, shrubs, x + 17 * s - 3, y - 9 * s + 3, level, 6.95, 50, s)
            for k in range(3):
                u = x + 15 * s + k * 0.95
                v = y - 10 * s - k * 0.81
                m.cylinder(
                    u,
                    v,
                    level,
                    0.054,
                    4.1,
                    material("Stainless", "aaafb0", 0.26, 0.78),
                    9,
                )
                m.box(
                    u + 0.31,
                    v - 0.26,
                    level + 1.58,
                    0.79,
                    0.05,
                    2.48,
                    material("Banner", "983257"),
                    -40,
                )
                for n in range(3):
                    m.box(
                        u + 0.31,
                        v - 0.26,
                        level + 2.49 + n * 0.30,
                        0.154,
                        0.074,
                        0.18,
                        stone,
                        -40,
                    )
    if style == "south_entry":
        forecourt(m, x, y, level, shrubs)
        return
    if style == "forecourt":
        for k in range(-4, 5):
            m.box(x + w * k / 10, y, level, 0.31, d, 0.013, accent)
        for k in range(-int(d // 11), int(d // 11) + 1):
            m.box(x, y + 5.5 * k, level, w, 0.14, 0.015, accent)
    if style in ("lawn", "promenade"):
        axis_border = bool(plaza.get("axis_border"))
        for s in (-1, 1):
            shift = 2.68 if axis_border else 0
            m.box(x + s * (w / 2 - 3 + shift), y, level, 5, d, 0.025, stone)
        # On axis_border=True, planters & benches sit on Lawn_Axis (level), not the shifted walk (+0.025).
        seat_z = level if axis_border else level + 0.025
        for k, (u, v) in enumerate(planters(plaza)):
            sign = 1 if u > x else -1
            if axis_border:
                m.box(u - sign * 2.53, v, level, 0.24, 8.95, 0.104, stone)
                m.box(u - sign * 2.8, v, level, 0.18, 0.18, 0.66, accent)
                m.box(
                    u - sign * 2.8,
                    v,
                    level + 0.59,
                    0.207,
                    0.207,
                    0.112,
                    material("Lamp", "ffedba"),
                )
            # Keep end beds strictly inside the plaza edge (no south-end overhang onto Lawn).
            margin = min(v - (y - d / 2), (y + d / 2) - v) - 0.12
            bed_len = min(5.17, max(2.4, 2 * margin))
            border(m, shrubs, u, v, seat_z, bed_len, 90 * sign, k)
            if k % 2 == 0:
                bench(m, u + sign * 0.17, v + 4.48, seat_z, 90 * sign)
    if style == "lawn":
        flagstaff(m, x, y + d / 2 - 2, level, stone)
    if style == "promenade":
        front = y - d * 0.5
        # Pale, warm longitudinal paving bands either side of the centre (20.jpg).
        band = material("Hall_Setts", "c0b2a0", 0.75)
        joint = material("Hall_Joint", "a39688")
        for side in (-1, 1):
            for k in range(4):
                u = x + 0.5 + side * (2.58 + k * 5.16)
                m.box(u, front + 41.2, level, 1.06, 82.4, 0.004, band)
        for k in range(1, 69):
            m.line(
                [(x - 20, front + 1.2 * k), (x + 20, front + 1.2 * k)],
                0.015,
                level + 0.006,
                joint,
            )
        # Stone and flower island on the approach, leaving both door paths clear.
        hall_island(m, x + 0.5, front + 64.8, level, stone, shrubs)
        for s in (-1, 1):
            # Continuous trimmed boxwood hedges fronting Hall wings (34.jpg).
            border(m, shrubs, x + s * 13.13, front + 78, level, 13.8, 0, trimmed=True)
        for s in (-1, 1):
            for k in range(4):
                square_light(m, x + s * 21.75, front + 25 + 17 * k, level)
            for k in range(3):
                border(
                    m,
                    shrubs,
                    x + s * 21.77,
                    front + 31 + 17 * k,
                    level,
                    8,
                    90 * s,
                    k + 1,
                )
        for i, (u, v) in enumerate(
            [
                (-12, 44),
                (-10.86, 44.7),
                (9.4, 59),
                (12.3, 37),
                (13.52, 37.7),
                (-15, 67),
                (-18, 25),
            ]
        ):
            pedestrian(
                m,
                x + u,
                front + v,
                level,
                (-24, 12, 87, 161, 163, -14, -137)[i],
                i,
            )
    if style == "forecourt":
        m.box(
            x,
            y + d / 2 - 4.18,
            level + 0.019,
            53.8,
            8.76,
            0.036,
            material("Lawn_Axis", "8bae52"),
        )
        for s in (-1, 1):
            border(
                m,
                shrubs,
                x + s * 22.85,
                y + d / 2 - 4.5,
                level + 0.055,
                4.6,
                s * 90,
                width=1.65,
            )
            for i in range(4):
                u = x + s * (4.12 + i * 5.12)
                m.box(
                    u,
                    y + d / 2 - 7.23,
                    level + 0.055,
                    0.54,
                    0.29,
                    0.15,
                    material("Aluminium", "485663", 0.33, 0.58),
                )
                m.box(
                    u,
                    y + d / 2 - 7.23,
                    level + 0.205,
                    0.47,
                    0.21,
                    0.032,
                    material("Lamp", "ffedba"),
                )


def _cantilever_lamp(m, x, y, level, dx, dy, pole, collar_mat, light):
    """Tapered dark-charcoal campus streetlight with angled cantilever arm & LED head."""
    # Main tapered shaft starts cleanly at exact sidewalk level (0 mm gap, h=5.85m).
    m.cylinder(x, y, level, 0.088, 5.85, pole, 8, 0.050)
    # Flared cast-iron base collar (h=0.44m) around pole foot.
    m.cylinder(x, y, level, 0.145, 0.44, collar_mat, 8, 0.095)
    # Angled cantilever arm extending inward over carriageway.
    arm_reach = 1.12
    tip_x, tip_y, tip_z = x + dx * arm_reach, y + dy * arm_reach, level + 6.02
    m.beam((x, y, level + 5.62), (tip_x, tip_y, tip_z), 0.062, pole)
    heading = math.degrees(math.atan2(dy, dx))
    # Slim modern LED luminaire hood + warm bottom lens panel.
    m.box(tip_x, tip_y, tip_z - 0.03, 0.66, 0.26, 0.085, pole, heading)
    m.box(tip_x, tip_y, tip_z - 0.06, 0.54, 0.19, 0.036, light, heading)


def lamps(m, road, level, free, *, runs=None):
    """Place tapered cantilever streetlamps along clear sidewalk runs, facing the road."""
    pole = material("Street_Furniture", "364048", 0.36, 0.48)
    collar = material("Aluminium", "485663", 0.33, 0.58)
    light = material("Lamp", "ffedba")
    if runs is not None:
        for side, seg in runs:
            a, b = seg[0], seg[-1]
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            if length < 6.0:
                continue
            ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            # offset_path(points, side * dist) shifts along (-uy, ux) * side; inward is opposite.
            in_x, in_y = side * uy, -side * ux
            usable = length - 3.0
            n = max(1, math.floor(usable / 26.0)) if usable >= 13.0 else 0
            for i in range(n):
                dist = 1.5 + (i + 0.5) * usable / n
                px, py = a[0] + ux * dist, a[1] + uy * dist
                _cantilever_lamp(m, px, py, level, in_x, in_y, pole, collar, light)
        return

    for side in (-1, 1):
        pts = offset_path(road["points_xy"], side * (road.get("width", 10) / 2 + 0.91))
        for (x, y), (u, v) in itertools.pairwise(pts):
            length = math.hypot(u - x, v - y)
            n = math.floor(length / 26)
            if not n or length < 1e-6:
                continue
            ux, uy = (u - x) / length, (v - y) / length
            in_x, in_y = side * uy, -side * ux
            for i in range(n):
                t = (i + 0.5) / n
                a, b = x + (u - x) * t, y + (v - y) * t
                if not free((a, b)):
                    continue
                _cantilever_lamp(m, a, b, level, in_x, in_y, pole, collar, light)
