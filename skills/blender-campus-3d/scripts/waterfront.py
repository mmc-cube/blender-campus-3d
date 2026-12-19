"""Lakeside details in plan coordinates. Handrails follow the actual walk segments."""

import math
import random
from itertools import pairwise

from geometry import material
from layout import ellipse, local_to_world
from street_detail import bench, oval, pedestrian


def pergola_arc(spec, offset=0):
    a, b = spec["angles"]
    r = spec["radius"] + offset
    return ellipse(*spec["xy"], r, r, 48, a, b - a)


def pergola(m, spec):
    wood = material("Teak", "865335", 0.57)
    stone = material("Sidewalk", "c6c4ba", 0.83)
    plinth = material("Quay_Granite", "dedad1")
    iron = material("Aluminium", "485663", 0.33, 0.58)
    m.line(pergola_arc(spec), 4.3, 0.167, stone)
    rows = [pergola_arc(spec, d) for d in (-1.51, 1.51)]
    for pts in rows:
        for i, (a, b) in enumerate(pairwise(pts)):
            if i % 4 == 0:
                m.cylinder(*a, 0, 0.26, 0.49, plinth, 8)
                m.cylinder(*a, 0.49, 0.30, 0.055, plinth, 8)
                m.cylinder(*a, 0.545, 0.145, 2.58, wood, 10)
                m.cylinder(*a, 2.98, 0.18, 0.11, wood, 10)
            m.beam((*a, 3.09), (*b, 3.09), 0.211, wood)
        m.cylinder(*pts[-1], 0, 0.26, 0.49, plinth, 8)
        m.cylinder(*pts[-1], 0.49, 0.30, 0.055, plinth, 8)
        m.cylinder(*pts[-1], 0.545, 0.145, 2.66, wood, 10)
    for a, b in zip(pergola_arc(spec, -2.24), pergola_arc(spec, 2.24)):
        m.beam((*a, 3.29), (*b, 3.29), 0.155, wood)
    for d in (-1.05, -0.35, 0.35, 1.05):
        for a, b in pairwise(pergola_arc(spec, d)):
            m.beam((*a, 3.41), (*b, 3.41), 0.072, iron)
    for pos in range(2, 48, 8):
        x, y = pergola_arc(spec, -0.94)[pos]
        bench(
            m,
            x,
            y,
            0.167,
            math.degrees(math.atan2(y - spec["xy"][1], x - spec["xy"][0])) + 90,
        )


def _boulder(m, x, y, z, r, mat, rng):
    """Smooth stratified river stone instead of jagged low-poly crystals."""
    oval(
        m,
        x,
        y,
        z,
        r * rng.uniform(0.92, 1.12),
        r * rng.uniform(0.76, 0.94),
        r * rng.uniform(0.42, 0.58),
        mat,
        10,
        0.11,
    )


def _reeds(m, x, y, base_z, count, mats, rng, scale=1.0):
    """Graceful 2-segment arching lakeside reed blades."""
    for j in range(count):
        ang = j * 2.39996 + rng.uniform(-0.25, 0.25)
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa * 0.036, ca * 0.036
        dh = rng.uniform(0.11, 0.36) * scale
        bx, by = x + ca * dh, y + sa * dh
        h = rng.uniform(0.45, 1.25) * scale
        lean1, lean2 = dh * 0.65, dh * 1.65
        mat = rng.choice(mats)
        m1 = (bx + ca * lean1, by + sa * lean1, base_z + h * 0.58)
        tip = (bx + ca * lean2, by + sa * lean2, base_z + h)
        m.face(
            [
                (bx - px, by - py, base_z),
                (bx + px, by + py, base_z),
                (m1[0] + px * 0.65, m1[1] + py * 0.65, m1[2]),
                (m1[0] - px * 0.65, m1[1] - py * 0.65, m1[2]),
            ],
            mat,
        )
        m.face(
            [
                (m1[0] - px * 0.65, m1[1] - py * 0.65, m1[2]),
                (m1[0] + px * 0.65, m1[1] + py * 0.65, m1[2]),
                tip,
            ],
            mat,
        )


