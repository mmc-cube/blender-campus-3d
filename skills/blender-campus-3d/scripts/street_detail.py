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


def border(m, shrubs, x, y, z, length, angle, variant=0):
    """Seat-height stone kerb, groundcover, clipped shrubs and a lower flowering ribbon."""
    rng = Random(round(x * 622 + y))
    dark = material("Basalt", "292827", 0.32, 0.22)
    plants = [material("Plant_" + s, s, 0.87) for s in ("405924", "6a8135", "8d9e28", "536414", "96412e")]
    bloom = material("Petals_Red", "ca382e") if variant % 2 else material("Petals_Yellow", "e4b629")
    co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    m.box(x, y, z, length, 1.91, 0.22, dark, angle)
    m.box(x, y, z + 0.22, length - 0.21, 1.76, 0.29, plants[0], angle)
    count = max(2, round(length / 0.79))
    for j in range(count):
        p = (j + 0.5 - count / 2) * length / count
        for q in (-0.51, 0.32):
            u, v = x + p * co - q * si, y + p * si + q * co
            large = q > 0 and 1 < j < count - 1 and j % 4 == 2
            size = rng.uniform(0.77, 1.23) if large else rng.uniform(0.26, 0.45)
            mat = rng.choice(plants) if q > 0 else plants[variant % 3 + 1]
            radii = (size * 0.7 + 0.25, size * 0.69 + 0.19, size * 0.77)
            shrubs.append(((u, v, z + 0.39 + size * 0.31), radii, mat.name.split("_")[1]))
            oval(m, u, v, z + 0.39 + size * 0.31, *(v * 0.93 for v in radii), mat, 8, 0.08)
            if q < 0:
                for k in range(5):
                    a = p + rng.uniform(-0.34, 0.34)
                    b = q + rng.uniform(-0.21, 0.21)
                    oval(
                        m,
                        x + a * co - b * si,
                        y + a * si + b * co,
                        z + 0.39 + size * 1.083,
                        0.083,
                        0.083,
                        0.074,
                        bloom,
                        5,
                        0.23,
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
        slat(0.88 * s, 0, 0, 0.15, 0.49, 0.39, steel)
        slat(0.88 * s, 0.26, 0.34, 0.063, 0.074, 0.51, steel)
    for k in range(5):
        slat(0, k * 0.104 - 0.21, 0.39, 2.23, 0.09, 0.065, wood)
    for k in range(3):
        slat(0, 0.224, 0.56 + k * 0.11, 2.23, 0.057, 0.094, wood)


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
        return [(x + r * u, y + r * v, z + top) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]

    m.loft(square(0.28, h), square(0.81, h + 0.44), frame)
    m.box(x, y, z + h + 0.44, 1.69, 1.69, 0.076, metal)


def pedestrian(m, x, y, z, heading, seed):
    """Neutral scale figure with a stride, soft jacket, shoes and a daypack."""
    rng = Random(seed)
    angle = math.radians(heading)
    s = rng.uniform(0.92, 1.045)
    skin = material("Skin", "c79574")
    hair = material("Hair", "221e1b")
    top = rng.choice([material("Jacket_" + c, c) for c in ("e7e3dc", "344351", "962f26", "607487", "ae9364")])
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
        m.box(*p(0.11 * side, 0.238 * side + 0.053, 0), s * 0.121, s * 0.249, s * 0.091, shoes, heading)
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
