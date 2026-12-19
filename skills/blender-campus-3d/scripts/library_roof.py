"""Visible steps and seams of the Wuxi library roof, above the gallery cut.

The pale arc below the drum appears in DSC_1860. The plan distinguishes it
from the two rows of darker sectors. Neither implies any particular equipment.
"""

from math import tau

from geometry import material


def roof_sectors(m, rim, edge, roof, zinc, metal, shadow):
    light = material("Library_Terrace", "ded1bb", 0.59, 0.08)
    upstand = material("Library_Upstand", "d4a685", 0.62, 0.06)
    rail_white = material("Library_Roof_Rail", "dfe2e4", 0.34, 0.38)
    seam = material("Library_Tray", "504f50", 0.62, 0.13)
    dark = material("Library_Bay", "575957", 0.55, 0.21)
    count = 24
    pitch = tau / count

    # The outer gutter follows the eave. On the low side there is a distinct
    # step down from the level path. Elsewhere let the roof run up to it.
    def ring(t, f, dz=0, *, terrace=False):
        inner, outer = rim(t), edge(t, 0.45, -0.53)
        x, y, z = (a + f * (b - a) for a, b in zip(inner, outer))
        if terrace:
            z = inner[2] - 1.14 + (outer[2] - inner[2]) * f * 0.66
        return x, y, z + dz

    def wall(a, c, high, low, mat):
        m.face([low(a), low(c), high(c), high(a)], mat)

    def landing(a, c):
        def inside(t):
            return ring(t, 0, terrace=True)

        def outside(t):
            return ring(t, 0.595, terrace=True)

        def lip(t):
            return ring(t, 0.595)

        m.face([inside(a), outside(a), outside(c), inside(c)], light)
        wall(a, c, rim, inside, light)
        wall(c, a, lip, outside, light)
        m.beam(inside(a), outside(a), 0.035, zinc)
        m.beam(outside(a), outside(c), 0.078, metal)
        # Bright pale-silver vertical-picket safety railing clearly visible
        # along the terrace edge in DSC_1860 and DSC_4798-1.
        for j in range(3):
            t = a + (c - a) * j / 3
            w_post = 0.042 if j == 0 else 0.022
            m.beam(
                ring(t, 0.595, 0, terrace=True),
                ring(t, 0.595, 1.02, terrace=True),
                w_post,
                rail_white,
            )
        for z, thick in ((0.14, 0.034), (1.02, 0.052)):
            m.beam(
                ring(a, 0.595, z, terrace=True),
                ring(c, 0.595, z, terrace=True),
                thick,
                rail_white,
            )

    def tray(a, c, inner, outer, low, high, finish, end):
        # The vertical dark return under the high edge remains visible even
        # when the sun is on the other side of the building.
        corners = [(a, outer, low), (c, outer, high), (c, inner, high), (a, inner, low)]
        m.loft(
            [ring(t, f, h - 0.105) for t, f, h in corners],
            [ring(*args) for args in corners],
            finish,
        )
        m.beam(ring(a, inner, low), ring(a, outer, low), 0.036, zinc)
        if end:
            u, v = ring(c, inner, high), ring(c, outer, high)
            m.beam(u, v, 0.063, metal)
            m.face([ring(c, inner), ring(c, outer), v, u], shadow)
            for f in (inner, outer):
                m.beam(ring(c, f), ring(c, f, high), 0.082, zinc)

    for sector in range(count):
        # Six sectors on the lake-facing side of the drum. Use shared
        # boundary angles for the deck and the adjoining roof, not overlays.
        terrace = sector in (19, 20, 21, 22, 23, 0)
        rear = 7 <= sector <= 12
        for strip in range(8):
            k = sector * 8 + strip
            a, c = k * tau / 192, (k + 1) * tau / 192
            inner = 0.595 if terrace else 0
            m.face([ring(a, inner), ring(a, 1), ring(c, 1), ring(c, inner)], seam)
            if terrace:
                landing(a, c)
                if k in (19 * 8, 7):
                    t, sign = (a, 1) if k == 19 * 8 else (c, -1)
                    m.face(
                        [
                            rim(t),
                            ring(t, inner),
                            ring(t, inner, terrace=True),
                            ring(t, 0, terrace=True),
                        ][::sign],
                        light,
                    )
            elif rear:
                # Curved sandstone-terracotta penthouse upstand behind the drum,
                # visible in both DSC_1860 (left of drum) and DSC_4798-1 (right of drum)
                # with a pale safety railing along its top parapet.
                z = rim(a)[2] + 8.3
                pts = [ring(a, 0.024), ring(a, 0.42), ring(c, 0.42), ring(c, 0.024)]
                m.loft(pts, [(x, y, z) for x, y, _ in pts], upstand)
                for u, v in ((pts[1], pts[2]), (pts[0], pts[3])):
                    m.beam((*u[:2], z), (*v[:2], z), 0.14, metal)
                    m.beam((*u[:2], z - 0.28), (*v[:2], z - 0.28), 0.075, zinc)
                if strip % 2 == 0:
                    m.beam(pts[0], (*pts[0][:2], z), 0.036, zinc)
                    m.beam(pts[1], (*pts[1][:2], z), 0.036, zinc)
                # Parapet safety rail along the outer top edge of the rear upstand.
                p1, p2 = pts[1][:2], pts[2][:2]
                m.beam((*p1, z + 0.02), (*p1, z + 0.95), 0.036, rail_white)
                for rz, rt in ((0.48, 0.024), (0.95, 0.044)):
                    m.beam((*p1, z + rz), (*p2, z + rz), rt, rail_white)
                if sector == 12 and strip == 7:
                    m.beam((*p2, z + 0.02), (*p2, z + 0.95), 0.036, rail_white)
            m.beam(ring(a, inner, 0.028), ring(a, 1, 0.028), 0.049, zinc)
            # Split at the annular break observed from above, instead of a
            # single smooth cone or a single row of radial wedges.
            u = a + (0.016 * pitch if not strip else 0)
            v = c - (0.016 * pitch if strip == 7 else 0)
            if not terrace:
                start = 0.435 if rear else 0.033
                tray(
                    u,
                    v,
                    start,
                    0.595,
                    0.14 + 0.08 * strip,
                    0.22 + 0.08 * strip,
                    dark if rear else roof,
                    strip == 7,
                )
            tray(
                u,
                v,
                0.63,
                0.951,
                0.13 + 0.034 * strip,
                0.164 + 0.034 * strip,
                roof,
                strip == 7,
            )
            m.beam(ring(a, 0.61, 0.09), ring(c, 0.61, 0.09), 0.12, zinc)
