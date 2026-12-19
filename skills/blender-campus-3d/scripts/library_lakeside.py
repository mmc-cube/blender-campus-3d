"""Lake elevation of the Wuxi library. Upright glazing inside a flaring shell."""

from math import cos, degrees, sin, tau

from geometry import material


def lakeside(m, section, count, portal):
    tile = material("Copper_Tile", "bc663e", 0.49, 0.12)
    oxide = material("Copper_Shade", "a35232", 0.54, 0.18)
    seam = material("Panel_Joint", "744636", 0.5, 0.16)
    doors = material("Library_Lake_Doors", "344957", 0.09, 0.68)
    clear = material("Glass_Clear", "5e7b8a", 0.08, 0.12)
    lake = material("Glass_Lake", "92adb7", 0.045, 0.81)
    vent = material("Glass_Casement", "819aac", 0.055, 0.74)
    grass = material("Library_Verge", "636c36", 0.93)
    blue = material("Glass_Azure", "496373", 0.095, 0.55)
    spandrel = material("Glass_Smoke", "293c48", 0.13, 0.5)
    frame = material("Library_Frame", "2c3941", 0.32, 0.33)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    reveal = material("Reveal", "20272b")
    granite = material("Quay_Granite", "dedad1")
    p = section.point
    top = section.band(0)
    sill = 0.27
    # The two springing points of the main opening are visible in different
    # views. Keep both on shell joints; the high point falls just off-centre.
    arches = (
        (-50.625, -21.4, 9.375, 0.91),
        (30, 43.125, 56.25, 0.38),
        (-112.5, -87.1875, -61.875, 0.38),
    )

    def arch(t):
        angle = (degrees(t) + 180) % 360 - 180
        for start, peak, end, rise in arches:
            if start < angle < end:
                half = peak - start if angle < peak else end - peak
                u = (angle - peak) / half
                return max(sill, top * rise * (1 - u * u) ** 1.04)
        return sill

    def panel(a, c, left, right, high):
        m.face([p(a, left), p(c, right), p(c, high), p(a, high)], tile)
        m.beam(p(a, left, 0.009), p(a, high, 0.009), 0.024, seam)
        for n in range(1, 8):
            z = top * n / 8
            if max(left, right) < z < high:
                m.beam(p(a, z, 0.006), p(c, z, 0.006), 0.021, seam)

    def opening(j, lower, left, right, setback, *, jambs=(), door=False):
        """Close the cut with an actual soffit and reveals, not a decal.

        Only the masonry follows section.wall(z). The doors, jambs and
        reflected view through the arch must stay plumb over their full height.
        """
        a, c = tau * j / count, tau * (j + 1) / count
        radius = section.wall(lower) - setback

        def q(t, z, d=0):
            return ((radius + d) * cos(t), (radius + d) * sin(t), z)

        def pane(lo, hi, mat, d=0):
            m.face([q(a, lo, d), q(c, lo, d), q(c, hi, d), q(a, hi, d)], mat)

        m.face([p(a, left), q(a, left), q(c, right), p(c, right)], oxide)
        m.beam(p(a, left), p(c, right), 0.072, oxide)
        if max(left, right) > lower + 0.05:
            m.beam(
                q(a, max(lower, left), 0.036),
                q(c, max(lower, right), 0.036),
                0.068,
                frame,
            )
        if lower > sill:
            m.face([p(c, lower), q(c, lower), q(a, lower), p(a, lower)], oxide)
        for side in jambs:
            t, z = (a, left) if side == -1 else (c, right)
            m.face([p(t, lower), q(t, lower), q(t, z), p(t, z)][::side], oxide)
        # The backing overlaps the arch on the hidden side only. This also
        # closes the short triangular lights at the foot of the opening.
        h = max(left, right)
        leaf = door or 178 <= j < 184
        main = lower == sill and not door and (j >= 165 or j < 5)
        if main:
            # DSC_1860: the dark spandrel is a broad strip above the doors,
            # not a thin stripe pasted over an unbroken sheet of glass.
            # XYJG1 shows paired, darker upper lights either side of centre.
            head, band, rail = 2.43, 3.78, 4.74
            sash = j in (175, 176, 184, 185)
            # Recessed dark lobby wall & mezzanine slab edge strictly behind
            # the front glazing (0 px impact on library_projection arch contour).
            pane(lower, h, reveal, -3.2)
            if h > band:
                m.face(
                    [
                        q(a, band - 0.16, -3.2),
                        q(c, band - 0.16, -3.2),
                        q(c, band - 0.16, -0.46),
                        q(a, band - 0.16, -0.46),
                    ],
                    frame,
                )
                pane(band - 0.16, band + 0.08, frame, -0.46)
            for lo, hi, mat in (
                (lower, head, doors if leaf else lake),
                (head, band, spandrel),
                (band, rail, clear),
                (rail, 6.69, blue if sash else lake),
                (6.69, h, lake),
            ):
                if lo < min(hi, h):
                    pane(lo, min(hi, h), mat)
            rails = [0.33, 1.37, head, 3.12, band, rail, 5.63, 6.69, 7.65]
            if sash:
                for t in (a, c):
                    inset = t + (0.0018 if t == a else -0.0018)
                    m.beam(q(inset, rail, 0.078), q(inset, 6.69, 0.078), 0.043, frame)
        elif j in (138, 142, 150) and lower == sill:
            # Three bright projecting sashes in the low arch, XYJG1.
            # The leaf, dark recess and two short stays are distinct.
            bot, hinge = 1.28, 2.16
            pane(lower, bot, clear)
            pane(bot, hinge, spandrel, -0.055)
            pane(hinge, h, clear)
            u, v = a + 0.0016, c - 0.0016
            corners = [
                q(u, bot, 0.36),
                q(v, bot, 0.36),
                q(v, hinge, 0.06),
                q(u, hinge, 0.06),
            ]
            m.face(corners, vent)
            for r, s in zip(corners, corners[1:] + corners[:1]):
                m.beam(r, s, 0.053, frame)
            for t in (u, v):
                m.beam(q(t, bot, 0.06), q(t, bot + 0.31, 0.254), 0.026, steel)
            rails = [0.33, bot, hinge]
        else:
            pane(lower, h, doors if leaf else blue if j % 5 == 0 else clear)
            if lower > sill:
                rails = [lower + 0.06, 6.55, h - 0.06]
                mid_t = (a + c) / 2
                m.beam(q(mid_t, lower, 0.04), q(mid_t, h, 0.04), 0.055, frame)
            else:
                rails = [0.33, 2.49, 4.78, 5.94, 7.23]
                if not leaf:
                    rails.append(1.45)
        if leaf:
            pane(1.21, 1.26, steel, 0.019)
            t = c - 0.005 if j % 2 == 0 else a + 0.005
            m.beam(q(t, 0.99, 0.14), q(t, 1.91, 0.14), 0.036, steel)
            for z in (1.05, 1.86):
                m.beam(q(t, z), q(t, z, 0.14), 0.032, steel)
        # Cut each transom at the same chord as the terra-cotta return.
        for z in rails:
            if not lower < z < h:
                continue
            u, v = q(a, z, 0.04), q(c, z, 0.04)
            if z > min(left, right):
                f = (z - left) / (right - left)
                cut = tuple(x + f * (y - x) for x, y in zip(u, v))
                if left < right:
                    u = cut
                else:
                    v = cut
            m.beam(u, v, 0.069, frame)
        for t, z in ((a, left), (c, right)):
            if z > lower and (t == a or 1 in jambs):
                m.beam(q(t, lower, 0.044), q(t, z, 0.044), 0.085, frame)

    # Narrow green margins at the lower arch and at the springings of
    # the tall arch in DSC_1860/4798. Keep the doors and landing clear.
    for start, end in ((132, 159), (165, 176), (186, 197)):
        edge = [tau * j / count for j in range(start, end + 1)]
        inside = [p(t, 0)[:2] for t in edge]
        outside = [p(t, 0, 1.1)[:2] for t in reversed(edge)]
        m.prism(inside + outside, 0.1, 0.16, grass)
        m.line(outside, 0.084, 0.267, oxide, base=0.12)
        m.line(outside, 0.105, 0.278, granite, base=0.252)

    pier_doors = {161, 162, 163, 8, 9, 12, 13}
    upper = {
        j for j in range(count) if (15 <= j <= 26 or 133 <= j <= 158) and j % 4 < 2
    }

    def ends(j, group):
        return [s for s in (-1, 1) if j + s not in group]

    for j in range(count):
        if portal(j):
            continue
        a, c = tau * j / count, tau * (j + 1) / count
        left, right = arch(a), arch(c)
        if j in pier_doors:
            left = right = 2.57
            opening(j, sill, left, right, 0.56, jambs=ends(j, pier_doors), door=True)
        elif max(left, right) > sill:
            opening(j, sill, left, right, 0.37)
        high = 4.57 if j in upper else top
        panel(a, c, left, right, high)
        if j in upper:
            opening(j, high, top - 0.4, top - 0.4, 0.23, jambs=ends(j, upper))
            panel(a, c, top - 0.4, top - 0.4, top)
