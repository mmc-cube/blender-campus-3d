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


def elevation(part, kind, length, depth, floors, step, recess, palette):
    """part(u, z, width, height, thickness, outward_offset, material) draws one box."""
    wall, trim, copper, metal, panes = palette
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
                    0.12,
                    step * 0.8,
                    0.14,
                    glass + 0.1,
                    metal,
                )
            if kind == "commons":
                span = min(length, pitch * 2.4)
                part(u, step * 0.72, span, 0.24, 3.5, 1.25, copper)
                part(u, step * 0.72 + 0.24, span + 0.3, 0.10, 3.8, 1.25, trim)
                for sign in (-1, 1):
                    part(
                        u + sign * span * 0.42, 0, 0.21, step * 0.72, 0.21, 2.55, metal
                    )
            else:
                part(u, step * 0.71, pitch * 1.2, 0.16, 2.3, 0.67, metal)
        elif kind != "commons":
            part(u, 0, pitch, step * 0.16, recess, -recess / 2, wall)

        if kind == "colonnade":
            # Deep gallery on the teaching wings, pierced fins on the end walls.
            if end and floors <= 2:
                for k in (-1, 0, 1):
                    part(
                        u + k * pitch * 0.32, 0.12, 0.23, top - 0.12, 0.84, 0.44, copper
                    )
            elif not end and i % 2 == 0:
                part(u - pitch * 0.5, 0, 0.53, step * min(2, floors), 0.58, 0.71, trim)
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
            # Paired balconies, with a glazed parapet and a contrasting handrail.
            span = pitch * min(2, bays - i)
            center = u + (span - pitch) / 2
            for level in range(1, floors):
                z = level * step
                part(center, z - 0.15, span, 0.15, 1.28, 0.48, trim)
                part(center, z, span, 0.91, 0.07, 1.04, panes[2])
                part(center, z + 0.91, span, 0.07, 0.10, 1.04, metal)
                # Vertical supports keep the paired balconies readable from street level.
                for v in (-0.49, 0, 0.49):
                    part(center + v * span, z, 0.082, 1.02, 0.15, 1.075, trim)
                part(center, z + 1.06, span, 0.052, 0.075, 1.04, metal)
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

    for index in range(floors):
        part(0, (index + 0.59) * step, length, 0.082, 0.127, glass + 0.098, metal)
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


def solar_roof(mesh, x, y, w, d, height, trim):
    """Two banks of tilted collectors; one upward-facing quad per module."""
    from geometry import material

    pv = material("Photovoltaic", "415563", 0.26, 0.58)
    length, depth = max(w, d), min(w, d)
    count = max(1, int((length - 2) / 2.2))
    pitch = (length - 2) / count
    for side in (-1, 1):
        v = side * depth * 0.24
        cx, cy = (x, y + v) if w >= d else (x - v, y)
        rw, rd = (length - 1.8, 1.7) if w >= d else (1.7, length - 1.8)
        mesh.box(cx, cy, height - 0.24, rw, rd, 0.27, trim)
        for i in range(count):
            u = (i + 0.5 - count / 2) * pitch
            points = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                du, dv = u + a * (pitch / 2 - 0.04), b * 0.79
                dx, dy = (du, dv) if w >= d else (-dv, du)
                points.append((cx + dx, cy + dy, height + 0.24 + b * 0.21))
            mesh.face(points, pv)
