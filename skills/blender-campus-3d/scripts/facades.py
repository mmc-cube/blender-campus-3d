"""Opt-in slab elevations. Dimensions and offsets are in the wing's local frame."""

# Bay pitch, opaque fraction of each storey, projection beyond the wall line (m).
PROFILES = {
    "residence": (3.45, 0.19, 0.16),
    "tower": (3.25, 0.15, 0.30),
    "commons": (4.80, 0.12, 0.43),
    "lakeside": (4.05, 0.28, 0.84),
    "gateway": (4.05, 0.24, 0.53),
    "research": (3.80, 0.17, 0.12),
    "colonnade": (4.20, 0.26, 0.72),
}


def floor_bands(mesh, kind, x, y, w, d, floors, step, trim, metal):
    # One slab wraps all four corners, not four overlapping strips per floor.
    _, fraction, over = PROFILES[kind]
    for level in range(1, floors + 1):
        h = fraction * step
        z = level * step - h
        mesh.box(x, y, z, w + 2 * over, d + 2 * over, h, trim)
        if kind in ("lakeside", "gateway", "commons"):
            mesh.box(x, y, z - 0.055, w + over, d + over, 0.055, metal)
        elif level == floors:
            # Crisp drip edge on top slab fascia of residence/colonnade/tower wings.
            mesh.box(x, y, z - 0.045, w + over, d + over, 0.045, metal)


