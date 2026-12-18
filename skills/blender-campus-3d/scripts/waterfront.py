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
    iron = material("Aluminium", "485663", 0.33, 0.58)
    m.line(pergola_arc(spec), 4.3, 0.167, stone)
    rows = [pergola_arc(spec, d) for d in (-1.51, 1.51)]
    for pts in rows:
        for i, (a, b) in enumerate(pairwise(pts)):
            if i % 4 == 0:
                m.cylinder(*a, 0, 0.26, 0.49, stone, 8)
                m.cylinder(*a, 0.49, 0.15, 2.71, wood, 10)
            m.beam((*a, 3.09), (*b, 3.09), 0.211, wood)
        m.cylinder(*pts[-1], 0, 0.15, 3.22, wood, 10)
    for a, b in zip(pergola_arc(spec, -2.18), pergola_arc(spec, 2.18)):
        m.beam((*a, 3.29), (*b, 3.29), 0.165, wood)
    for d in (-0.57, 0.57):
        for a, b in pairwise(pergola_arc(spec, d)):
            m.beam((*a, 3.41), (*b, 3.41), 0.082, iron)
    for pos in range(2, 48, 8):
        x, y = pergola_arc(spec, -0.94)[pos]
        bench(
            m,
            x,
            y,
            0.17,
            math.degrees(math.atan2(y - spec["xy"][1], x - spec["xy"][0])) + 90,
        )


def bridge(m, p, q, width, z=0):
    stone = material("Bridge", "d5cbb3")
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    dark = material("Bridge_Post", "694735")
    length = math.dist(p, q)
    phi = math.atan2(q[1] - p[1], q[0] - p[0])
    n = max(2, math.ceil(length / 1.64))

    def point(i, offset, height):
        f = i / n
        return (
            p[0] + (q[0] - p[0]) * f - math.sin(phi) * offset,
            p[1] + (q[1] - p[1]) * f + math.cos(phi) * offset,
            0.193 + 0.74 * math.sin(math.pi * f) + z + height,
        )

    def section(i):
        return [
            point(i, u, z)
            for u, z in (
                (-width / 2, 0),
                (width / 2, 0),
                (width / 2, -0.31),
                (-width / 2, -0.31),
            )
        ]

    for i in range(n):
        m.loft(section(i), section(i + 1), stone)
        for s in (-1, 1):
            v = s * (width - 0.23) / 2
            m.beam(point(i, v, 0.02), point(i, v, 1.12), 0.103, dark)
            for level in (0.19, 0.48, 0.76, 1.1):
                m.beam(
                    point(i, v, level),
                    point(i + 1, v, level),
                    0.118 if level > 1 else 0.044,
                    steel,
                )
            if 0 < i < n and i % 4 == 0:
                x, y, h = point(i, v * 0.87, 0)
                m.box(x, y, z, 0.38, 0.38, h - z, stone)
    for s in (-1, 1):
        v = s * (width - 0.23) / 2
        m.beam(point(n, v, 0), point(n, v, 1.12), 0.103, dark)
    pedestrian(m, *point(n // 2, 0.6, 0.016), math.degrees(phi) - 90, n)


def shoreline(m, lake, shrubs):
    rng = random.Random(708)
    green = material("Lawn", "97b66c", 0.92)
    rock = material("Riprap", "696255")
    reed = [
        material("Reed_" + c, c, 0.86)
        for c in ("526d36", "829736", "b2994c", "bfb65e", "54723e")
    ]

    def fringe(a, b, depth):
        length = math.dist(a, b)
        for _ in range(round(length * 3.1)):
            f = rng.random()
            u = a[0] + (b[0] - a[0]) * f + rng.uniform(-depth, depth)
            v = a[1] + (b[1] - a[1]) * f + rng.uniform(-depth, depth)
            if rng.random() < 0.12:
                oval(m, u, v, 0.1, 0.41, 0.32, 0.26, rock, 6, 0.29)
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
            size = rng.uniform(0.37, 1.15)
            for j in range(14):
                ang = j * 2.4
                dh = rng.uniform(0.13, 0.45)
                x, y = u + math.cos(ang) * dh, v + math.sin(ang) * dh
                t = rng.uniform(0.45, 1.12) * size
                m.face(
                    [
                        (x - 0.053, y - 0.021, 0.04),
                        (x + 0.044, y + 0.024, 0.04),
                        (x + math.cos(ang) * dh, y + math.sin(ang) * dh, t),
                    ],
                    rng.choice(reed),
                )

    for start, end in lake.get("shoreline", []):
        pts = lake["points_xy"][start : end + 1]
        for a, b in pairwise(pts):
            fringe(a, b, 0.64)
    for item in lake.get("islands", []):
        x, y = item["xy"]
        u, v = (k / 2 for k in item["size_wh"])
        outline = [
            local_to_world((a * r, b * r), item)
            for a, b in ellipse(0, 0, u, v, 36)
            for r in [rng.uniform(0.92, 1.066)]
        ]
        m.prism(outline, 0, 0.42, green)
        for j, (a, b) in enumerate(pairwise(outline + [outline[0]])):
            fringe(a, b, 0.42)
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
