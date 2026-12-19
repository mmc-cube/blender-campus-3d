"""Furniture, planted borders and pedestrian figures drawn at human scale."""

import math
from random import Random

from geometry import material
from layout import ellipse


def oval(m, x, y, z, rx, ry, rz, mat, sides=9, rough=0):
    """Compact ellipsoid shared by the public-space props, with optional irregular outline."""
    verts = [(x, y, z - rz)]
    faces = []
    for j, t in enumerate((-0.5, 0.25, 0.77)):
        s = math.sqrt(1 - t * t)
        for k, (u, v) in enumerate(ellipse(0, 0, s, s, sides)):
            r = 1 + rough * math.sin(7 * k + j * 3 + x + y)
            verts.append((x + rx * u * r, y + ry * v * r, z + rz * t * r))
            a, b = j * sides + k + 1, j * sides + (k + 1) % sides + 1
            faces.append((0, b, a) if not j else (a - sides, b - sides, b, a))
            if j == 2:
                faces.append((a, b, sides * 3 + 1))
    verts.append((x, y, z + rz))
    m.add(verts, faces, mat)


def border(m, shrubs, x, y, z, length, angle, variant=0, *, width=1.91, trimmed=False):
    """Stepped granite planter kerb over dark shadow plinth, mulch bed and layered plantings."""
    rng = Random(round(x * 622 + y))
    dark = material("Basalt", "292827", 0.32, 0.22)
    granite = material("Granite", "e7cebb", 0.56)
    mulch = material("Planter_Mulch", "42362a", 0.92)
    hedge = material("Boxwood_Trim", "4b6622", 0.88)
    plants = [
        material("Plant_" + s, s, 0.87)
        for s in ("3f5823", "6a8135", "8d9e28", "536414", "96412e")
    ]
    bloom = (
        material("Petals_Red", "ca382e")
        if variant % 2
        else material("Petals_Yellow", "e4b629")
    )
    co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    # Seated flush at z: recessed basalt plinth + stepped warm granite kerb + organic mulch bed.
    m.box(x, y, z, length, width, 0.075, dark, angle)
    m.box(x, y, z + 0.075, length + 0.05, width + 0.05, 0.165, granite, angle)
    m.box(x, y, z + 0.20, length - 0.22, width - 0.22, 0.09, mulch, angle)

    if trimmed:
        # Crisp continuous trimmed rectangular boxwood border (e.g. front of Hall per 34.jpg).
        m.box(x, y, z + 0.27, length - 0.28, width - 0.38, 0.56, hedge, angle)
        count = max(3, round(length / 0.82))
        for j in range(count):
            p = (j + 0.5 - count / 2) * (length - 0.45) / count
            u, v = x + p * co, y + p * si
            radii = (0.58, (width - 0.34) * 0.46, 0.36)
            shrubs.append(((u, v, z + 0.56), radii, "405924" if j % 2 else "536414"))
        return

    count = max(2, round(length / 0.79))
    q_span = width * 0.22
    for j in range(count):
        p = (j + 0.5 - count / 2) * (length - 0.36) / count
        for q in (-q_span, q_span * 0.75):
            u, v = x + p * co - q * si, y + p * si + q * co
            large = q > 0 and 1 < j < count - 1 and j % 4 == 2
            size = rng.uniform(0.74, 1.18) if large else rng.uniform(0.25, 0.44)
            mat = rng.choice(plants) if q > 0 else plants[variant % 3 + 1]
            radii = (size * 0.68 + 0.24, min(width * 0.36, size * 0.65 + 0.18), size * 0.74)
            shrubs.append(
                ((u, v, z + 0.36 + size * 0.28), radii, mat.name.split("_")[1])
            )
            oval(
                m,
                u,
                v,
                z + 0.36 + size * 0.28,
                *(val * 0.92 for val in radii),
                mat,
                8,
                0.08,
            )
            if q < 0:
                for _ in range(5):
                    a = p + rng.uniform(-0.32, 0.32)
                    b = q + rng.uniform(-0.18, 0.18)
                    oval(
                        m,
                        x + a * co - b * si,
                        y + a * si + b * co,
                        z + 0.36 + size * 1.02,
                        0.082,
                        0.082,
                        0.072,
                        bloom,
                        5,
                        0.22,
                    )


