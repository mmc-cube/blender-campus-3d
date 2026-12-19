"""Wuxi auditorium. Four intersecting gables around a stepped, off-centre crown.

The plan constrains the two nested squares. The approach and oblique pictures
show the southern gable and a side ridge, not four identical entrance halls.
"""

from itertools import pairwise

from geometry import material


def cross_gable(m, b, detail):
    spec = b["cross_gable"]
    w, d = (v / 2 for v in b["size_wh"])
    cy = d - w  # The ridge intersection is north of the footprint centre.
    ridge, eave = spec["ridge_z"], spec["eave_z"]
    a, cap = spec["terrace_width"] / 2, spec["cap_width"]
    stone = material("Porcelain", "f5f4ee")
    soffit = material("Hall_Soffit", "e5e4dc", 0.44, 0.12)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    metal = material("Hall_Zinc", "52565e", 0.52, 0.35)
    shadow = material("Reveal", "20272b")
    terra = material("Terracotta", "ba6038", 0.56)
    glass = material("Hall_Glazing", "4e6978", 0.08, 0.14)
    trim = material("Hall_Rail", "9ba6a8", 0.38, 0.42)
    slab = material("Hall_Spandrel", "2c3740", 0.48, 0.18)
    lamp = material("Lamp", "ffedba")
    plinth = 0.59

    def peak(u):
        return ridge - (ridge - eave) * min(1, abs(u) / w)

    def elevation(side, nx, ny):
        # u runs to the right when viewed from outside; v points out of the wall.
        out = w + 2 * cy if side == "south" else w

        def p(u, v, z):
            return nx * v - ny * u, cy + ny * v + nx * u, z

        def box(u, v, z, width, depth, height, mat):
            size = (depth, width) if nx else (width, depth)
            m.box(*p(u, v, z), *size, height, mat)

        # Each panel terminates at a hip or at the square central upstand.
        # Split the roof deck into dark standing-seam zinc above and pale
        # aluminium soffit below (34.jpg / 20.jpg show a light gable underside).
        for l, r in pairwise((-w, -a, 0, a, w)):
            ring = [(l, out), (r, out)]
            if abs(r) < out:
                ring.append((r, max(abs(r), a)))
            if abs(l) < out:
                ring.append((l, max(abs(l), a)))
            roof = [p(u, v, peak(u)) for u, v in ring]
            m.loft([(x, y, z - 0.17) for x, y, z in roof], roof, metal)
            if detail:
                m.loft(
                    [(x, y, z - 0.25) for x, y, z in roof],
                    [(x, y, z - 0.17) for x, y, z in roof],
                    soffit,
                )
        for s in (-1, 1):
            m.beam(p(0, out, ridge - 0.32), p(s * w, out, eave - 0.32), 0.94, stone)
            if detail:
                m.beam(
                    p(0, out, ridge + 0.163), p(s * w, out, eave + 0.163), 0.052, steel
                )
                m.beam(p(0, out, ridge - 0.85), p(s * w, out, eave - 0.85), 0.07, trim)
                # Crisp fascia panel joints along the raking white gable (20.jpg).
                for k in range(1, 10):
                    u = s * w * k / 10
                    box(u, out + 0.475, peak(u) - 0.78, 0.022, 0.014, 0.92, shadow)
                # Recessed soffit downlights along the front overhang.
                if side == "south":
                    for k in range(1, 6):
                        u = s * w * (k - 0.5) / 5.5
                        box(u, out - 1.15, peak(u) - 0.27, 0.22, 0.22, 0.025, lamp)
                for j in range(1, 22):
                    v = a + (out - a) * j / 22
                    u = min(v, w) * s
                    m.beam(p(0, v, ridge + 0.01), p(u, v, peak(u) + 0.01), 0.037, metal)
        if side == "south" and cy > 0:
            for s in (-1, 1):
                box(s * w, w + cy, eave - 0.8, 0.85, 2 * cy, 0.93, stone)
        l = -w - (2 * cy if nx == 1 else 0)
        r = w + (2 * cy if nx == -1 else 0)
        inset = 2.42
        left, right = l + inset, r - inset
        wall = out - inset
        if not detail:
            # Gable outline and two roof steps also survive in the light GLB.
            edges = sorted({left, right, 0, *[x for x in (-w, w) if left < x < right]})
            for u, v in pairwise(edges):
                m.face(
                    [
                        p(u, wall, 0),
                        p(v, wall, 0),
                        p(v, wall, peak(v)),
                        p(u, wall, peak(u)),
                    ],
                    stone,
                )
            return
        front = side == "south"
        posts = [w * (i + 0.5) / 5.5 for i in range(-5, 5)]
        # Align upper glazing mullions with the ten white column axes on the
        # front elevation (20.jpg / 34.jpg: 4 panes in the central bay, 3 per
        # outer bay) while keeping the recessed central door bay separate.
        if front:
            col_edges = [u for u in posts if left + 0.4 < u < right - 0.4]
            boundaries = sorted({left, -4.12, 4.12, right, *col_edges})
        else:
            boundaries = sorted(
                {left, 0, right, *[x for x in (-w, w) if left < x < right]}
            )
        for lo, hi in pairwise(boundaries):
            if front and abs(lo) <= 2.3 and abs(hi) <= 2.3:
                count = 4
            elif front and (lo >= 4.12 - 1e-6 or hi <= -4.12 + 1e-6):
                count = max(1, round((hi - lo) / 1.45))
            else:
                count = max(1, round((hi - lo) / 1.2))
            pitch = (hi - lo) / count
            foot = 4.2 if front and lo >= -4.12 - 1e-6 and hi <= 4.12 + 1e-6 else plinth
            for k in range(count):
                u = lo + pitch * k
                v = u + pitch
                h, H = peak(u) - 0.81, peak(v) - 0.81
                m.face(
                    [p(u, wall, foot), p(v, wall, foot), p(v, wall, H), p(u, wall, h)],
                    glass,
                )
                # Return the pane heads into the underside of the sheet roof.
                # Without this closure an oblique ray could see sky above the glass.
                m.face(
                    [
                        p(u, wall, h),
                        p(v, wall, H),
                        p(v, wall, H + 0.65),
                        p(u, wall, h + 0.65),
                    ],
                    shadow,
                )
                box(u, wall + 0.05, foot, 0.071, 0.132, h - foot, shadow)
                for z in (
                    4.23,
                    5.21,
                    6.67,
                    8.49,
                    10.3,
                    12.13,
                    14.04,
                    15.06,
                    17.5,
                    18.64,
                ):
                    if z + 0.07 < min(h, H):
                        box(u + pitch / 2, wall + 0.055, z, pitch, 0.14, 0.069, shadow)
                # Recessed interior floor/balcony spandrel backing behind glazing.
                for z in (4.38, 14.12):
                    if z + 0.8 < min(h, H):
                        box(
                            u + pitch / 2,
                            wall - 0.18,
                            z,
                            pitch - 0.04,
                            0.24,
                            0.78,
                            slab,
                        )
                        box(
                            u + pitch / 2,
                            wall + 0.004,
                            z,
                            pitch - 0.07,
                            0.038,
                            0.78,
                            trim,
                        )

        # Ten slender white posts on the entrance. The longer side elevations
        # have an extra return before reaching the southern eave.
        if nx and cy > 1:
            posts.extend([nx * (-w - cy * 0.42), nx * (-w - cy * 1.48)])
        for u in posts:
            box(u, out - 0.19, plinth, 0.338, 0.54, peak(u) - plinth - 0.56, stone)
        if not nx:
            for s in (-1, 1):
                box(
                    s * (w - 0.18),
                    out - 0.23,
                    plinth,
                    0.55,
                    0.63,
                    eave - 0.54 - plinth,
                    stone,
                )
        if not front:
            # Each side has a continuous lower screen; the unphotographed
            # rear is kept simple, without duplicating the entrance hardware.
            box((left + right) / 2, wall + 0.22, plinth, right - left, 0.42, 9.4, terra)
            if nx:
                n = round((right - left) / 2.45)
                for i in range(n):
                    u = left + (i + 0.5) * (right - left) / n
                    box(u, wall + 0.445, plinth, 0.93, 0.042, 9.4, shadow)
                    for j in range(20):
                        box(u, wall + 0.5, plinth + j * 0.47, 0.96, 0.16, 0.18, terra)
            return

        for i in range(4):
            u = (i - 1.5) * 2.06
            box(u, wall, plinth, 2.06, 0.09, 4.2 - plinth, glass)
            for offset in (-0.995, 0, 0.995):
                box(u + offset, wall + 0.07, plinth, 0.066, 0.13, 4.2 - plinth, shadow)
            for offset in (-0.14, 0.14):
                box(u + offset, wall + 0.16, 1.43, 0.034, 0.065, 0.83, steel)
            # Horizontal door push rails & header transom bar.
            box(u, wall + 0.145, 1.56, 1.88, 0.04, 0.04, steel)
            for z in (plinth, 3.37, 4.12):
                box(u, wall + 0.08, z, 2.06, 0.12, 0.087, shadow)
        # Six lines of recessed, dark slots per wing in the frontal photo, plus
        # horizontal terracotta rainscreen course seams across solid piers (20.jpg).
        for s in (-1, 1):
            edge = 4.12
            for j in range(6):
                mid = 6.08 + 2.55 * j
                end = mid - 0.51
                pier_w = end - edge
                pier_u = s * (edge + end) / 2
                box(pier_u, out - 1.33, plinth, pier_w, 1.01, 9.74, terra)
                for k in range(1, 20):
                    box(
                        pier_u,
                        out - 0.822,
                        plinth + k * 0.487,
                        pier_w - 0.02,
                        0.012,
                        0.018,
                        shadow,
                    )
                box(s * mid, out - 1.62, plinth, 1.02, 0.37, 9.74, shadow)
                for k in range(20):
                    box(
                        s * mid,
                        out - 1.33,
                        plinth + k * 0.487,
                        1.02,
                        1.01,
                        0.193,
                        terra,
                    )
                edge = mid + 0.51
            end_w = right - edge
            end_u = s * (edge + right) / 2
            box(end_u, out - 1.33, plinth, end_w, 1.01, 9.74, terra)
            for k in range(1, 20):
                box(
                    end_u,
                    out - 0.822,
                    plinth + k * 0.487,
                    end_w - 0.02,
                    0.012,
                    0.018,
                    shadow,
                )
        # No opaque signboard or permanent event banner. The lettering spans
        # two central posts on thin rails visible through the individual strokes.
        for dz in (-0.4, 0.36):
            box(0, out + 0.072, b["sign_mount"][2] + dz, 8.54, 0.087, 0.053, trim)

    m.box(0, 0, 0, 2 * w, 2 * d, plinth, stone)
    if detail:
        for i in range(3):
            m.box(
                0,
                -d - (i + 0.5) * 0.405,
                0,
                2 * w - 0.78,
                0.405,
                plinth - (i + 1) * 0.113,
                stone,
            )
    for side, x, y in (
        ("south", 0, -1),
        ("east", 1, 0),
        ("north", 0, 1),
        ("west", -1, 0),
    ):
        elevation(side, x, y)
    # Nested square / diamond / square. No inferred use for the top structure.
    base = peak(a) - 0.29
    lower = ridge + 0.65
    middle = lower + 1.56
    top = b["height"]
    m.box(0, cy, base, 2 * a, 2 * a, lower - base, stone)
    m.box(0, cy, lower, 2 * a + 0.18, 2 * a + 0.18, 0.11, metal)
    diamond = [(0, cy - a), (a, cy), (0, cy + a), (-a, cy)]
    m.prism(diamond, lower + 0.1, middle - lower - 0.1, stone)
    m.prism(diamond, middle, 0.1, metal)
    m.box(0, cy, middle + 0.1, cap, cap, top - middle - 0.21, stone)
    m.box(0, cy, top - 0.11, cap + 0.21, cap + 0.21, 0.11, metal)
    if detail:
        for i in (-1, 1):
            for z, span in ((lower + 0.11, 2 * a), (top, cap)):
                m.box(0, cy + i * span / 2, z - 0.075, span + 0.12, 0.08, 0.092, steel)
                m.box(i * span / 2, cy, z - 0.075, 0.08, span + 0.12, 0.092, steel)
            # Subtle architectural cladding joints on upper stepped crown walls (south.png).
            for z0, z1, span, count in (
                (base + 0.2, lower, 2 * a, 12),
                (middle + 0.15, top - 0.11, cap, 6),
            ):
                for k in range(1, count):
                    u = span * (k / count - 0.5)
                    m.box(
                        u, cy + i * (span / 2 + 0.008), z0, 0.02, 0.016, z1 - z0, shadow
                    )
                    m.box(
                        i * (span / 2 + 0.008), cy + u, z0, 0.016, 0.02, z1 - z0, shadow
                    )
                m.box(
                    0,
                    cy + i * (span / 2 + 0.008),
                    (z0 + z1) / 2,
                    span,
                    0.016,
                    0.022,
                    shadow,
                )
                m.box(
                    i * (span / 2 + 0.008),
                    cy,
                    (z0 + z1) / 2,
                    0.016,
                    span,
                    0.022,
                    shadow,
                )
