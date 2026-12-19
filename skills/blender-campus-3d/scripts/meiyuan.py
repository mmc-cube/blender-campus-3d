"""Meiyuan, local metres. Report pp. 6–9; shared details from the locker view."""

from collections import defaultdict
from itertools import pairwise

from geometry import material
from layout import blocks


def _shell(m, wings, height, roof):
    # Union the equal-height rectangles on their own edge grid. Keep even the
    # narrow survey gaps, but don't fit windows or trim inside those joints.
    rects = [
        tuple(round(v, 5) for v in (x - w / 2, y - d / 2, x + w / 2, y + d / 2))
        for x, y, w, d, _, _ in wings
    ]
    xs = sorted({v for r in rects for v in r[::2]})
    ys = sorted({v for r in rects for v in r[1::2]})

    def inside(x, y):
        return any(a < x < c and b < y < d for a, b, c, d in rects)

    runs = defaultdict(list)
    for x, X in pairwise(xs):
        for y, Y in pairwise(ys):
            if not inside((x + X) / 2, (y + Y) / 2):
                continue
            corners = [(x, y), (X, y), (X, Y), (x, Y)]
            m.face([(a, b, height) for a, b in corners], roof)
            m.face([(a, b, 0) for a, b in reversed(corners)], roof)
            for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
                nx, ny = int(d > b) - int(d < b), int(a > c) - int(a < c)

                def occupied(dist, cx=(a + c) / 2, cy=(b + d) / 2, nx=nx, ny=ny):
                    return inside(cx + nx * dist, cy + ny * dist)

                if not occupied(0.001):
                    runs[nx, ny, nx * a + ny * b, occupied(0.5)].append(
                        (nx * b - ny * a, nx * d - ny * c)
                    )
    for key, spans in runs.items():
        merged = []
        for a, b in sorted(spans):
            if merged and merged[-1][1] == a:
                merged[-1][1] = b
            else:
                merged.append([a, b])
        for a, b in merged:
            nx, ny, dist, joint = key

            def corner(u, sign, nx=nx, ny=ny, dist=dist):
                t = u + sign * 0.001
                if inside(nx * (dist + 0.001) - ny * t, ny * (dist + 0.001) + nx * t):
                    return -sign
                if inside(nx * (dist - 0.001) - ny * t, ny * (dist - 0.001) + nx * t):
                    return 0
                return sign

            yield nx, ny, dist, joint, a, b, corner(a, -1), corner(b, 1)


