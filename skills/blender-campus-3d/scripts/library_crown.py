"""The sloped perimeter, annular deck, flared upper drum and cable-supported crown."""

from math import cos, radians, sin, tau

from geometry import material
from library_roof import roof_sectors


def crown(m, section, massing=False):
    r, h = section.radius, section.height
    eave, collar, apex = section.eave, section.collar, section.apex
    plain = material("Massing_land", "ffcf8d") if massing else None
    fascia = plain or material("Library_Fascia", "b8c0c7", 0.31, 0.56)
    shadow = plain or material("Library_Rebate", "353c43", 0.52, 0.22)
    reveal = plain or material("Reveal", "20272b")
    roof = plain or material("Library_Roof", "8d8983", 0.67, 0.12)
    zinc = plain or material("Library_Rib", "756f66", 0.5, 0.32)
    metal = plain or material("Stainless", "aaafb0", 0.26, 0.78)
    stay = plain or material("Library_Stay", "c2cbd2", 0.28, 0.72)
    tile = plain or material("Library_Drum", "ab5838", 0.54, 0.09)
    panel = plain or material("Library_Drum_Light", "b15d3d", 0.52, 0.08)
    joint = plain or material("Panel_Joint", "744636", 0.5, 0.16)
    cap = plain or material("Library_Cap", "7c98ad", 0.11, 0.35)
    n = 64 if massing else 192
    deck = h * 0.565

    def p(t, radius, z):
        return (radius * cos(t), radius * sin(t), z)

    def edge(t, dz, dr=0):
        return p(t, section.eave_radius(t) + dr, eave(t) + dz)

    def rim(t, dz=0):
        return p(t, r * 0.535, deck + dz)

    for j in range(n):
        a, c = tau * j / n, tau * (j + 1) / n
        # Continuous return under the edge. No vertical extension of the
        # highest storey through the oblique roof, even in the lightweight mesh.
        m.face([edge(a, -0.45), edge(c, -0.45), edge(c, 0.45), edge(a, 0.45)], fascia)
        m.face(
            [
                edge(a, -0.45),
                section.point(a, eave(a) - 0.45, -1.03),
                section.point(c, eave(c) - 0.45, -1.03),
                edge(c, -0.45),
            ],
            shadow,
        )
        m.face(
            [edge(a, 0.45), edge(c, 0.45), edge(c, 0.45, -0.53), edge(a, 0.45, -0.53)],
            fascia,
        )
        if massing:
            m.face([edge(a, 0.45, -0.53), edge(c, 0.45, -0.53), rim(c), rim(a)], roof)
        m.face([rim(a), rim(c), p(c, 0.363 * r, deck), p(a, 0.363 * r, deck)], fascia)
        if massing:
            continue
        m.beam(edge(a, -0.45, 0.002), edge(a, 0.45, 0.002), 0.025, zinc)
        m.beam(rim(a, 0.06), rim(c, 0.06), 0.12, zinc)
        # Guard on the inner walkway; fine sloped lip along the outer return.
        for k in range(3):
            t = a + (c - a) * k / 3
            m.beam(rim(t), rim(t, 0.93), 0.031, metal)
        for z in (0.28, 0.9):
            m.beam(rim(a, z), rim(c, z), 0.055, metal)
        m.beam(edge(a, 0.44, -0.32), edge(a, 0.78, -0.32), 0.044, metal)
        m.beam(edge(a, 0.78, -0.32), edge(c, 0.78, -0.32), 0.049, metal)

    def equipment():
        # Only the paired circular silhouettes and a dark panel on the
        # photographed side are known; do not infer an entire service floor.
        def at(angle, radius, offset, z):
            t = radians(angle)
            return (
                radius * cos(t) - offset * sin(t),
                radius * sin(t) + offset * cos(t),
                deck + z,
            )

        def disc(angle, offset, radius, y):
            return [
                at(
                    angle,
                    y,
                    offset + radius * cos(i * tau / 24),
                    0.77 + radius * sin(i * tau / 24),
                )
                for i in range(24)
            ]

        for angle in (-58, -20):
            d = 0.421 * r
            m.box(*at(angle, d, 0, 0), 1.39, 3.06, 0.17, shadow, angle)
            for offset in (-0.75, 0.75):
                m.loft(
                    disc(angle, offset, 0.65, d - 0.61),
                    disc(angle, offset, 0.65, d + 0.62),
                    shadow,
                )
                m.loft(
                    disc(angle, offset, 0.56, d + 0.615),
                    disc(angle, offset, 0.56, d + 0.69),
                    reveal,
                )
                m.loft(
                    disc(angle, offset, 0.12, d + 0.68),
                    disc(angle, offset, 0.12, d + 0.73),
                    zinc,
                )
                for i in range(0, 12, 3):
                    m.beam(
                        disc(angle, offset, 0.56, d + 0.71)[i],
                        disc(angle, offset, 0.56, d + 0.71)[i + 12],
                        0.032,
                        shadow,
                    )

        for u in (-0.94, 0.94):
            m.beam(at(-76, 0.381 * r, u, 0), at(-76, 0.395 * r, u, 2.32), 0.077, zinc)
        m.face(
            [at(-76, 0.381 * r, u, 0) for u in (-0.95, 0.95)]
            + [at(-76, 0.395 * r, u, 2.32) for u in (0.95, -0.95)],
            reveal,
        )
        # Fine stainless vertical safety/access handrail bar beside the drum door.
        m.beam(at(-76, 0.388 * r, 1.12, 0), at(-76, 0.402 * r, 1.12, 2.18), 0.038, metal)

    if not massing:
        roof_sectors(m, rim, edge, roof, zinc, metal, shadow)
        equipment()

    # A low-resolution version still has the same side silhouette and mast.
    if massing:
        m.cylinder(
            0, 0, deck - 0.18, r * 0.38, collar - deck + 0.18, tile, 64, r * 0.435
        )
        m.cylinder(0, 0, collar, r * 0.435, apex - collar, cap, 48, 0.13)
    else:

        def drum(t, f):
            return p(t, r * (0.38 + 0.055 * f), deck + (collar - deck) * f)

        m.cylinder(
            0, 0, deck - 0.08, r * 0.379, collar - deck + 0.08, joint, 96, r * 0.434
        )
        for j in range(96):
            a, c = tau * j / 96 + 0.00085, tau * (j + 1) / 96 - 0.00085
            col_mat = panel if (j % 5 == 0) else tile
            for k in range(6):
                low, high = k / 6 + 0.0035, (k + 1) / 6
                m.beam(drum(a, low), drum(c, low), 0.029, joint)
                m.face(
                    [drum(a, low), drum(c, low), drum(c, high), drum(a, high)],
                    col_mat,
                )
        # Dark shadow drip flashing under the skylight collar ring & dark interior soffit.
        m.cylinder(0, 0, collar - 0.15, r * 0.438, 0.06, shadow, 96)
        m.cylinder(0, 0, collar - 0.09, r * 0.436, 0.12, zinc, 96)
        m.cylinder(0, 0, collar - 0.12, r * 0.422, 0.08, reveal, 64)
        m.cylinder(0, 0, collar + 0.03, r * 0.431, apex - collar - 0.03, cap, 96, 0.13)

        def cone(t, f):
            return p(
                t,
                0.431 * r * (1 - f) + 0.13 * f,
                collar + 0.037 + f * (apex - collar - 0.03),
            )

        for j in range(96):
            a, c = tau * j / 96, tau * (j + 1) / 96
            if not j % 2:
                m.beam(cone(a, 0), cone(a, 0.96), 0.046, metal)
            for k in range(1, 9):
                m.beam(cone(a, k / 9), cone(c, k / 9), 0.041, zinc)
        # Machined conical steel apex hub where the central mast emerges.
        m.cylinder(0, 0, apex - 0.24, 0.88, 0.28, stay, 24, 0.18)
        for j in range(8):
            t = tau * j / 8
            m.beam(
                p(t, r * 0.431, collar - 0.02),
                p(t, r * 0.426, collar + 0.22),
                0.11,
                stay,
            )
    m.cylinder(0, 0, apex - 0.14, 0.105, h - apex + 0.14, stay, 12)
    for j in range(8):
        t = tau * j / 8
        m.beam(p(t, r * 0.428, collar + 0.05), (0, 0, h - 0.12), 0.065, stay)