def bench(m, x, y, z, angle):
    steel = material("Aluminium", "485663", 0.33, 0.58)
    wood = material("Teak", "865335", 0.57)
    a = math.radians(angle)

    def slat(u, v, base, width, depth, height, mat):
        m.box(
            x + u * math.cos(a) - v * math.sin(a),
            y + u * math.sin(a) + v * math.cos(a),
            z + base,
            width,
            depth,
            height,
            mat,
            angle,
        )

    for s in (-1, 1):
        slat(0.88 * s, 0, 0, 0.14, 0.48, 0.39, steel)
        slat(0.88 * s, 0.25, 0.36, 0.062, 0.072, 0.51, steel)
        # Slim side armrest bar for refined human-scale silhouette.
        slat(1.06 * s, 0.02, 0.56, 0.055, 0.44, 0.045, steel)
        slat(1.06 * s, -0.17, 0.39, 0.052, 0.052, 0.18, steel)
    for k in range(5):
        slat(0, k * 0.104 - 0.21, 0.39, 2.23, 0.088, 0.060, wood)
    for k in range(3):
        slat(0, 0.224, 0.56 + k * 0.11, 2.23, 0.054, 0.092, wood)


def lantern(m, x, y, z, h):
    metal = material("Aluminium", "485663", 0.33, 0.58)
    frame = material("Stainless", "aaafb0", 0.26, 0.78)
    light = material("Lamp", "ffedba")
    m.box(x, y, z, 0.61, 0.61, 0.82, metal)
    m.box(x, y, z + 0.82, 0.42, 0.42, h - 0.82, light)
    for s in (-1, 1):
        for t in (-1, 1):
            m.box(x + s * 0.22, y + t * 0.22, z + 0.82, 0.092, 0.092, h - 0.82, frame)

    def square(r, top):
        return [
            (x + r * u, y + r * v, z + top)
            for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]

    m.loft(square(0.28, h), square(0.81, h + 0.44), frame)
    m.box(x, y, z + h + 0.44, 1.69, 1.69, 0.076, metal)


def pedestrian(m, x, y, z, heading, seed):
    """Neutral scale figure with a stride, soft jacket, shoes and a daypack."""
    rng = Random(seed)
    angle = math.radians(heading)
    s = rng.uniform(0.92, 1.045)
    skin = material("Skin", "c79574")
    hair = material("Hair", "221e1b")
    top = rng.choice(
        [material("Jacket_" + c, c) for c in ("e7e3dc", "344351", "962f26", "607487", "ae9364")]
    )
    jeans = material("Denim", "263342")
    shoes = material("Trainer", "eceae5")

    def p(u, v, w):
        return (
            x + s * (u * math.cos(angle) - v * math.sin(angle)),
            y + s * (u * math.sin(angle) + v * math.cos(angle)),
            z + s * w,
        )

    def blob(u, v, w, r, h, mat):
        oval(m, *p(u, v, w), r * s, r * s, h * s, mat, 7)

    for side in (-1, 1):
        knee = (side * 0.101, 0.16 * side, 0.47)
        foot = (side * 0.11, 0.238 * side, 0.09)
        m.beam(p(0.089 * side, 0, 0.9), p(*knee), s * 0.147, jeans)
        m.beam(p(*knee), p(*foot), s * 0.114, jeans)
        m.box(
            *p(0.11 * side, 0.238 * side + 0.053, 0),
            s * 0.121,
            s * 0.249,
            s * 0.091,
            shoes,
            heading,
        )
        elbow = (0.229 * side, -0.094 * side, 1.125)
        hand = (0.212 * side, -0.172 * side + 0.092, 0.901)
        m.beam(p(0.158 * side, 0, 1.362), p(*elbow), s * 0.108, top)
        m.beam(p(*elbow), p(*hand), s * 0.09, top)
        blob(*hand, 0.053, 0.075, skin)
    m.cylinder(x, y, z + 0.806 * s, 0.163 * s, 0.541 * s, top, 9, 0.184 * s)
    blob(0, 0.006, 1.359, 0.182, 0.093, top)
    blob(0, 0, 1.463, 0.079, 0.117, skin)
    blob(0, 0.023, 1.595, 0.114, 0.136, skin)
    blob(0, -0.012, 1.659, 0.121, 0.104, hair)
    blob(0, -0.19, 1.127, 0.15, 0.225, hair)
    if seed % 3 == 1:
        blob(0, -0.113, 1.559, 0.079, 0.163, hair)