def bridge(m, p, q, width, z=0, *, detail=True, foot=0, pickets=False):
    stone = material("Bridge", "d5cbb3")
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    dark = material("Bridge_Post", "694735")
    white = material("Bridge_Rail_White", "e6e7e3", 0.36, 0.15)
    post_mat = white if pickets else dark
    picket_mat = white if pickets else steel
    rail_top = 0.98 if pickets else 1.12
    length = math.dist(p, q)
    phi = math.atan2(q[1] - p[1], q[0] - p[0])
    # Odd segment count gives a strictly horizontal centre deck chord.
    n = max(3, math.ceil(length / 1.64) | 1)

    def point(i, offset, height):
        f = i / n
        return (
            p[0] + (q[0] - p[0]) * f - math.sin(phi) * offset,
            p[1] + (q[1] - p[1]) * f + math.cos(phi) * offset,
            0.193 + 0.74 * math.sin(math.pi * f) + z + height,
        )

    def deck_pt(seg, t, offset, height=0):
        """Point on the linearly lofted deck chord of segment `seg` at fraction `t`."""
        a, b = point(seg, offset, height), point(seg + 1, offset, height)
        return tuple(u + (v - u) * t for u, v in zip(a, b))

    def section(i):
        return [
            point(i, u, dz)
            for u, dz in (
                (width / 2, 0),
                (-width / 2, 0),
                (-width / 2, -0.31),
                (width / 2, -0.31),
            )
        ]

    for i in range(n):
        m.loft(section(i), section(i + 1), stone)
        if not detail:
            continue
        for s in (-1, 1):
            # Subtle moulded deck edge coping along both bridge flanks.
            edge_u = s * (width / 2 + 0.025)
            m.beam(point(i, edge_u, -0.04), point(i + 1, edge_u, -0.04), 0.11, stone)
            v = s * (width - 0.23) / 2
            # Seat every vertical post flush on the lofted bridge deck (0 mm gap).
            base_pt = deck_pt(0, 0.035, v) if i == 0 else point(i, v, 0)
            m.beam(base_pt, (*base_pt[:2], base_pt[2] + rail_top), 0.095, post_mat)
            if pickets:
                for j in (1, 2, 3):
                    t_p = j / 4
                    m.beam(
                        deck_pt(i, t_p, v, 0.16),
                        deck_pt(i, t_p, v, rail_top - 0.02),
                        0.052,
                        picket_mat,
                    )
            levels = (0.16, rail_top - 0.02) if pickets else (0.19, 0.48, 0.76, 1.1)
            for level in levels:
                top_bar = level > 0.9
                m.beam(
                    point(i, v, level),
                    point(i + 1, v, level),
                    0.105 if top_bar else 0.044,
                    post_mat if pickets and top_bar else picket_mat,
                )
            if 0 < i < n and i % 4 == 0:
                x, y, h = point(i, v * 0.87, 0)
                m.box(x, y, foot, 0.38, 0.38, h - foot - 0.12, stone)
                m.box(x, y, h - 0.24, 0.50, 0.50, 0.14, stone)
    if not detail:
        return
    for s in (-1, 1):
        v = s * (width - 0.23) / 2
        end_pt = deck_pt(n - 1, 0.965, v)
        m.beam(end_pt, (*end_pt[:2], end_pt[2] + rail_top), 0.095, post_mat)
    # Seat the scale pedestrian flush on the flat horizontal crown chord (0 mm gap).
    px, py, pz = deck_pt(n // 2, 0.5, 0.6)
    pedestrian(m, px, py, pz, math.degrees(phi) - 90, n)


def planted_edge(m, plaza, bed, level, shrubs, detail):
    """DSC_1860: low planted shelves outside the annex, not a bare quay wall."""
    quay = plaza["quay"]
    edge = quay["planted_edge"]
    start, outer = edge["start"], edge["bank_xy"]
    inner = plaza["outline_xy"][start : start + len(outer)]
    lawn = material("Lawn", "97b66c", 0.92)
    curb = material("Quay_Granite", "dedad1")
    rock = material("Riprap", "696255")
    wet_rock = material("Riprap_Wet", "464139", 0.38)
    hedge = material("Plant_8d9e28", "8d9e28", 0.87)
    reeds = [
        material("Reed_" + c, c, 0.86)
        for c in ("526d36", "829736", "b2994c", "bfb65e")
    ]
    lower = level - quay["drop"]

    def row(f):
        return [
            (x + (u - x) * f, y + (v - y) * f) for (x, y), (u, v) in zip(inner, outer)
        ]

    # The outside edge follows the shoreline independently of the paving.
    # Each shelf bears on the bed, even in the massing model.
    shelves = (
        (0, 0.19, level),
        (0.19, 0.55, lower + 0.44),
        (0.55, 1, lower - 0.06),
    )
    for a, b, top in shelves:
        m.prism(row(a) + row(b)[::-1], bed, top - bed, lawn)
    if not detail:
        return
    # Narrow granite retaining curbs along the two upper terrace lips (clear of
    # f=0.15, 0.26, 0.69 shelf checks while replacing bare vertical grass drops).
    for f_edge, top, drop_to in (
        (0.19, level, lower + 0.42),
        (0.55, lower + 0.44, lower - 0.08),
    ):
        m.line(row(f_edge), 0.18, top + 0.005, curb, base=drop_to)
    rng = random.Random(541)
    for a, b in pairwise(outer):
        count = max(1, round(math.dist(a, b) / 0.56))
        for j in range(count):
            x, y = [u + (v - u) * (j + 0.5) / count for u, v in zip(a, b)]
            r = rng.uniform(0.32, 0.56)
            _boulder(m, x, y, lower - 0.18, r, wet_rock if j % 2 else rock, rng)
    for f, h in ((0.09, level), (0.41, lower + 0.44), (0.89, lower - 0.06)):
        for a, b in pairwise(row(f)):
            count = max(1, round(math.dist(a, b) / 0.67))
            for j in range(count):
                x, y = [u + (v - u) * (j + 0.5) / count for u, v in zip(a, b)]
                if f < 0.5:
                    r = 0.52 if f < 0.1 else rng.uniform(0.59, 0.98)
                    pos = (x, y, h + 0.26 * r)
                    radii = (r, r, r * 0.61)
                    shrubs.append((pos, radii, "8d9e28" if f < 0.1 else "536414"))
                    oval(m, *pos, *radii, hedge, 8, 0.09)
                elif rng.random() < 0.24:
                    _boulder(m, x, y, h, 0.44, rock, rng)
                else:
                    _reeds(m, x, y, h, 10, reeds, rng, scale=1.05)


def shoreline(m, lake, shrubs):
    rng = random.Random(708)
    bed = lake["surface_z"] - 0.18 if "surface_z" in lake else 0
    green = material("Lawn", "97b66c", 0.92)
    rock = material("Riprap", "696255")
    wet_rock = material("Riprap_Wet", "464139", 0.38)
    reed = [
        material("Reed_" + c, c, 0.86)
        for c in ("526d36", "829736", "b2994c", "bfb65e", "54723e")
    ]

    def graded_bank(points, closed=False):
        # A sloping toe down to the lowered waterline, not an exposed
        # vertical strip of lawn. Stone sizes and planting are illustrative.
        from geometry import offset_path

        rng_bank = random.Random(127)
        gravel = [rock, material("Shale", "867e70"), material("Shingle", "554f42")]
        wet_gravel = [wet_rock, material("Shingle", "554f42")]

        def course(width, z):
            return [
                [(*p, z) for p in offset_path(points, side * width, closed)]
                for side in (-1, 1)
            ]

        low = course(1.7, bed)
        high = course(0.85, 0.045)
        n = len(points)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n

            def section(pair, i=i, j=j):
                right, left = pair
                return [right[i], right[j], left[j], left[i]]

            m.loft(section(low), section(high), rock)
            # The island ring runs CCW, whereas the banks of the main
            # basin are CW. In both cases the water is on the right.
            a, b = high[0][i], high[0][j]
            count = max(1, round(math.dist(a, b) / 0.86))
            for k in range(count):
                f = (k + 0.5) / count
                x, y = [u + f * (v - u) for u, v in zip(a[:2], b[:2])]
                u, v = [
                    lo + f * (hi - lo) for lo, hi in zip(low[0][i][:2], low[0][j][:2])
                ]
                for t in (0.28, 0.73):
                    w = rng_bank.uniform(0.41, 0.66)
                    _boulder(
                        m,
                        x + (u - x) * t,
                        y + (v - y) * t,
                        0.045 + (bed - 0.045) * t,
                        w,
                        rng_bank.choice(wet_gravel if t > 0.5 else gravel),
                        rng_bank,
                    )

    def fringe(a, b, depth):
        length = math.dist(a, b)
        for _ in range(round(length * 2.8)):
            f = rng.random()
            u = a[0] + (b[0] - a[0]) * f + rng.uniform(-depth, depth)
            v = a[1] + (b[1] - a[1]) * f + rng.uniform(-depth, depth)
            if rng.random() < 0.12:
                _boulder(m, u, v, 0.06, 0.42, rock, rng)
                if u > 38 and (v < -67 or v > 61):
                    loc = (u, v, 0.40)
                    shrubs.append(
                        (
                            loc,
                            (1.32, 0.96, 0.78),
                            rng.choice(("405924", "536414", "8d9e28", "96412e")),
                        )
                    )
                    oval(m, *loc, 1.05, 0.86, 0.6, green, 7, 0.18)
            size = rng.uniform(0.38, 1.08)
            _reeds(m, u, v, 0.04, 8, reed, rng, scale=size)

    for start, end in lake.get("shoreline", []):
        pts = lake["points_xy"][start : end + 1]
        if bed < 0:
            graded_bank(pts)
        for a, b in pairwise(pts):
            fringe(a, b, 0.27 if bed < 0 else 0.64)
    for item in lake.get("islands", []):
        x, y = item["xy"]
        u, v = (k / 2 for k in item["size_wh"])
        outline = [
            local_to_world((a * r, b * r), item)
            for a, b in ellipse(0, 0, u, v, 36)
            for r in [rng.uniform(0.92, 1.066)]
        ]
        m.prism(outline, bed, 0.42 - bed, green)
        if bed < 0:
            graded_bank(outline, True)
        for j, (a, b) in enumerate(pairwise(outline + [outline[0]])):
            fringe(a, b, 0.27 if bed < 0 else 0.42)
            if j % 3 == 0:
                loc = (x * 0.22 + a[0] * 0.78, y * 0.22 + a[1] * 0.78, 0.64)
                shrubs.append(
                    (
                        loc,
                        (0.92, 0.73, rng.uniform(0.68, 1.08)),
                        rng.choice(("405924", "536414", "8d9e28")),
                    )
                )
                oval(m, *loc, 0.76, 0.61, 0.54, green, 8, 0.1)
        if item["style"] == "shelter":
            hut = material("Bird_House", "dca74d")
            tiles = material("Bird_House_Roof", "784431")
            m.box(x, y, 0.42, 1.96, 1.5, 1.21, hut)
            m.box(x, y - 0.76, 0.59, 0.73, 0.031, 0.94, material("Reveal", "20272b"))
            for s in (-1, 1):
                m.face(
                    [
                        (x - 1.29, y + s * 1.04, 1.57),
                        (x + 1.29, y + s * 1.04, 1.57),
                        (x + 1.29, y, 2.12),
                        (x - 1.29, y, 2.12),
                    ],
                    tiles,
                )
                m.face(
                    [
                        (x + s * 0.98, y - 0.75, 1.63),
                        (x + s * 0.98, y + 0.75, 1.63),
                        (x + s * 0.98, y, 2.11),
                    ],
                    hut,
                )
    if lake.get("pergola"):
        pergola(m, lake["pergola"])


def crosswalks(m, road, z, line):
    width = road.get("width", 10)
    n = max(3, int(width / 0.86))
    for segment, metres in road.get("crossings", []):
        a, b = road["points_xy"][segment : segment + 2]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(ang), math.sin(ang)
        for k in range(n):
            v = ((k + 0.5) / n - 0.5) * (width - 1.04)
            m.box(
                a[0] + c * metres - s * v,
                a[1] + s * metres + c * v,
                z + 0.278,
                3.48,
                0.39,
                0.012,
                line,
                math.degrees(ang),
            )
        for k in (-1, 1):
            u = metres + k * 2.56
            v = k * (width - 1.06) * 0.25
            m.box(
                a[0] + c * u - s * v,
                a[1] + s * u + c * v,
                z + 0.278,
                0.23,
                (width - 1.1) * 0.5,
                0.012,
                line,
                math.degrees(ang),
            )
