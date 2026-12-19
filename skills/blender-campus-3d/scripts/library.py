"""Wuxi library: glazed arcades, horizontal galleries under an oblique roof, and cable lantern."""

from math import pi

from geometry import material
from library_crown import crown
from library_entry import entrance
from library_galleries import galleries
from library_lakeside import lakeside
from library_section import Section


def archway(m, b):
    """The low masonry arch between the drums sits on the continuous plaza."""
    width, depth = b["size_wh"]
    h = b["height"]
    copper = material("Copper_Tile", "bc663e", 0.49, 0.12)
    shade = material("Copper_Shade", "a35232", 0.54, 0.18)
    n = 72
    # At the annex end a square corner at x=12.625 misses the tapered
    # wall by ~0.45 m at roof level. Extend only the concealed return.
    lap = 0.67 if b.get("id") == "CONN_LIB" else 0

    def curve(i):
        x = width * (i / n - 0.5) + (lap if i == n else 0)
        r = abs(x) / (width * 0.202)
        return x, h * (0.30 + 0.40 * max(0, 1 - r * r) ** 0.5) if r < 1 else 0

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
    seam = material("Panel_Joint", "744636", 0.5, 0.16)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    reveal = material("Reveal", "20272b")
    granite = material("Quay_Granite", "dedad1")
    for sign in (-1, 1):
        d = sign * (depth / 2 + 0.008)
        for j in range(3, 72, 3):
            x, z = curve(j)
            m.beam((x, d, z), (x, d, h), 0.022, seam)
        for j in range(1, 9):
            z = h * j / 9
            t = max(0, z / h - 0.30) / 0.40
            half = width * 0.202 * max(0, 1 - t * t) ** 0.5
            for s in (-1, 1):
                m.beam((s * half, d, z), (s * width / 2, d, z), 0.020, seam)
        # Crisp metal roof coping flashing along both outer top edges.
        m.beam(
            (-width / 2, sign * (depth / 2 - 0.02), h + 0.02),
            (width / 2 + lap, sign * (depth / 2 - 0.02), h + 0.02),
            0.075,
            steel,
        )
        # Fine dark arch-opening edge trim & ground granite kick-plinth on piers.
        for i in range(n):
            x, z = curve(i)
            y, w = curve(i + 1)
            if max(z, w) > 0:
                m.beam((x, d, z), (y, d, w), 0.036, reveal)
            else:
                m.box(
                    (x + y) / 2,
                    sign * (depth / 2 + 0.015),
                    0,
                    abs(y - x) + 0.005,
                    0.04,
                    0.24,
                    granite,
                )
        m.box(
            sign * (width / 2 - 0.05) + (lap if sign > 0 else 0),
            0,
            0,
            0.1,
            depth,
            h,
            copper,
        )


def library(m, b, massing=False):
    r, h = b["size_wh"][0] / 2, b["height"]
    trim = material("Library_Fascia", "b8c0c7", 0.31, 0.56)
    count = 192
    section = Section(r, h)
    p = section.point

    def strip(a, c, lo, hi, delta, mat):
        m.face(
            [p(a, lo, delta), p(c, lo, delta), p(c, hi, delta), p(a, hi, delta)], mat
        )

    # The glass is recessed behind the masonry, never laid over a solid cylinder.
    m.cylinder(0, 0, 0, section.wall(0), 0.27, trim, count)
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
        top = section.band(1)
        for j in range(count):
            a, c = 2 * pi * j / count, 2 * pi * (j + 1) / count
            if not in_portal(j):
                strip(a, c, 0.27, top, 0, white)
            m.face(
                [
                    p(a, top),
                    p(c, top),
                    p(c, section.eave(c) - 0.45),
                    p(a, section.eave(a) - 0.45),
                ],
                white,
            )
        crown(m, section, massing=True)
        return
    lakeside(m, section, count, in_portal)
    galleries(m, section, in_portal)
    crown(m, section)