def elevation(part, kind, length, depth, floors, step, recess, palette):
    """part(u, z, width, height, thickness, outward_offset, material) draws one box."""
    from geometry import material

    wall, trim, copper, metal, panes = palette
    plinth = material("Entry_Stone", "99958e", 0.64)
    step_stone = material("Entry_Steps", "bbb9b1", 0.76)
    balcony_glass = material("Balcony_Glass", "36505e", 0.07, 0.18)
    stainless = material("Stainless", "aaafb0", 0.26, 0.78)
    spacing, _, over = PROFILES[kind]
    bays = max(1, round(length / spacing))
    pitch = length / bays
    top = floors * step
    end = length < depth
    entrance = bays // 2 if not end and length > 8 else None
    glass = -recess + 0.08

    # Continuous glazing behind the floor bands; mullions also span the full stack.
    for i in range(bays):
        u = (i + 0.5) * pitch - length / 2
        pane = panes[1] if kind == "commons" else panes[(i // 2) % 2]
        part(u, 0, pitch, top, 0.12, glass, pane)
        part(u, 0, 0.075, top, 0.10, glass + 0.09, metal)
        if i == entrance:
            for sign in (-1, 1):
                part(
                    u + sign * pitch * 0.27,
                    0,
                    0.11,
                    step * 0.8,
                    0.14,
                    glass + 0.1,
                    metal,
                )
            # Low granite entry threshold seated firmly at z = 0.
            part(u, 0, pitch * 1.12, 0.14, 1.35, 0.42, step_stone)
            if kind == "commons":
                span = min(length, pitch * 2.4)
                part(u, step * 0.72, span, 0.24, 3.5, 1.25, copper)
                part(u, step * 0.72 + 0.24, span + 0.3, 0.10, 3.8, 1.25, trim)
                for sign in (-1, 1):
                    part(
                        u + sign * span * 0.42, 0, 0.21, step * 0.72, 0.21, 2.55, metal
                    )
            else:
                canopy_w = pitch * 1.2
                part(u, step * 0.71, canopy_w, 0.16, 2.3, 0.67, metal)
                # Slim vertical canopy support columns seated at z = 0 (no floating slab).
                for sign in (-1, 1):
                    part(
                        u + sign * (canopy_w * 0.44),
                        0,
                        0.13,
                        step * 0.71,
                        0.13,
                        1.58,
                        metal,
                    )
        elif kind != "commons":
            part(u, 0, pitch, step * 0.16, recess, -recess / 2, wall)
            # Ground-floor dark granite water-table plinth grounds every elevation.
            part(u, 0, pitch + 0.02, 0.36, recess + 0.08, 0.04 - recess / 2, plinth)

        if kind == "colonnade":
            # Deep gallery on the teaching wings, pierced fins on the end walls.
            if end and floors <= 2:
                for k in (-1, 0, 1):
                    part(
                        u + k * pitch * 0.32, 0.12, 0.23, top - 0.12, 0.84, 0.44, copper
                    )
            elif not end and i % 2 == 0:
                part(u - pitch * 0.5, 0, 0.53, step * min(2, floors), 0.58, 0.71, trim)
                part(u - pitch * 0.5, 0, 0.59, 0.36, 0.64, 0.71, plinth)
                part(
                    u - pitch * 0.5,
                    0.12,
                    0.34,
                    step * min(2, floors) - 0.32,
                    0.115,
                    1.018,
                    copper,
                )
        if kind == "residence" and not end and i % 3 == 1:
            # Paired balconies with reflective laminated balustrade glass, steel rail & door frame.
            span = pitch * min(2, bays - i)
            center = u + (span - pitch) / 2
            for level in range(1, floors):
                z = level * step
                part(center, z - 0.15, span, 0.15, 1.28, 0.48, trim)
                # Bottom curb channel + tinted balustrade glazing + sleek stainless top rail.
                part(center, z, span, 0.08, 0.12, 1.04, metal)
                part(center, z + 0.08, span, 0.84, 0.06, 1.04, balcony_glass)
                part(center, z + 0.92, span, 0.055, 0.09, 1.04, metal)
                for v in (-0.49, 0, 0.49):
                    part(center + v * span, z, 0.082, 1.04, 0.15, 1.075, trim)
                part(center, z + 1.04, span, 0.055, 0.075, 1.04, stainless)
        # Authentic campus AC / utility louver grilles tucked into residence end-wall recesses.
        if kind == "residence" and end and i == bays // 2:
            for level in range(1, floors):
                z = level * step
                for sl in range(4):
                    part(u, z + 0.24 + sl * 0.18, pitch * 0.52, 0.045, 0.16, -0.02, metal)

        # Gateway screens turn onto both narrow ends, even on short return wings.
        screened = kind == "lakeside" or (
            kind == "gateway" and (end or i in (0, bays - 1))
        )
        if screened and i != entrance:
            count = max(2, round(pitch / (0.45 if end else 0.62)))
            if kind == "gateway" and end:
                # Horizontal joints across the terracotta fins on the end elevations.
                for k in range(1, 4):
                    part(u, k * step / 2, pitch, 0.072, 0.11, over + 0.24, metal)
            for k in range(count):
                pos = u + pitch * ((k + 0.5) / count - 0.5)
                part(pos, 0, 0.16, min(2, floors) * step, 0.39, over + 0.09, copper)

    # Continuous horizontal window transoms + subtle sill flashing per storey.
    for index in range(floors):
        part(0, (index + 0.59) * step, length, 0.082, 0.127, glass + 0.098, metal)
        if kind in ("gateway", "colonnade", "research"):
            part(0, (index + 0.21) * step, length, 0.055, 0.15, glass + 0.105, metal)
        elif kind == "residence" and index > 0:
            part(0, (index + 0.18) * step, length, 0.05, 0.14, glass + 0.10, metal)
    if kind == "tower":
        for level in range(1, floors, 2):
            part(0, level * step + step * 0.69, length, 0.12, 1.05, 0.18, metal)

    for i in range(bays + 1):
        u = i * pitch - length / 2
        width, projection, finish = 0.43, 0.06, wall
        if i in (0, bays):
            width, finish = 0.52, trim
        elif kind == "residence":
            if end:
                width = pitch * 0.62
            elif i % 3:
                width, finish = 0.91, copper
        elif kind == "tower":
            width, projection = (0.78, 0.72) if i % 3 == 0 else (0.18, 0.49)
        elif kind == "commons":
            width, projection, finish = 0.12, -0.15 * recess, metal
        elif kind == "colonnade":
            width, projection, finish = (
                (0.82, 0.31, wall) if i % 2 == 0 else (0.16, 0.06, metal)
            )
        elif kind == "research":
            width, projection = (0.64, 0.86) if i % 2 == 0 else (0.22, 0.41)
            if i % 2 == 0:
                part(u, 0, 0.19, top, 0.16, projection, copper)
        part(u, 0, width, top, recess + projection, (projection - recess) / 2, finish)


def lakeside_wing(mesh, x, y, w, d, floors, step, palette, entry):
    """Lake elevations, including the cut-away southwest corner of Qinxue."""
    from geometry import material

    grey, trim, clay, metal, panes, joint = palette
    plinth = material("Entry_Stone", "99958e", 0.64)
    step_stone = material("Entry_Steps", "bbb9b1", 0.76)
    box = mesh.box
    low = floors == 2
    south = y - d / 2
    door = x + 0.15 * w
    # Pull back the actual lower envelope, not just the surface glazing.
    stacks = [(0, floors, x, y, w, d)]
    if entry:
        stacks = [(0, 2, x + 2.9, y + 1.2, w - 5.8, d - 2.4), (2, floors, x, y, w, d)]
    for first, last, cx, cy, width, depth in stacks:
        z, h = first * step, (last - first) * step
        box(cx, cy, z, width - 0.42, depth - 0.42, h, joint)
        for along, side in ((True, -1), (True, 1), (False, -1), (False, 1)):
            span, cross = (width, depth) if along else (depth, width)
            front = along and side < 0

            def panel(
                u,
                base,
                length,
                high,
                thick,
                offset,
                mat,
                *,
                side=side,
                cross=cross,
                along=along,
                cx=cx,
                cy=cy,
            ):
                v = side * (cross / 2 + offset)
                if along:
                    box(cx + u, cy + v, base, length, thick, high, mat)
                else:
                    box(cx + v, cy + u, base, thick, length, high, mat)

            if low:
                # The screen turns the courtyard corner; the outer return has tall punched lights.
                inner = -1 if x > 0 else 1
                if front or (not along and side == inner):
                    run = span * (0.68 if front else 0.94)
                    mid = inner * (span - run) / 2 if front else 0
                    panel(0, z, span, h, 0.14, -0.16, panes[2])
                    if front:
                        panel(-inner * run / 2, z, span - run, h, 0.28, -0.12, clay)
                        # Ground granite plinth & crisp architectural reveal joints on blank terracotta bay.
                        panel(-inner * run / 2, z, span - run, 0.38, 0.34, -0.10, plinth)
                        for rk in (0.33, 0.66):
                            panel(
                                -inner * run / 2,
                                z + rk * h,
                                span - run,
                                0.045,
                                0.31,
                                -0.11,
                                joint,
                            )
                    count = round(run / 0.86)
                    for i in range(count + 1):
                        panel(
                            mid + run * (i / count - 0.5), z, 0.18, h, 0.68, 0.23, clay
                        )
                    for level in (1, 2):
                        panel(mid, level * step - 0.63, run, 0.63, 0.4, 0.07, trim)
                    continue

            portal = entry and front and first == 0
            bays = round(span / (3.1 if low else 2.75))
            pitch = span / bays
            panel(0, z, span, h, 0.12, -0.17, panes[2 if portal else 0])
            for i in range(bays + 1):
                u = i * pitch - span / 2
                edge = i in (0, bays)
                pier = pitch * (0.55 if low or i % 3 == 1 else 0.34)
                if edge:
                    pier *= 0.5
                    u += (1 if i == 0 else -1) * pier / 2
                if portal and abs(cx + u - door) < 2.4:
                    continue
                panel(u, z, pier, h, 0.24, -0.08, clay if low else grey)
                if first == 0:
                    panel(u, 0, pier + 0.02, 0.38, 0.28, -0.07, plinth)
                if not edge and not low:
                    panel(u + pier / 2 + 0.46, z, 0.075, h, 0.12, -0.06, metal)
            for level in range(first, last):
                if not portal or level:
                    # Crisp sill flashing, lower transom & upper casement bar per storey.
                    panel(0, level * step + 0.05, span, 0.055, 0.15, -0.05, metal)
                    panel(0, level * step + 0.48, span, 0.07, 0.12, -0.055, metal)
                    panel(
                        0,
                        level * step + step * 0.62,
                        span,
                        0.062,
                        0.12,
                        -0.055,
                        metal,
                    )

    for level in range(1, floors + 1):
        inset = 5.8 if entry and level == 1 else 0
        band = step * (0.14 if low else 0.29)
        over = 0.08 if low else 0.65
        top = level * step
        box(
            x + inset / 2,
            y,
            top - band,
            w - inset + 2 * over,
            d + 2 * over,
            band,
            clay if low else trim,
        )
        if not low:
            box(
                x + inset / 2,
                y,
                top - band - 0.07,
                w - inset + over,
                d + over,
                0.07,
                metal,
            )
            if level == floors:
                # Subtle dark aluminum parapet coping cap on top fascia.
                box(
                    x + inset / 2,
                    y,
                    top,
                    w - inset + 2 * over - 0.06,
                    d + 2 * over - 0.06,
                    0.05,
                    metal,
                )
        elif level == floors:
            box(x, y, top, w + 2 * over + 0.04, d + 2 * over + 0.04, 0.065, metal)

    if not entry:
        return
    west = x - w / 2
    # Double-height corner and single-storey porch. Keep the central approach clear.
    for v in (south + 0.42, y, y + d / 2 - 0.42):
        box(west + 0.48, v, 0, 0.56, 0.56, 2 * step - 0.3, trim)
        box(west + 0.48, v, 0, 0.64, 0.64, 0.34, plinth)
    for u in (west + 6.12, door - 4.05, door + 4.05, x + w / 2 - 0.4):
        box(u, south + 0.42, 0, 0.48, 0.54, step - 0.25, trim)
        box(u, south + 0.42, 0, 0.56, 0.62, 0.34, plinth)
    # Recessed double doors, sidelights, threshold plinth and transom under projecting slab.
    face = south + 2.4
    box(door, face - 0.42, 0, 5.1, 0.96, 0.11, step_stone)
    box(door, face - 0.06, 0, 4.6, 0.16, 2.82, panes[2])
    for u in (-2.3, -1.25, 0, 1.25, 2.3):
        box(door + u, face - 0.18, 0, 0.09, 0.105, 2.83, metal)
    for u in (-0.15, 0.15):
        box(door + u, face - 0.265, 0.82, 0.04, 0.065, 0.76, trim)
    box(door, face - 0.18, 2.31, 4.68, 0.12, 0.1, metal)
    box(door, face - 0.43, 2.67, 5.2, 1.04, 0.13, metal)
    # Preserve exact QINXUE sign backing plaque coordinates for sign-attachment checks.
    box(door, south - 0.09, 2 * step + 0.13, 5.24, 0.14, 2.52, joint)

    # Stair rises north inside the open corner to a landing against the west wall.
    stair = west + 3.85
    start = south + 0.48
    run = 6.72
    for i in range(24):
        box(
            stair,
            start + (i + 0.5) * run / 24,
            max(0, i * step / 24 - 0.16),
            2.48,
            run / 24,
            step / 24 + (0.16 if i else 0),
            grey,
        )
    box(west + 4.24, start + run + 0.94, step - 0.3, 3.32, 1.88, 0.3, trim)
    box(stair, start + run + 1.57, 0, 0.36, 0.36, step - 0.3, grey)
    box(west + 5.68, start + run + 0.94, step, 0.14, 1.55, 2.45, panes[2])
    for u in (stair - 1.19, stair + 1.19):
        for i in range(0, 25, 4):
            box(u, start + i * run / 24, i * step / 24, 0.065, 0.065, 1.0, metal)
        mesh.beam((u, start, 1), (u, start + run, step + 1), 0.085, metal)


def solar_roof(mesh, x, y, w, d, height, trim):
    """Two banks of tilted collectors with sleek support rails; one quad per module."""
    from geometry import material

    pv = material("Photovoltaic", "415563", 0.26, 0.58)
    frame = material("Aluminium", "485663", 0.33, 0.58)
    length, depth = max(w, d), min(w, d)
    count = max(1, int((length - 2) / 2.2))
    pitch = (length - 2) / count
    for side in (-1, 1):
        v = side * depth * 0.24
        cx, cy = (x, y + v) if w >= d else (x - v, y)
        rw, rd = (length - 1.8, 1.7) if w >= d else (1.7, length - 1.8)
        mesh.box(cx, cy, height - 0.24, rw, rd, 0.27, trim)
        # Continuous slim collector frame rail along front/back edge.
        fw, fd = (length - 2.0, 0.07) if w >= d else (0.07, length - 2.0)
        for edge in (-0.79, 0.79):
            dx, dy = (0, edge) if w >= d else (-edge, 0)
            mesh.box(cx + dx, cy + dy, height + 0.18 + edge * 0.21, fw, fd, 0.06, frame)
        for i in range(count):
            u = (i + 0.5 - count / 2) * pitch
            points = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                du, dv = u + a * (pitch / 2 - 0.04), b * 0.79
                dx, dy = (du, dv) if w >= d else (-dv, du)
                points.append((cx + dx, cy + dy, height + 0.24 + b * 0.21))
            mesh.face(points, pv)
