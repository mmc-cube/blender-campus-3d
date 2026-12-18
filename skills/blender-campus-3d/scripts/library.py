"""Wuxi library: glazed arcades, horizontal galleries under an oblique roof, and cable lantern."""

from math import cos, pi, sin
from random import Random

from geometry import material
from library_entry import entrance


def archway(m, b):
    """The low masonry arch between the drums sits on the continuous plaza."""
    width, depth = b["size_wh"]
    h = b["height"]
    copper = material("Copper_Tile", "bc663e", 0.49, 0.12)
    shade = material("Copper_Shade", "a35232", 0.54, 0.18)
    n = 72

    def curve(i):
        x = width * (i / n - 0.5)
        return x, h * 0.69 * max(0, 1 - (x / (width * 0.233)) ** 2) ** 0.5

    for i in range(n):
        x, z = curve(i)
        y, w = curve(i + 1)
        for side in (-1, 1):
            d = side * depth / 2
            m.face([(x, d, z), (y, d, w), (y, d, h), (x, d, h)][::-side], copper)
        m.face(
            [
                (x, -depth / 2, h),
                (y, -depth / 2, h),
                (y, depth / 2, h),
                (x, depth / 2, h),
            ],
            shade,
        )
        m.face(
            [
                (x, -depth / 2, z),
                (x, depth / 2, z),
                (y, depth / 2, w),
                (y, -depth / 2, w),
            ],
            shade,
        )
    for sign in (-1, 1):
        m.box(sign * (width / 2 - 0.05), 0, 0, 0.1, depth, h, copper)


