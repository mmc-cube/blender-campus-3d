"""Lake-facing openings of the Wuxi library annex (local angles in degrees)."""

from math import cos, radians, sin

from geometry import material


def annex(m, b, r, h, brick, glass, alu):
    taper = b["roof_inset"]
    joint = material("Panel_Joint", "744636", 0.5, 0.16)
    dark = material("Reveal", "20272b")
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    smoke = material("Glass_Smoke", "293c48", 0.13, 0.5)
    vent = material("Glass_Casement", "819aac", 0.055, 0.74)
    shade = material("Copper_Shade", "a35232", 0.54, 0.18)
    coping = material("Library_Upstand", "d4a685", 0.62, 0.06)
    head = 2.58
    # Centre, half-span, rise, half-door angle, half-canopy angle.
    bays = [(-88, 32, 0.725, 10, 24), (-12, 34, 0.45, 6, 12)]

    def local(a, x, y, z):
        c, s = cos(radians(a)), sin(radians(a))
        return x * c - y * s, x * s + y * c, z

    def p(a, z, offset=0):
        return local(a, r - taper * z / h + offset, 0, z)

    def rise(a):
        for axis, span, peak, _, _ in bays:
            # The tall arch springs from the connector pier; its left jamb
            # must not run on through the archway wall into the passage.
            width = 16 if axis == -88 and a < axis else span
            if abs(a - axis) < width:
                # The tall window springs more steeply from its pier than
                # from the free side. Do not pull its foot into the arcade.
                power = 0.58 if width == 16 else 1.0
                return h * peak * (1 - ((a - axis) / width) ** 2) ** power
        return 0

    def cross(a, z, offset, width, mat, above):
        # Clip at the very same faceted arch used for the return and glass.
        u, v = rise(a), rise(a + 2)
        left, right = p(a, z, offset), p(a + 2, z, offset)
        if (above and z <= min(u, v)) or (not above and z >= max(u, v)):
            return
        if min(u, v) < z < max(u, v):
            t = (z - u) / (v - u)
            cut = tuple(x + t * (y - x) for x, y in zip(left, right))
            if (z >= u) == above:
                right = cut
            else:
                left = cut
        m.beam(left, right, width, mat)

    for a in range(-132, 228, 2):
        c = a + 2
        u, v = rise(a), rise(c)
        m.face([p(a, u), p(c, v), p(c, h), p(a, h)], brick)
        if a % 6 == 0:
            m.beam(p(a, u, 0.004), p(a, h, 0.004), 0.024, joint, floor=0)
        for k in range(1, 7):
            cross(a, k * h / 7, 0.004, 0.024, joint, True)
        if not max(u, v):
            continue
        m.face([p(a, u), p(a, u, -0.26), p(c, v, -0.26), p(c, v)], shade)
        m.beam(p(a, u, -0.22), p(c, v, -0.22), 0.075, dark, floor=0)
        doorway = any(abs(a + 1 - axis) < door for axis, _, _, door, _ in bays)
        base = head if doorway else 0
        pane = [p(a, base, -0.26), p(c, base, -0.26)]
        if v > base:
            pane.append(p(c, v, -0.26))
        if u > base:
            pane.append(p(a, u, -0.26))
        m.face(pane, glass)
        # Interior 2F dark spandrel slab band visible behind the tall annex arch.
        if abs(a + 1 + 88) < 32 and min(u, v) > 3.54:
            m.face(
                [
                    p(a, 3.22, -0.31),
                    p(c, 3.22, -0.31),
                    p(c, 3.52, -0.31),
                    p(a, 3.52, -0.31),
                ],
                smoke,
            )
        # Two bottom-row outward-projecting awning vents on the secondary arch (DSC_4798-1).
        if a in (-24, -18) and min(u, v) > 1.35:
            vc = [
                p(a + 0.15, 0.35, -0.05),
                p(c - 0.15, 0.35, -0.05),
                p(c - 0.15, 1.25, -0.24),
                p(a + 0.15, 1.25, -0.24),
            ]
            m.face(vc, vent)
            for r0, r1 in zip(vc, vc[1:] + vc[:1]):
                m.beam(r0, r1, 0.042, alu, floor=0)
        if (a + 88) % 6 == 0 and u > base:
            m.beam(p(a, base, -0.23), p(a, u, -0.23), 0.075, alu, floor=base)
        for z in (0.98, head, 3.52, 4.91, 6.1):
            if z >= base:
                cross(a, z, -0.22, 0.078, alu, False)

    for axis, _, _, door, cover in bays:
        # Vertical recessed doors meet the inclined glass through side returns.
        x = r - taper * head / h - 0.26
        half = x * sin(radians(door))
        depth = x * cos(radians(door)) - 0.24
        for sign in (-1, 1):
            a = axis + sign * door
            y = sign * half
            bottom = local(axis, depth, y, 0)
            top = local(axis, depth, y, head)
            m.face([bottom, p(a, 0, -0.26), p(a, head, -0.26), top][::sign], smoke)
            m.beam(p(a, 0, -0.22), p(a, rise(a), -0.22), 0.09, alu, floor=0)
        for z, height, mat in [(0, 0.065, steel), (head, 0.12, dark)]:
            m.box(*local(axis, depth + 0.49, 0, z), 1.08, 2 * half, height, mat, axis)
        m.box(*local(axis, depth, 0, 0.06), 0.055, 2 * half, head - 0.06, smoke, axis)
        leaves = 4 if door == 10 else 2
        for i in range(leaves + 1):
            y = half * (2 * i / leaves - 1)
            m.box(*local(axis, depth + 0.04, y, 0), 0.12, 0.08, head, steel, axis)
        for s in (-1, 1):
            y = s * 0.095
            m.box(*local(axis, depth + 0.12, y, 0.88), 0.044, 0.04, 0.98, steel, axis)
            for z in (0.94, 1.8):
                m.box(
                    *local(axis, depth + 0.069, y, z), 0.122, 0.04, 0.041, steel, axis
                )
        # Sleek silver-framed glazed canopy with diagonal stainless tension tie-rods.
        start_a = max(-104, axis - cover)
        for a in range(start_a, axis + cover, 2):
            rim = [
                p(t, head, d)[:2]
                for t, d in ((a, -0.65), (a, 1.24), (a + 2, 1.24), (a + 2, -0.65))
            ]
            m.prism(rim, head + 0.12, 0.06, glass)
            m.beam(p(a, head + 0.15, 1.25), p(a + 2, head + 0.15, 1.25), 0.082, steel)
            if (a - start_a) % 10 == 4:
                m.beam(
                    p(a, head + 0.17, 1.15),
                    p(a, head + 1.38, 0.01),
                    0.028,
                    steel,
                )

    # Projecting tapered scupper/louver hoods visible above the two arches.
    for a in range(-126, 43, 12):

        def corners(z, reach, a=a):
            x = r - taper * z / h
            return [
                local(a, x + d, y, z)
                for d, y in (
                    (-0.05, -0.14),
                    (reach, -0.14),
                    (reach, 0.14),
                    (-0.05, 0.14),
                )
            ]

        m.loft(corners(h * 0.78, 0.14), corners(h * 0.87, 0.52), dark)
        m.loft(corners(h * 0.87, 0.52), corners(h * 0.882, 0.55), alu)
    # Recessed flat roof inside a true hollow parapet wall (strictly <= h so
    # annex_ymin changes by 0 px while revealing real roof depth from above).
    roof = material("Annex_Roof", "aa9e8d", 0.71)
    m.cylinder(0, 0, h - 0.28, r - taper + 0.06, 0.10, shade, 180)
    m.cylinder(0, 0, h - 0.22, r - taper - 0.24, 0.05, roof, 144)
    # Low rooftop mechanical housings tucked flush inside the recessed parapet bowl.
    for u, v, w_box, d_box in (
        (-2.4, 3.2, 2.2, 1.3),
        (0.8, 3.6, 2.6, 1.4),
        (3.4, 1.8, 1.8, 1.2),
    ):
        m.box(u, v, h - 0.175, w_box, d_box, 0.16, roof)
        m.box(u, v, h - 0.015, w_box + 0.04, d_box + 0.04, 0.015, steel)
    # Hollow parapet inner return + warm sunlit perimeter coping & drip flashing.
    for j in range(120):
        a = 3 * j
        m.face(
            [
                p(a, h - 0.18, -0.25),
                p(a, h - 0.02, -0.25),
                p(a + 3, h - 0.02, -0.25),
                p(a + 3, h - 0.18, -0.25),
            ],
            shade,
        )
        m.beam(p(a, h - 0.02, -0.09), p(a + 3, h - 0.02, -0.09), 0.26, coping)
        m.beam(p(a, h - 0.02, -0.25), p(a + 3, h - 0.02, -0.25), 0.067, shade)
        m.beam(p(a, h - 0.01, 0.03), p(a + 3, h - 0.01, 0.03), 0.068, steel)
