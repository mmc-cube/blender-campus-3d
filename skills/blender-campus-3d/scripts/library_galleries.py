"""Visible module rhythm of the Wuxi library; cut partial bays at the eave."""

from math import cos, sin, tau

from geometry import material


def galleries(m, s, portal):
    glass = material("Glass_Library", "395979", 0.073, 0.69)
    blue = material("Glass_Azure", "496373", 0.095, 0.55)
    shade = material("Glass_Smoke", "293c48", 0.13, 0.5)
    vent = material("Glass_Casement", "819aac", 0.055, 0.74)
    metal = material("Library_Rebate", "353c43", 0.52, 0.22)
    frame = material("Library_Frame", "2c3941", 0.32, 0.33)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    interior = material("Reveal", "20272b")
    trim = material("Library_Fascia", "b8c0c7", 0.31, 0.56)
    side = material("Library_Soffit", "9d9f9e", 0.57, 0.21)
    base = material("Library_Screen", "693c2a", 0.74)
    clay = material("Library_Screen_Ribs", "c48254", 0.58)
    clay_deep = material("Library_Screen_Ribs_Deep", "b57146", 0.6)
    toe = material("Library_Screen_Return", "9b5331", 0.62)

    # The gallery steps out at each belt. It is not a single slanted pane:
    # in the lake photograph even the jambs by the silhouette are upright.
    def p(t, z, offset):
        return (radius + offset) * cos(t), (radius + offset) * sin(t), z

    def top(t):
        return s.eave(t) - 0.45

    def span(a, b, z):
        """Clip the angular range to the cut plane before drawing the verticals."""
        za, zb = top(a), top(b)
        if min(za, zb) >= z:
            return a, b
        if max(za, zb) <= z:
            return None
        u, v = a, b
        for _ in range(15):
            mid = (u + v) / 2
            if (top(mid) < z) == (za < z):
                u = mid
            else:
                v = mid
        return (v, b) if za < z else (a, u)

    def sheet(a, b, lo, hi, d, mat):
        limit = span(a, b, lo)
        if not limit:
            return
        u, v = limit
        zu, zv = min(top(u), hi), min(top(v), hi)
        pts = [p(u, lo, d), p(v, lo, d)]
        if zv - lo > 0.0001:
            pts.append(p(v, zv, d))
        if zu - lo > 0.0001:
            pts.append(p(u, zu, d))
        if len(pts) >= 3:
            m.face(pts, mat)

    def return_edge(t, lo, hi, left):
        h = min(hi, top(t))
        if h > lo:
            m.face(
                [p(t, lo, -0.36), p(t, lo, 0.075), p(t, h, 0.075), p(t, h, -0.36)][
                    ::left
                ],
                toe,
            )

    def horizontal(a, b, z, d, thick, mat):
        clipped = span(a, b, z)
        if clipped:
            u, v = clipped
            if v - u > 0.0001:
                m.beam(p(u, z, d), p(v, z, d), thick, mat)

    def belt(a, b, z):
        # Cover the setback of the panes below and the projection of the
        # storey above. Fascia panels retain their original flared profile.
        p = s.point
        lo, hi = z - 0.48, z + 0.48
        clipped = span(a, b, lo)
        if not clipped:
            return
        a, b = clipped
        za, zb = min(top(a), hi), min(top(b), hi)
        panel = [p(a, lo, 0.86), p(b, lo, 0.86)]
        if zb > lo + 0.0001:
            panel.append(p(b, zb, 0.86))
        if za > lo + 0.0001:
            panel.append(p(a, za, 0.86))
        if len(panel) >= 3:
            m.face(panel, trim)
        m.face([p(a, lo, -0.86), p(b, lo, -0.86), p(b, lo, 0.86), p(a, lo, 0.86)], side)
        m.face([p(a, za, -0.44), p(a, za, 0.86), p(b, zb, 0.86), p(b, zb, -0.44)], side)
        if za > lo + 0.05:
            m.beam(p(a, lo, 0.866), p(a, za, 0.866), 0.022, metal)
        m.beam(p(a, lo + 0.015, 0.84), p(b, lo + 0.015, 0.84), 0.048, metal)

    def screen(a, b, z, h, key=0):
        # Thin horizontal and vertical blades sit proud of a darker reveal.
        # The lattice is visible in XYJG1; pitch is schematic. Flat ribbons
        # keep the exchange mesh well below the cost of thousands of boxes.
        if z >= max(top(a), top(b)):
            return
        rib = clay_deep if key % 3 == 0 else clay
        mid = (a + b) / 2
        sheet(a, mid, z, h, 0, base)
        sheet(mid, b, z, h, 0, base)
        return_edge(a, z, h, 1)
        return_edge(b, z, h, -1)
        count = max(1, round((b - a) * s.wall(z) / 0.126))
        for j in range(count):
            u = a + (b - a) * j / count
            sheet(u, u + 0.32 * (b - a) / count, z, h, 0.052, rib)
        for j in range(1, round((min(h, max(top(a), top(b))) - z) / 0.121) + 1):
            y = z + j * 0.121
            if y < h:
                sheet(a, b, y, min(y + 0.036, h), 0.077, rib)

    def window(a, b, z, h, n, key):
        # First ribbons read mostly as pairs, the taller glass groups as triples.
        # Recessed backing planes and operable awning sashes add authentic facade
        # depth without shifting the outer silhouette.
        for i in range(n):
            u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            sheet(u, v, z, h, -1.15, interior)
            if h - 0.18 < min(top(u), top(v)):
                horizontal(u, v, h - 0.14, -0.76, 0.24, side)
            sheet(u, v, z, h, -0.36, blue if (i + key) % 3 == 0 else glass)
            if (key + 3 * i) % 9 == 0 and z + 2.22 < min(h, top(u), top(v)):
                # Recessed dark pocket with a top-hung outward-projecting awning
                # sash staying strictly inside radius - 0.17 m (0 px side_dx delta).
                sheet(u, v, z + 0.78, z + 2.22, -0.385, shade)
                horizontal(u, v, z + 2.22, -0.283, 0.052, frame)
                for t in (u, v):
                    m.beam(p(t, z + 0.78, -0.276), p(t, z + 2.22, -0.276), 0.052, frame)
                u_in, v_in = u + 0.0009, v - 0.0009
                if v_in > u_in + 1e-4:
                    corners = [
                        p(u_in, z + 0.78, -0.17),
                        p(v_in, z + 0.78, -0.17),
                        p(v_in, z + 2.22, -0.34),
                        p(u_in, z + 2.22, -0.34),
                    ]
                    m.face(corners, vent)
                    for r0, r1 in zip(corners, corners[1:] + corners[:1]):
                        m.beam(r0, r1, 0.042, frame)
                    for t in (u_in, v_in):
                        m.beam(
                            p(t, z + 0.86, -0.34),
                            p(t, z + 1.06, -0.21),
                            0.022,
                            steel,
                        )
            if i == 0 and min(h, top(a)) > z + 0.04:
                m.beam(p(a, z, -0.32), p(a, min(h, top(a)), -0.32), 0.096, frame)
            if min(h, top(v)) > z + 0.04:
                m.beam(p(v, z, -0.32), p(v, min(h, top(v)), -0.32), 0.083, frame)
            horizontal(u, v, z + 0.04, -0.31, 0.068, frame)
            for dz in (0.78, 3.42):
                if z + dz < h:
                    horizontal(u, v, z + dz, -0.312, 0.08, frame)
            if (i == 1 or n == 2) and z + 2.22 < h:
                horizontal(u, v, z + 2.22, -0.315, 0.061, frame)

    missing = [j for j in range(192) if portal(j)]
    cut = (missing[0] * tau / 192, (missing[-1] + 1) * tau / 192) if missing else None
    for i, fraction in enumerate((0.53, 0.49, 0.425, 0.325, 0.32, 0.32)):
        z = s.band(i)
        radius = s.wall((z + s.band(i + 1)) / 2)
        # Only the projecting canopy intersects the lowest glazing ribbon.
        limit = s.band(i + 1) if i < 5 else s.height
        for j in range(192):
            if not i and portal(j):
                continue
            a, b = tau * j / 192, tau * (j + 1) / 192
            belt(a, b, z)
        # Bay pitch (~7.8 degrees) from the spacing of the glazed lights
        # in the two lake views. Preserve the stagger between the ribbons.
        # Intersect with the exact portal cut, independently of bay count.
        phase = (1.2, -1.35, -4.7, -1.6, -4.7, -1.6)[i] * tau / 360
        pitch = tau / 46
        for j in range(46):
            center = phase + j * pitch
            a = center - pitch * (0.5 + fraction / 2)
            split = center - pitch * (0.5 - fraction / 2)
            b = a + pitch
            lo, hi = z + 0.47, limit - 0.47
            if max(top(a), top(b)) < lo:
                continue
            spans = [(a, b)]
            if not i and cut:
                start, end = cut
                spans = [(a, min(b, start)), (max(end, a), b)]
            for left, right in spans:
                if right - left < 1e-6:
                    continue
                if left < split:
                    screen(left, min(right, split), lo, hi, 5 * i + j)
                if split < right:
                    window(
                        max(left, split), right, lo, hi, 2 if i < 3 else 3, 5 * i + j
                    )