def library(m, b, massing=False):
    r, h = b["size_wh"][0] / 2, b["height"]
    rng = Random(125)
    copper = material("Copper_Tile", "bc663e", 0.49, 0.12)
    oxide = material("Copper_Shade", "a35232", 0.54, 0.18)
    alternate = material("Copper_Light", "be7046", 0.51, 0.18)
    seam = material("Panel_Joint", "744636", 0.5, 0.16)
    trim = material("Library_Fascia", "d5d3c8", 0.38, 0.32)
    glass = material("Glass_Clear", "627984", 0.095, 0.63)
    smoky = material("Glass_Smoke", "293c48", 0.13, 0.5)
    light = material("Glass_Azure", "496373", 0.095, 0.55)
    alu = material("Aluminium", "485663", 0.33, 0.58)
    cable = material("Stainless", "aaafb0", 0.26, 0.78)
    roof = material("Roof_StandingSeam", "7a8184", 0.34, 0.52)
    count = 192

    def radius(z):
        return r * (0.8 + 0.161 * z / h)

    def roof_z(t):
        return h * (0.711 + 0.12 * sin(t + 0.12))

    def p(t, z, delta=0):
        rad = radius(z) + delta
        return rad * cos(t), rad * sin(t), z

    def strip(a, c, lo, hi, delta, mat):
        m.face(
            [p(a, lo, delta), p(c, lo, delta), p(c, hi, delta), p(a, hi, delta)], mat
        )

    def rim(z, thickness, inset, mat):
        m.cylinder(0, 0, z, radius(z) + inset, thickness, mat, count)

    plinth = h * 0.206
    # The glass is recessed behind the masonry, never laid over a solid cylinder.
    rim(0, 0.27, 0, trim)
    entry = b.get("entrance_angle_deg")

    def in_portal(j):
        return (
            entry is not None
            and abs(((j + 0.5) * 360 / count - entry + 180) % 360 - 180) < 20.625
        )

    if entry is not None:
        entrance(m, entry, massing)
    if massing:
        # Do not close the entrance with a solid cylinder in the lightweight viewer.
        white = material("Massing_land", "ffcf8d")
        top = plinth + h * 0.104
        m.cylinder(0, 0, top, radius(top), h - top, white, count // 3, r)
        for j in range(count):
            if not in_portal(j):
                strip(2 * pi * j / count, 2 * pi * (j + 1) / count, 0.27, top, 0, white)
        return
    # The lake elevation has one full-height arch and lower glazed openings
    # on both sides. Rectangular doors occupy the solid piers, not the arch.
    lake_doors = material("Library_Lake_Doors", "344957", 0.14, 0.47)
    arches = [
        (-19.6875, 30.9375, 0.204),
        (43.125, 13.125, 0.084),
        (-87.1875, 25.3125, 0.084),
    ]

    def arch(t):
        for center, half_angle, rise in arches:
            ratio = ((t * 180 / pi - center + 180) % 360 - 180) / half_angle
            if abs(ratio) < 1:
                return h * rise * (1 - ratio**2) ** 0.78
        return 0.26

    for j in range(count):
        a, c = 2 * pi * j / count, 2 * pi * (j + 1) / count
        if in_portal(j):
            continue
        strip(a, c, 0.27, plinth, -1.13, smoky)
        z0, z1 = max(0.26, arch(a)), max(0.26, arch(c))
        pier_door = j in (161, 162, 163, 8, 9, 12, 13)
        if pier_door:
            z0 = z1 = 2.57
            strip(a, c, 0.27, 2.57, -0.25, lake_doors)
            for t in (a, (a + c) * 0.5, c):
                m.beam(p(t, 0.27, -0.19), p(t, 2.57, -0.19), 0.061, alu)
            for z in (0.31, 2.24, 2.54):
                m.beam(p(a, z, -0.19), p(c, z, -0.19), 0.065, alu)
            if j in (162, 9, 13):
                for t in ((a + c) * 0.5 - 0.003, (a + c) * 0.5 + 0.003):
                    m.beam(p(t, 0.96, -0.085), p(t, 1.74, -0.085), 0.031, cable)
            for t in (a, c):
                m.face(
                    [p(t, 0.27), p(t, 0.27, -0.32), p(t, 2.57, -0.32), p(t, 2.57)],
                    oxide,
                )
        m.face([p(a, z0), p(c, z1), p(c, plinth), p(a, plinth)], copper)
        m.beam(p(a, z0, 0.012), p(a, plinth, 0.012), 0.032, seam)
        for n in range(1, 7):
            z = plinth * n / 7
            if z > max(z0, z1):
                m.beam(p(a, z, 0.01), p(c, z, 0.01), 0.027, seam)
        if 15 <= j <= 26 or 133 <= j <= 158:
            strip(a, c, 4.9, plinth - 0.28, 0.047, light if j % 4 < 2 else copper)
            if j % 4 < 2:
                m.beam(p(a, 4.9, 0.068), p(a, plinth - 0.28, 0.068), 0.077, alu)
        if max(z0, z1) > 0.27:
            m.face([p(a, z0), p(a, z0, -1.15), p(c, z1, -1.15), p(c, z1)], oxide)
            m.beam(p(a, z0), p(c, z1), 0.09, oxide)
            if pier_door:
                continue
            # On the lake elevation the large glazed arch also contains a door group.
            if 175 <= j < 187:
                strip(a, c, 2.72, 3.49, -0.64, smoky)
            if 178 <= j < 184:
                strip(a, c, 0.27, 2.87, -0.76, lake_doors)
                strip(a, c, 2.87, plinth, -0.76, glass)
                strip(a, c, 1.21, 1.27, -0.667, alu)
                for z in (0.33, 2.49, 2.77):
                    m.beam(p(a, z, -0.69), p(c, z, -0.69), 0.09, alu)
                t = c - 0.005 if j % 2 == 0 else a + 0.005
                m.beam(p(t, 0.99, -0.58), p(t, 1.97, -0.58), 0.043, cable)
                for z in (1.05, 1.92):
                    m.beam(p(t, z, -0.76), p(t, z, -0.58), 0.04, cable)
            else:
                strip(a, c, 0.27, plinth, -0.76, rng.choice((glass, light, glass)))
            m.beam(p(a, 0.26, -0.69), p(a, plinth, -0.69), 0.102, alu)
            for z in (2.8, 3.2, 4.6, 6.25, 7.85):
                m.beam(p(a, z, -0.69), p(c, z, -0.69), 0.088, alu)

    # Horizontal slab datums. Only the final storey is clipped by the slope.
    for storey in range(6):
        z = plinth + storey * h * 0.104
        for j in range(count):
            if not storey and in_portal(j):
                continue
            a, c = 2 * pi * j / count, 2 * pi * (j + 1) / count
            za, zc = min(z + h * 0.104, roof_z(a)), min(z + h * 0.104, roof_z(c))
            if max(za, zc) <= z:
                continue
            za, zc = max(z + 0.01, za), max(z + 0.01, zc)
            top = min(za, zc)
            panel = j % 4 < 2
            offset = 0.03 if panel else -0.37
            finish = copper if panel else rng.choice((light, glass, light, smoky))
            m.face(
                [p(a, z, offset), p(c, z, offset), p(c, zc, offset), p(a, za, offset)],
                finish,
            )
            if j % 2 == 0:
                m.face(
                    [p(a, z, -0.4), p(a, z, 0.06), p(a, za, 0.06), p(a, za, -0.4)],
                    oxide,
                )
            m.beam(
                p(a, z, offset + 0.035),
                p(a, za, offset + 0.035),
                0.036 if panel else 0.082,
                seam if panel else alu,
            )
            for dz in (0.98, 2.26, 3.48) if panel else (1.07, 3.02):
                if top > z + dz:
                    m.beam(
                        p(a, z + dz, offset + 0.02),
                        p(c, z + dz, offset + 0.02),
                        0.022 if panel else 0.075,
                        seam if panel else alu,
                    )
            if j % 4 == 2 and top > z + 3.5:
                m.beam(
                    p(a, z + 1.19, -0.035),
                    p(a + 4 * pi / count, z + 1.19, -0.035),
                    0.063,
                    cable,
                )
                for k in range(7):
                    t = a + k * 4 * pi / (7 * count)
                    m.beam(p(t, z, -0.04), p(t, z + 1.19, -0.04), 0.025, alu)
            if top > z + 0.62:
                strip(a, c, z - 0.1, z + 0.49, 0.64, trim)
                strip(a, c, z - 0.22, z - 0.1, 0.61, alu)
                for ht in (z - 0.105, z + 0.49):
                    m.face(
                        [
                            p(a, ht, -0.43),
                            p(a, ht, 0.66),
                            p(c, ht, 0.66),
                            p(c, ht, -0.43),
                        ],
                        trim,
                    )
                m.beam(p(a, z - 0.1, 0.65), p(a, z + 0.49, 0.65), 0.023, alu)

    # Radial roof pans, inclined edge rail, service walk and vertical seam drum.
    for j in range(count):
        a, c = 2 * pi * j / count, 2 * pi * (j + 1) / count
        za, zc = roof_z(a), roof_z(c)
        cap_a, cap_c = p(a, za + 0.56, 1.1), p(c, zc + 0.56, 1.1)
        m.face([p(a, za - 0.27, 1.1), p(c, zc - 0.27, 1.1), cap_c, cap_a], trim)
        m.face(
            [
                p(a, za - 0.27, 1.1),
                p(a, za - 0.27, -0.51),
                p(c, zc - 0.27, -0.51),
                p(c, zc - 0.27, 1.1),
            ],
            alu,
        )
        hub_a = (r * 0.368 * cos(a), r * 0.368 * sin(a), h * 0.724)
        hub_c = (r * 0.368 * cos(c), r * 0.368 * sin(c), h * 0.724)
        m.face([cap_a, cap_c, hub_c, hub_a], roof)
        m.beam(cap_a, hub_a, 0.085, cable)
        m.beam(p(a, za + 0.5, 0.85), p(a, za + 1.45, 0.85), 0.054, cable)
        for dz in (1.05, 1.45):
            m.beam(p(a, za + dz, 0.85), p(c, zc + dz, 0.85), 0.048, cable)
    low, high = h * 0.69, h * 0.851
    m.cylinder(0, 0, low, r * 0.373, high - low, seam, 96, r * 0.416)
    for i in range(80):
        a, c = pi * i / 40 + 0.001, pi * (i + 1) / 40 - 0.001
        for j in range(4):

            def panel_point(t, s):
                d = r * (0.377 + 0.043 * s)
                return d * cos(t), d * sin(t), low + (high - low) * s

            v0, v1 = j / 4 + 0.004, (j + 1) / 4
            m.face(
                [
                    panel_point(a, v0),
                    panel_point(c, v0),
                    panel_point(c, v1),
                    panel_point(a, v1),
                ],
                rng.choice((copper, copper, copper, alternate)),
            )
    m.cylinder(0, 0, high, r * 0.425, 0.26, alu, 96)
    m.cylinder(0, 0, high + 0.25, r * 0.418, h * 0.067, roof, 96, 0.32)
    apex = (0, 0, h)
    for j in range(48):
        a = j * pi / 24
        anchor = (r * 0.413 * cos(a), r * 0.413 * sin(a), high + 0.26)
        m.beam(anchor, (0, 0, high + h * 0.07), 0.061, cable)
        if j % 8 == 0:
            m.beam(anchor, apex, 0.077, alu)
    m.cylinder(0, 0, high + 0.25, 0.14, h - high - 0.25, alu, 12)
