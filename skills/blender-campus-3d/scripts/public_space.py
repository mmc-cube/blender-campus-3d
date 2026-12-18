"""Architectural pavement, raised planters and street lighting."""

import itertools
import math

from geometry import material, offset_path
from layout import ellipse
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


def lakefront(m, x, y, w, d, z, stone, shrubs):
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    dark = material("Aluminium", "485663", 0.33, 0.58)
    for k in (0.455, 0.485):
        m.line(ellipse(x, y, w * k, d * k, 80, -138, 173), 0.41, z + 0.02, stone)

    def radial(a, k):
        return x + w * k * math.cos(math.radians(a)), y + d * k * math.sin(
            math.radians(a)
        )

    # Keep the stepped approaches clear below the glazed lake entrance.
    for i, a in enumerate((-136, -114, -94, -78, -27, -7, 24, 38)):
        u, v = radial(a, 0.415)
        border(m, shrubs, u, v, z, 12, a + 90, i)
        bench(m, *radial(a + 8, 0.39), z, a + 90)
        if i % 2 == 0:
            lantern(m, *radial(a - 8, 0.419), z, 3.74)
        # Several of the planters have small ornamental trees.
        if i in (1, 5, 6):
            m.cylinder(u, v, z, 0.085, 3.1, dark, 9, 0.048)
            for k in range(7):
                p, q = u + 0.59 * math.cos(k), v + 0.59 * math.sin(k)
                m.beam((u, v, z + 1.19), (p, q, z + 2.56), 0.061, dark)
                shrubs.append(
                    (
                        (p, q, z + 2.84 + 0.47 * math.cos(8 * k)),
                        (0.82, 0.88, 1.1),
                        "566d2a",
                    )
                )
                oval(
                    m,
                    p,
                    q,
                    z + 2.84 + 0.47 * math.cos(8 * k),
                    0.8,
                    0.86,
                    1.08,
                    material("Hedge", "588243"),
                    10,
                    0.17,
                )
    for a in (-121, -75, 12, 14, 36):
        pedestrian(m, *radial(a, 0.374), z, 30 + a, a)
    # Broad terrace steps in front of the doors, with a narrower break on the right.
    # The individual risers and angles are approximations, not surveyed levels.
    openings = ((-69, -37), (4, 13))
    for a, b in openings:
        for k in range(5):
            outer = 0.496 - 0.009 * k
            pts = ellipse(x, y, w * outer, d * outer, 16, a, b - a)
            pts += ellipse(x, y, w * 0.445, d * 0.445, 16, b, a - b)
            m.prism(pts, z, 0.071 * (k + 1), stone)
    # Low rails follow the quay between the two openings.
    pts = [radial(-138 + i * 1.8, 0.489) for i in range(97)]
    for i, (u, v) in enumerate(pts):
        if any(a < -138 + i * 1.8 < b for a, b in openings):
            continue
        m.box(u, v, z, 0.076, 0.076, 0.55, dark)
        if i == 0 or any(a < -138 + (i - 1) * 1.8 < b for a, b in openings):
            continue
        for h in (0.23, 0.55):
            m.beam(
                (*pts[i - 1], z + h), (u, v, z + h), 0.043 if h > 0.5 else 0.026, steel
            )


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
        for i in range(5):
            border(
                m,
                shrubs,
                cx + 10.8 * math.cos(i * 1.25),
                cy + 8.1 * math.sin(i * 1.25),
                level + 0.43,
                5.1,
                90 + math.degrees(i * 1.25),
                i,
            )
        for i, (u, v) in enumerate(
            ((4, -18), (5, -17.6), (-12, 9), (-11, 10), (11, 4))
        ):
            pedestrian(m, x + u, y + v, level + 0.01, 54 * i, i + 2)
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
    if style == "terrace":
        lakefront(m, x, y, w, d, level, stone, shrubs)
    if style in ("promenade", "forecourt"):
        for k in range(-4, 5):
            m.box(x + w * k / 10, y, level, 0.31, d, 0.013, accent)
        for k in range(-int(d // 11), int(d // 11) + 1):
            m.box(x, y + 5.5 * k, level, w, 0.14, 0.015, accent)
    if style in ("lawn", "promenade"):
        for s in (-1, 1):
            shift = 2.68 if plaza.get("axis_border") else 0
            m.box(x + s * (w / 2 - 3 + shift), y, level, 5, d, 0.025, stone)
        for k, (u, v) in enumerate(planters(plaza)):
            sign = 1 if u > x else -1
            if plaza.get("axis_border"):
                m.box(u - sign * 2.53, v, level + 0.02, 0.24, 8.95, 0.084, stone)
                m.box(u - sign * 2.8, v, level + 0.03, 0.18, 0.18, 0.63, accent)
                m.box(
                    u - sign * 2.8,
                    v,
                    level + 0.59,
                    0.207,
                    0.207,
                    0.112,
                    material("Lamp", "ffedba"),
                )
            border(m, shrubs, u, v, level + 0.029, 5.17, 90 * sign, k)
            if k % 2 == 0:
                bench(m, u + sign * 0.17, v + 4.48, level + 0.025, 90 * sign)
    if style == "lawn":
        flagstaff(m, x, y + d / 2 - 2, level, stone)
    if style == "promenade":
        front = y - d * 0.5
        # Stone and flower island on the approach, leaving both door paths clear.
        boulder = material("Garden_Stone", "dfc697", 0.86)
        oval(m, x + 0.5, front + 72, level + 0.85, 3.46, 1.13, 1.43, boulder, 18, 0.047)
        border(m, shrubs, x + 0.5, front + 70.54, level, 10.78, 0)
        for s in (-1, 1):
            border(m, shrubs, x + s * 13.13, front + 78, level, 13.8, 0)
        for s in (-1, 1):
            for k in range(4):
                lantern(m, x + s * 21.75, front + 25 + 17 * k, level, 5.12)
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
                level + 0.012,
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
                m, shrubs, x + s * 22.85, y + d / 2 - 4.5, level + 0.064, 5.12, s * 90
            )
            for i in range(4):
                u = x + s * (4.12 + i * 5.12)
                m.box(
                    u,
                    y + d / 2 - 7.23,
                    level + 0.045,
                    0.54,
                    0.29,
                    0.15,
                    material("Aluminium", "485663", 0.33, 0.58),
                )
                m.box(
                    u,
                    y + d / 2 - 7.23,
                    level + 0.195,
                    0.47,
                    0.21,
                    0.032,
                    material("Lamp", "ffedba"),
                )


def lamps(m, road, level, free):
    pole = material("Street_Furniture", "40505a", 0.4, 0.3)
    light = material("Lamp", "ffedba")
    for side in (-1, 1):
        pts = offset_path(road["points_xy"], side * (road.get("width", 10) / 2 + 0.91))
        for (x, y), (u, v) in itertools.pairwise(pts):
            n = math.floor(math.hypot(u - x, v - y) / 26)
            for i in range(n):
                t = (i + 0.5) / n
                a, b = x + (u - x) * t, y + (v - y) * t
                if not free((a, b)):
                    continue
                m.cylinder(a, b, level, 0.13, 5.2, pole, 6)
                m.cylinder(a, b, level + 5.2, 0.56, 0.51, light, 10)
                m.cylinder(a, b, level + 5.71, 0.65, 0.21, pole, 10, 0.15)