def _portal(box, window):
    """Opening-day pose. A short warm reveal, not a model of the dining room."""
    metal = material("Mei_Mullion", "465560", 0.32, 0.38)
    trim = material("Mei_Aluminium", "ced0cf", 0.28, 0.42)
    marker = material("Mei_Door_Band", "d75841")
    back = material("Mei_Vestibule", "917158", 0.39)
    wall = material("Mei_Reveal", "dabd98", 0.65)
    tile = material("Mei_Threshold", "c8b8a4", 0.20)
    glazing = material("Mei_Portal_Glass", "486478", 0.08, 0.14)
    # The lit recess gives the opening depth even when GLB glass is opaque.
    light = material("Mei_Soffit_Light", "ffdaa5")
    shader = next(n for n in light.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Emission Color"].default_value = light.diffuse_color
    shader.inputs["Emission Strength"].default_value = 4.8
    box(-0.85, 2.90, 1.88, 0.03, -2.35, -1.76, light)
    box(-0.85, 2.90, 1.25, 0.03, -1.05, -0.58, light)
    for u in (-1.96, -0.43, 1.1):
        box(u, 0.45, 0.045, 2.48, -3.30, -3.26, metal)
    box(0, 0.45, 4.36, 0.19, -3.30, -3.24, metal)
    box(0, 0, 4.44, 0.45, -3.3, 0.30, tile)
    box(0, 0.45, 4.44, 3.64, -3.36, -3.30, back)
    box(0, 2.93, 4.44, 0.08, -3.30, 0.36, wall)
    for s in (-1, 1):
        box(s * 2.19, 0.45, 0.10, 3.64, -3.3, 0.38, wall)
    # Four panes over the full width. Below, only the right pair is shut.
    box(0, 2.85, 4.36, 1.21, 0.36, 0.48, metal)
    window(0, 2.85, 4.36, 1.21, 4, 0.48)
    for u in (-2.14, 0, 1.07, 2.14):
        box(u, 0.45, 0.084, 2.44, 0.36, 0.56, metal)
    box(0, 2.80, 4.36, 0.09, 0.36, 0.57, metal)
    box(-1.07, 0.45, 2.07, 0.014, 0.32, 0.61, trim)
    for u in (0.535, 1.605):
        box(u, 0.45, 1.01, 0.28, 0.39, 0.56, metal)
        box(u, 0.73, 1.01, 2.07, 0.44, 0.50, glazing)
        box(u, 1.56, 0.99, 0.092, 0.50, 0.515, marker)
    for u in (0.955, 1.185):
        for z in (1.33, 1.97):
            box(u, z, 0.032, 0.032, 0.5, 0.64, trim)
        box(u, 1.24, 0.035, 0.85, 0.63, 0.67, trim)


def _rooms(width, ident, end_wall, framed):
    """Photo proportions, not a room schedule. Each light is (centre, width, panes)."""
    if framed:
        return [(0, 1.32, 2)]
    if end_wall:
        return [(0, min(0.98, width * 0.32), 1)]
    # 2#: solid shoulders with a slit beside the grouped central windows.
    shoulder = ident == "MEI_2" and width >= 17
    margin = min(4.2, width * 0.17) if shoulder else 0.52
    span = width - 2 * margin
    count = max(1, round(span / (3.32 if ident == "MEI_1" else 3.65)))
    pitch = span / count
    ratio = {"MEI_1": 0.79, "MEI_2": 0.74, "MEI_3": 0.68}[ident]
    lights = [((i - (count - 1) / 2) * pitch, pitch * ratio, 3) for i in range(count)]
    if shoulder:
        x = span / 2 + margin * 0.32
        lights = [(-x, 0.76, 1), *lights, (x, 0.76, 1)]
    return lights


def _dining(width, level, entry, side):
    # c2008_8: high ground-floor lights, blank middle bay, longer top groups.
    # Fractions follow the visible return from its outer end to the entrance.
    if side and width >= 18:
        groups = (
            ((0.18, 0.10), (0.32, 0.12), (0.68, 0.10), (0.77, 0.04)),
            ((0.18, 0.10), (0.32, 0.12), (0.70, 0.14), (0.83, 0.04), (0.89, 0.04)),
            (
                (0.18, 0.10),
                (0.32, 0.12),
                (0.48, 0.04),
                (0.57, 0.10),
                (0.70, 0.11),
                (0.81, 0.055),
                (0.88, 0.055),
            ),
        )[min(level, 2)]
        return [
            ((x - 0.5) * width, w * width, max(1, round(w * width / 0.82)))
            for x, w in groups
        ]
    if entry:
        # Reserve the surround instead of burying another window grid behind it.
        edge = 7.1 if level else 6.7
        span = width / 2 - edge
        # p9: only the photographed end. Keep the first three openings
        # aligned through all storeys; -1 denotes a recessed louvre.
        wing = width / 2 - 7.1
        detailed = wing >= 7.0
        lights = []
        if detailed:
            bays = [(0.14, 0.23, 2), (0.26, 0.41, 3), (0.47, 0.55, -1)]
            bays += [(0.65, 0.71, 1), (0.74, 0.93, 6 if level else 4)]
            if level:
                bays.append((0.95, 0.99, 1))
            for a, b, panes in bays:
                lights.append(((a + b) * wing / 2 - width / 2, (b - a) * wing, panes))
        if span > 1.6:
            count = max(1, round(span / 5.2))
            pitch = span / count
            for i in range(count):
                x = edge + (i + 0.5) * pitch
                w = pitch * (0.68 if level else 0.48)
                for s in (1,) if detailed else (-1, 1):
                    lights.append((s * x, w, max(1, round(w / 0.84))))
        return sorted(lights)
    count = max(1, round(width / 6.1))
    pitch = width / count
    w = pitch * (0.58 if level else 0.42)
    return [((i - (count - 1) / 2) * pitch, w, 4 if level else 3) for i in range(count)]


def model(m, b):
    """Keep the supplied massing; facade proportions are photographic estimates."""
    ident = b["id"]
    if ident not in ("MEI_1", "MEI_2", "MEI_3", "MEI_FOOD"):
        raise ValueError(ident)
    hall = ident == "MEI_FOOD"
    wings = list(blocks(b))
    floors, height = wings[0][4:]
    step = (height - 0.36) / floors
    white = material("Mei_Ivory", "f2ede2")
    grey = material("Mei_Pier", "969599")
    rim = material("Mei_Frame", "c4c5ca")
    canopy = material("Mei_Canopy", "c8cbcf", 0.36, 0.26)
    roof = material("Mei_Roof", "989a9b")
    clay = material("Mei_Clay", "bf7056")
    clay_rib = material("Mei_Clay_Rib", "9d563f", 0.56, 0.08)
    dark = material("Mei_Recess", "28303a")
    glass = material("Mei_Glass", "4f6b80", 0.08, 0.14)
    shade = material("Mei_Shade", "384f63", 0.10, 0.14)
    rail_metal = material("Mei_Aluminium", "ced0cf", 0.28, 0.42)
    runs = list(_shell(m, wings, height, roof))
    longest = max(end - start for _, _, _, _, start, end, _, _ in runs)
    for nx, ny, dist, joint, start, end, lc, rc in runs:
        width = end - start
        mid = (start + end) / 2

        # u reads left-to-right from outside, v points out. The dark backing
        # is at v=0; glazing, jambs and bands sit at successively greater depths.
        def p(u, v, z, nx=nx, ny=ny, dist=dist, mid=mid):
            return (
                nx * (dist + v) - ny * (mid + u),
                ny * (dist + v) + nx * (mid + u),
                z,
            )

        def face(u, z, w, h, v, mat):
            l, r = u - w / 2, u + w / 2
            m.face([p(l, v, z), p(r, v, z), p(r, v, z + h), p(l, v, z + h)], mat)

        def box(u, z, w, h, back, front, mat, nx=nx):
            x, y, _ = p(u, (back + front) / 2, z)
            dims = (front - back, w) if nx else (w, front - back)
            m.box(x, y, z, *dims, h, mat)

        entry = hall and nx == -1

        def strip(z, h, v, mat, *, drop=0, width=width, lc=lc, rc=rc, entry=entry):
            # Mitre at both convex and courtyard corners without box end caps.
            l, r = -width / 2, width / 2
            L, R = l + lc * v, r + rc * v
            # The upper bands have a shallower apron around the shared
            # corner. Keep the far mitres full height and close the riser.
            if drop:
                cut = l + 0.57 * (width / 2 - 7.1) if entry else r - 0.20 * width
                low, high = z, z + drop
                a, b = (high, low) if entry else (low, high)
                for x, X, y, Y, bottom in ((l, L, cut, cut, a), (cut, cut, r, R, b)):
                    face((X + Y) / 2, bottom, Y - X, z + h - bottom, v, mat)
                    m.face(
                        [
                            p(x, 0, bottom),
                            p(y, 0, bottom),
                            p(Y, v, bottom),
                            p(X, v, bottom),
                        ],
                        mat,
                    )
                m.face([p(cut, 0, a), p(cut, 0, b), p(cut, v, b), p(cut, v, a)], mat)
            else:
                face((L + R) / 2, z, R - L, h, v, mat)
                m.face([p(l, 0, z), p(r, 0, z), p(R, v, z), p(L, v, z)], mat)
            m.face(
                [p(L, v, z + h), p(R, v, z + h), p(r, 0, z + h), p(l, 0, z + h)], mat
            )

        def window(u, z, w, h, count, offset=0):
            pitch = (w - 0.12) / count
            for j in range(count):
                c = u + (j - (count - 1) / 2) * pitch
                outer = count == 1 or (count > 2 and j in (0, count - 1))
                face(
                    c,
                    z + 0.06,
                    pitch - 0.06,
                    h - 0.12,
                    offset + 0.035,
                    shade if outer else glass,
                )
                if j:
                    # Crisp vertical aluminium mullion between panes (c2008_5..8).
                    face(
                        u + (j - count / 2) * pitch,
                        z + 0.04,
                        0.052,
                        h - 0.08,
                        offset + 0.047,
                        dark,
                    )
            # Crisp dark perimeter sash frame + horizontal transom bar.
            face(u, z, w, 0.058, offset + 0.048, dark)
            face(u, z + h - 0.058, w, 0.058, offset + 0.048, dark)
            for side in (-1, 1):
                face(
                    u + side * (w / 2 - 0.028),
                    z,
                    0.056,
                    h,
                    offset + 0.048,
                    dark,
                )
            face(u, z + h * 0.68, w, 0.064, offset + 0.049, dark)

        def frame(u, z, w, h):
            # Two-storey projecting surround with articulated terracotta fins.
            box(u, z, w, h, 0.11, 0.43, dark)
            for row in range(2):
                window(
                    u,
                    z + 0.38 + row * (h - 0.76) / 2,
                    w - 0.80,
                    (h - 0.76) / 2,
                    8,
                    0.43,
                )
            for s in (-1, 1):
                box(
                    u + s * (w - 0.40) / 2, z + 0.38, 0.40, h - 0.76, 0.27, 1.12, canopy
                )
            for base in (z, z + h - 0.38):
                box(u, base, w, 0.38, 0.27, 1.12, canopy)
            # Approximate visible panel edges from the doorway close-up (mei.png).
            panels = (
                ((0.10, 0.14), (0.36, 0.08), (0.63, 0.17), (0.87, 0.19))
                if hall
                else ((0.125, 0.14), (0.375, 0.14), (0.625, 0.14), (0.875, 0.14))
            )
            for centre, fraction in panels:
                pw = (w - 0.88) * fraction
                pu = u + (centre - 0.5) * (w - 0.88)
                box(pu, z + 0.38, pw, h - 0.76, 0.26, 0.84, clay)
                ribs = max(2, round(pw / 0.38))
                for k in range(1, ribs):
                    ru = pu + (k / ribs - 0.5) * pw
                    box(ru, z + 0.38, 0.022, h - 0.76, 0.835, 0.855, clay_rib)

        if joint or width < 1.0:
            face(0, 0, width, height, 0, grey)
            continue
        corner_entry = entry and width / 2 - 7.1 >= 7.0
        stepped = corner_entry or (hall and ny == 1 and width >= 18)
        if entry:
            # Leave the ground-floor opening clear through *all* facade layers.
            face(0, 4.10, width, height - 4.10, 0, dark)
        else:
            face(0, 0, width, height, 0, dark)
        framed = ident == "MEI_1" and nx and 13 < width < 20 and dist > 25
        end_wall = (
            width < 11
            or (ident == "MEI_1" and nx and width < 20)
            or (ident == "MEI_2" and width < longest * 0.68)
        )
        depth = {"MEI_1": 0.25, "MEI_2": 0.31, "MEI_3": 0.22, "MEI_FOOD": 0.28}[ident]
        band = {"MEI_1": 0.39, "MEI_2": 0.29, "MEI_3": 0.32, "MEI_FOOD": 0.34}[ident]
        if not hall:
            rooms = _rooms(width, ident, end_wall, framed)
        for level in range(floors):
            base = step * level
            sill = base + step * (0.58 if hall and not level else 0.24)
            left_sill = step * 0.21 if corner_entry and not level else sill
            top = base + step * 0.87
            lights = _dining(width, level, entry, ny == 1) if hall else rooms
            if framed and level in (3, 4):
                lights = []
            if level == 0 and entry:
                # Cut the backing AND returns, including below sill height.
                top = min(top, 4.04)
                for s, corner in ((-1, lc), (1, rc)):
                    span = width / 2 - 2.18
                    face(s * (2.18 + span / 2), 0, span, 4.10, 0, dark)
                    span += s * corner * depth
                    x = s * (2.18 + span / 2)
                    wing_sill = left_sill if s < 0 else sill
                    face(x, 0, span, wing_sill, depth, grey)
                    face(x, top, span, 4.10 - top, depth, grey)
                    for z, direction in ((wing_sill, 1), (top, -1)):
                        l, r = x - direction * span / 2, x + direction * span / 2
                        m.face(
                            [p(l, 0, z), p(r, 0, z), p(r, depth, z), p(l, depth, z)],
                            grey,
                        )
                strip(4.10, step - 4.10, depth, grey)
                lights = sorted([*lights, (0, 4.36, 0)])
            else:
                strip(base, sill - base, depth, grey)
                strip(top, base + step - top, depth, grey)
            if level:
                thickness = step * band
                if hall or ident == "MEI_3":
                    if hall and level == 2:
                        thickness *= 0.78
                    strip(
                        base - thickness * 0.36,
                        thickness,
                        depth + 0.12,
                        white,
                        drop=thickness * 0.44 if stepped and level == 2 else 0,
                    )
                else:
                    # Continuous thin return; terminate the deeper fascia at the pier.
                    strip(base - step * 0.04, step * 0.10, depth + 0.08, white)
                    if not end_wall:
                        low = base - thickness * 0.36
                        pieces = [(-width / 2, width / 2, 0)]
                        # In the 1# report, the lower edge steps up over
                        # about 28% of a long elevation. Assign it to the
                        # corresponding 43 m wing only (orientation inferred).
                        if (
                            ident == "MEI_1"
                            and ny == 1
                            and dist > 15
                            and 41 < width < 45
                            and 2 <= level <= 5
                        ):
                            center = (0.47, 0.33, 0.48, 0.63)[level - 2]
                            left, right = (
                                width * (center + j - 0.5) for j in (-0.14, 0.14)
                            )
                            pieces = [
                                (-width / 2, left, 0),
                                (left, right, step * 0.17),
                                (right, width / 2, 0),
                            ]
                        for l, r, offset in pieces:
                            box(
                                (l + r) / 2,
                                low + offset,
                                r - l,
                                thickness - offset,
                                depth - 0.01,
                                depth + 0.12,
                                white,
                            )
            cursor = -width / 2 + lc * depth
            right_sill = sill
            for u, w, panes in lights:
                left, right = u - w / 2, u + w / 2
                sill = left_sill if left < 0 else right_sill
                face((cursor + left) / 2, sill, left - cursor, top - sill, depth, grey)
                # Inward-facing jambs; the dark backing forms the glazing rebate.
                for x, v, V in ((left, 0, depth), (right, depth, 0)):
                    foot = left_sill if x < 0 else right_sill
                    m.face(
                        [p(x, v, foot), p(x, V, foot), p(x, V, top), p(x, v, top)], grey
                    )
                if panes == -1:
                    for j in range(1, 25):
                        face(u, sill + j * (top - sill) / 25, w, 0.034, 0.065, shade)
                elif panes:
                    window(u, sill, w, top - sill, panes)
                cursor = right
            right = width / 2 + rc * depth
            face(
                (cursor + right) / 2,
                right_sill,
                right - cursor,
                top - right_sill,
                depth,
                grey,
            )
        strip(
            floors * step - 0.39, 0.63, depth + 0.12, white, drop=0.23 if stepped else 0
        )
        strip(height - 0.12, 0.12, depth + 0.14, roof)
        # Low parapet, coping and inner return around both courtyard and street.
        # Tapered mitres keep the diagonal rainwater shadow line continuous.
        if width > 0.85:
            box(0, height, width, 0.24, -0.23, 0.07, rim)
            box(0, height + 0.24, width, 0.055, -0.26, 0.11, white)
        if framed:
            frame(0, 3 * step - 0.28, 9.4, 2 * step + 0.68)
        if entry:
            # Door and fascia proportions use the opening-day photograph.
            # The bearing is indicative. campus.build supplies the lettering.
            frame(0, step + 1.74, 14.2, height - step - 2.10)
            _portal(box, window)
            # mei.png: two sidelights on the left, one before the right pier.
            for left, right in (
                (-6.70, -5.25),
                (-4.15, -3.67),
                (-2.57, -2.18),
                (2.18, 2.57),
                (3.67, 6.70),
            ):
                box((left + right) / 2, 0, right - left, 4.10, depth, 0.55, grey)
            for u in (-4.70, -3.12, 3.12):
                box(u, 0, 1.10, 0.45, depth, 0.55, grey)
                box(u, 0.45, 1.10, 3.65, depth, 0.34, dark)
                window(u, 0.45, 1.10, 3.65, 2, 0.34)
            # mei.png: 2x2 upper transom sash on the right sidelight (without
            # splitting the Mei_Glass face count) + far-left dark louver grille.
            for z_bar in (2.86, 3.48):
                face(3.12, z_bar, 1.08, 0.068, 0.395, dark)
            face(3.12, 2.86, 0.064, 1.24, 0.395, dark)
            box(-5.98, 2.22, 0.92, 1.32, 0.54, 0.57, dark)
            for k in range(1, 11):
                face(-5.98, 2.22 + k * 1.32 / 11, 0.86, 0.04, 0.578, shade)
            # Smooth aluminium composite canopy with crisp fascia seams & soffit downlights.
            box(0, 4.10, 15.8, 0.29, 0.08, 2.72, canopy)
            box(0, 4.39, 15.8, 0.29, 0.08, 2.72, canopy)
            box(0, 4.38, 15.82, 0.02, 2.71, 2.735, dark)
            soffit_light = material("Mei_Soffit_Light", "ffdaa5")
            for u in (-5.2, -2.6, 0, 2.6, 5.2):
                box(u, 4.085, 0.22, 0.02, 1.35, 1.57, soffit_light)
            box(
                0,
                4.68,
                9.8,
                1.53,
                0.26,
                0.53,
                material("Mei_Entry", "43627a", 0.08, 0.14),
            )
            for u in (-3.16, -1.58, 0, 1.58, 3.16):
                box(u, 4.68, 0.064, 1.53, 0.52, 0.61, dark)
            for z_bar in (5.20, 5.76):
                box(0, z_bar, 9.8, 0.055, 0.52, 0.60, dark)
            # Horizontal brushed-steel sign mounting bars behind "梅园餐厅" (mei.png).
            for z_bar in (5.14, 5.82):
                box(0, z_bar, 7.2, 0.042, 0.54, 0.66, rail_metal)
            for u in (-2.56, 0, 2.56):
                box(u, 4.68, 0.074, 0.77, 0.50, 1.58, dark)
            for u in (-7.85, -5.25, -2.64, 0, 2.64, 5.25, 7.85):
                box(u, 4.11, 0.026, 0.56, 2.72, 2.738, dark)
            # mei.png: four granite steps & tubular stainless handrails with returns.
            for j in (-1, 1):
                for v in (1.34, 3.04):
                    a = 0.45 - 0.15 * (v - 1.34)
                    px, py, _ = p(j * 6.49, v, a)
                    m.cylinder(px, py, a, 0.026, 0.98, rail_metal, 10)
                for z in (0.42, 0.70, 0.96):
                    m.beam(
                        p(j * 6.49, 1.32, z + 0.45),
                        p(j * 6.49, 3.06, z + 0.19),
                        0.038,
                        rail_metal,
                    )
                m.beam(
                    p(j * 6.49, 3.04, 1.15),
                    p(j * 6.49, 3.24, 1.15),
                    0.038,
                    rail_metal,
                )
            for i in range(4):
                step_h = 0.1125
                step_front = 3.16 - 0.36 * i
                box(0, step_h * i, 13.6, step_h, 0.30, step_front, rim)
                box(
                    0,
                    step_h * (i + 1) - 0.015,
                    13.6,
                    0.015,
                    step_front - 0.01,
                    step_front + 0.008,
                    grey,
                )
