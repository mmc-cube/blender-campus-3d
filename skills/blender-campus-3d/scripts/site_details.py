"""Wuxi-specific volumes. Do not manufacture window layouts from roof images."""

from itertools import pairwise

from geometry import material, offset_path
from layout import GALLERY_DECK, blocks, footprint


def roof_bands(m, b):
    """Only map dark roof strips visible from above. No inferred equipment."""
    frame = material("Roof_Band_Frame", "c8c8c2", 0.52, 0.18)
    strip = material("Roof_Band", "566371", 0.35, 0.21)
    joint = material("Roof_Joint", "909697", 0.38, 0.36)
    for x, y, w, d, floors in b["roof_bands"]:
        z = b["height"] * floors / b["floors"]
        m.box(x, y, z, w, d, 0.12, frame)
        m.box(x, y, z + 0.12, w - 0.18, d - 0.18, 0.045, strip)
        # Indicate the direction of repetition without claiming module counts.
        along = w > d
        length = w if along else d
        n = max(2, round(length / 1.85))
        for i in range(1, n):
            u = length * (i / n - 0.5)
            if along:
                m.box(x + u, y, z + 0.165, 0.04, d - 0.18, 0.02, joint)
            else:
                m.box(x, y + u, z + 0.165, w - 0.18, 0.04, 0.02, joint)
        if along:
            m.box(x, y, z + 0.165, w - 0.18, 0.06, 0.02, joint)
        else:
            m.box(x, y, z + 0.165, 0.06, d - 0.18, 0.02, joint)


def survey(m, b):
    """Diagrammatic floor plates for roofs without verified elevations.

    The pale edges indicate scale, not glazing or a measured facade. In particular
    do not copy the old dormitory balconies, entrance or towers to the east site.
    """
    if b["height"] < 1:
        m.box(
            0,
            0,
            0,
            *b["size_wh"],
            b["height"],
            material("Court_Unclassified", "99594b"),
        )
        return
    stone = material("Survey_Stone", "d8d4c9")
    section = material("Survey_Section", "9b9d99")
    plate = material("Survey_Edge", "f3f0e7")
    roof = material(
        "Survey_Roof_" + b.get("roof_rgb", "b4b5b2"), b.get("roof_rgb", "b4b5b2")
    )
    for ring, (_, _, w, d, floors, height) in zip(footprint(b), blocks(b), strict=True):
        step = height / floors
        inside = offset_path(ring, min(0.15, w / 12, d / 12), True)
        if step < 0.4:
            m.prism(ring, 0, height, stone)
            continue
        m.prism(inside, 0, height - 0.12, section)
        face = offset_path(ring, 0.025, True)
        for level in range(floors):
            m.prism(face, level * step, step - 0.34, stone)
            m.prism(ring, (level + 1) * step - 0.15, 0.15, plate)
        m.prism(inside, height, 0.05, roof)
        # Thin survey rim and a shadow joint along the visible roof perimeter.
        m.line(inside, 0.15, height + 0.065, section, True)
        m.line(offset_path(ring, 0.25, True), 0.095, height + 0.074, plate, True)


def gallery(m, b, *, stand=None):
    """Low horizontal links, not entire classroom buildings suspended over a road."""
    fascia = material("Gallery_Fascia", "e5e4df")
    reveals = material("Gallery_Shade", "414950")
    h = b["height"]
    for x, y, w, d, _, _ in blocks(b):
        if stand and "landing" in stand:
            # Only the 5 m tongue enters the blind recess. The roof, posts
            # and wider side strips stop at the outside of the west wall.
            mid, lap, floor = stand["landing"]
            wall = stand["xy"][0] - stand["size_wh"][0] / 2
            if (
                abs(b["xy"][0] + x + w / 2 - lap - wall) > 1e-4
                or abs(b["xy"][1] + y - stand["xy"][1] - mid) > 1e-4
                or abs(b["ground_z"] + GALLERY_DECK - floor) > 1e-4
                or w - lap <= d
                or d < 5
            ):
                raise ValueError("Gallery does not seat in the stand recess")
            m.box(x + (w - lap) / 2, y, 0, lap, 5, GALLERY_DECK, fascia)
            x -= lap / 2
            w -= lap
        m.box(x, y, 0, w, d, GALLERY_DECK, fascia)
        m.box(x, y, h - 0.42, w, d, 0.42, fascia)
        m.box(x, y, h - 0.45, w - 0.12, d - 0.12, 0.03, reveals)
        m.box(x, y, h - 0.06, w - 0.27, d - 0.27, 0.085, reveals)
        along = w > d
        length, width = (w, d) if along else (d, w)
        count = max(1, round(length / 5))
        cap_rail = material("Stainless", "aaafb0", 0.26, 0.78)
        for side in (-1, 1):
            offset = side * (width / 2 - 0.2)
            for k in range(count + 1):
                u = (length - 0.5) * (k / count - 0.5)
                dx, dy = (u, offset) if along else (offset, u)
                m.box(
                    x + dx,
                    y + dy,
                    GALLERY_DECK,
                    0.23,
                    0.23,
                    h - GALLERY_DECK - 0.42,
                    fascia,
                )
            rail = (length, 0.1) if along else (0.1, length)
            dx, dy = (0, offset) if along else (offset, 0)
            m.box(x + dx, y + dy, GALLERY_DECK, *rail, 0.9, fascia)
            m.box(x + dx, y + dy, GALLERY_DECK + 0.9, *rail, 0.065, reveals)
            cap = (length, 0.055) if along else (0.055, length)
            m.box(x + dx, y + dy, GALLERY_DECK + 0.965, *cap, 0.035, cap_rail)


def arena(m, b, massing=False, *, bridge=None):
    """Library-side view: lower north hall, recessed opening and taller south hall.

    See the west elevation (zs.cwxu.edu.cn/images/4.png) and the SW oblique
    (_DSC0369.JPG). Only the south roof has a rectangular solar array.
    """
    ivory = material("Arena_Fascia", "e5e2da", 0.59)
    fin = material("Arena_Blade", "f4f0e6")
    upper_band = material("Arena_Upper_Band", "b9bcbf", 0.52, 0.08)
    clay = material("Arena_Louver", "bf8062", 0.5, 0.08)
    shade = material("Arena_Reveal", "41383b")
    glass = material("Glass_Arena", "365063", 0.08, 0.15)
    aluminum = material("Arena_Frame", "63696c", 0.34, 0.43)
    roof = material("Arena_Roof", "b1b3ad")
    panels = material("Arena_Array", "495966", 0.37, 0.2)
    north, south = b["parts"]
    base = 4.3
    height = b["height"]

    def north_box(cx, cy, z, width, depth, high, mat, *, outline=None):
        # gym.jpg: the north silhouette flares out about 1 in 5 above
        # the plinth. Taper only the blank end, beyond the paired lights.
        end = north[1] + north[3] / 2
        rise = height - 2 - base
        if outline is None and (cy + depth / 2 <= end - rise or z >= height - 2):
            m.box(cx, cy, z, width, depth, high, mat)
            return

        if outline is None:
            outline = [
                (cx + sx * width / 2, cy + sy * depth / 2)
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]

        def section(at):
            setback = 0.2 * max(0, min(rise, height - 2 - at))
            points = []
            for px, py in outline:
                weight = max(0, min(1, 1 + (py - end) / rise))
                points.append((px, py - setback * weight, at))
            return points

        m.loft(section(z), section(z + high), mat)

    # Use the same gallery footprint for both floor seats and the wall
    # reveal. A fixed 2.8 m return used to close 0.8 m of the passage.
    if bridge:
        if (
            bridge.get("rotation_deg", 0)
            or b.get("rotation_deg", 0)
            or bridge.get("parts")
        ):
            raise ValueError("Gym deck requires an axis-aligned gallery")
        w, d = bridge["size_wh"]
        lip = bridge["xy"][0] - b["xy"][0] - w / 2
        mid_y = bridge["xy"][1] - b["xy"][1]
        start, stop = mid_y - d / 2, mid_y + d / 2
        seat = bridge["ground_z"] - b.get("ground_z", 0)
        if abs(seat + GALLERY_DECK - (base + 0.82)) > 1e-4:
            raise ValueError("Gym and gallery floors are at different levels")

    def deck(cx, low, high, width, *, slot=False):
        # Keep a full bearing below both slabs.
        west, east = cx - width / 2, cx + width / 2
        if not bridge or not (west < lip < east and low < stop and high > start):
            if slot:
                m.box(cx, (low + high) / 2, base, width, high - low + 0.14, 0.82, ivory)
            else:
                north_box(cx, (low + high) / 2, base, width, high - low, 0.82, ivory)
            return
        mid, depth = (low + high) / 2, high - low
        north_box(cx, mid, base, width, depth, seat - base, ivory)
        ring = [(west, low)]
        if low < start:
            ring.extend([(east, low), (east, start)])
        ring.extend([(lip, max(low, start)), (lip, min(high, stop))])
        if high > stop:
            ring.extend([(east, stop), (east, high)])
        ring.append((west, high))
        north_box(cx, mid, seat, width, depth, base + 0.82 - seat, ivory, outline=ring)

    for i, (x, y, w, d) in enumerate((north, south)):
        box = m.box if i else north_box
        h = height - (2 if not i else 0)
        # The upper frame runs out past the ground-floor glazing. On the north
        # block the open end of this frame also carries the hall name.
        gap = 6.8 if not i else 0
        cy, span = y + gap / 2, d - gap
        box(x, cy, 0, w - 4.1, span - 4.1, base, glass)
        if i:
            box(x, cy, base, w, span, 0.82, ivory)
        else:
            deck(x, cy - span / 2, cy + span / 2, w)
        box(x, cy, base + 0.82, w - 4.6, span - 4.6, h - base - 2.52, shade)
        box(x, y, h - 2.25, w, d, 2.25, ivory)
        box(x, y, h, w - 0.55, d - 0.55, 0.06, roof)
        if massing:
            continue
        for s in (-1, 1):
            for along in (True, False):
                length, depth = (w, span) if along else (span, w)

                def panel(
                    u,
                    z,
                    size,
                    high,
                    thickness,
                    inset,
                    mat,
                    *,
                    s=s,
                    depth=depth,
                    along=along,
                    x=x,
                    cy=cy,
                    box=box,
                ):
                    v = s * (depth / 2 - inset)
                    if along:
                        box(x + u, cy + v, z, size, thickness, high, mat)
                    else:
                        box(x + v, cy + u, z, thickness, size, high, mat)

                count = max(2, round((length - 4.5) / 3.2))
                for n in range(count + 1):
                    u = (length - 4.5) * (n / count - 0.5)
                    panel(u, 0, 0.115, base, 0.14, 2.06, aluminum)
                    if n % 2 == 0:
                        panel(u, 0, 0.56, base, 0.68, 1.55, ivory)
                panel(0, base - 0.56, length - 4.1, 0.12, 0.2, 2, aluminum)
                level, tall = base + 0.82, h - base - 3.07
                if i == 0 and s > 0 and not along:
                    # East return meets the stand gallery at the inter-hall slot.
                    # Leave the end of the wall open up to the soffit.
                    opening = stop - (cy - span / 2) if bridge else 2.8
                    soffit = seat + bridge["height"] - 0.42 if bridge else 8.12
                    if not 0 < opening < length or not level < soffit < level + tall:
                        raise ValueError("Gallery misses the gym return")
                    panel(opening / 2, level, length - opening, tall, 0.75, 0.38, ivory)
                    panel(
                        (opening - length) / 2,
                        soffit,
                        opening,
                        tall + level - soffit,
                        0.75,
                        0.38,
                        ivory,
                    )
                    continue
                if i == 0 and s < 0 and along:
                    panel(-1.45, level, length - 2.9, tall, 0.75, 0.38, ivory)
                    panel(
                        length / 2 - 1.45,
                        8.12,
                        2.9,
                        tall + level - 8.12,
                        0.75,
                        0.38,
                        ivory,
                    )
                    continue
                if i and along and s > 0:
                    # From the NW the south hall returns into the slot with
                    # tall terracotta blades (admissions photo 13.png). Stop
                    # at the inter-hall deck rather than mirroring them east.
                    left = -length / 2
                    jamb = left + 2.2
                    end = north[0] - north[2] / 2 - x
                    return_width = end - jamb
                    mid = (end + jamb) / 2
                    panel(left + 1.1, level, 2.2, tall, 2.31, 1.155, ivory)
                    panel((end - left) / 2, level, -left - end, tall, 0.75, 0.38, ivory)
                    lintel = height - 4.22
                    # Keep recessed solid backing up to the roof fascia bottom
                    # and project the canted tiled fascia (26.jpg) strictly proud
                    # of north_face so there is zero coplanar roof overlap.
                    panel(
                        mid,
                        lintel,
                        return_width,
                        level + tall - lintel,
                        2.28,
                        1.14,
                        ivory,
                    )
                    north_face = cy + depth / 2
                    x0, x1 = x + jamb, x + end
                    bot_pts = [
                        (x0, north_face, lintel),
                        (x1, north_face, lintel),
                        (x1, north_face + 0.04, lintel),
                        (x0, north_face + 0.04, lintel),
                    ]
                    top_pts = [
                        (x0, north_face, height - 0.01),
                        (x1, north_face, height - 0.01),
                        (x1, north_face + 0.20, height - 0.01),
                        (x0, north_face + 0.52, height - 0.01),
                    ]
                    m.loft(bot_pts, top_pts, upper_band)
                    # Crisp white soffit bevel directly below the canted return fascia.
                    panel(mid, lintel - 0.16, return_width, 0.16, 2.30, 1.15, fin)
                    panel(mid, level, return_width, lintel - level, 0.18, 2.18, glass)
                    for k in range(6):
                        u = jamb + return_width * k / 6
                        panel(u, level, 0.135, lintel - level, 0.23, 1.44, aluminum)
                        for j in range(6):
                            panel(
                                u + (j + 0.78) * return_width / 36,
                                level,
                                0.13,
                                lintel - level,
                                0.38,
                                1.27,
                                clay,
                            )
                    for j in range(1, 4):
                        panel(
                            mid,
                            level + j * (lintel - level) / 4,
                            return_width,
                            0.11,
                            0.22,
                            1.13,
                            aluminum,
                        )
                    # Closely spaced horizontal cladding seams on the canted return.
                    for k in range(1, 14):
                        f = k / 14
                        z = lintel + f * (height - 0.01 - lintel)
                        y_e = north_face + 0.04 + 0.16 * f + 0.015
                        y_w = north_face + 0.04 + 0.48 * f + 0.015
                        m.beam((x0, y_w, z), (x1, y_e, z), 0.022, aluminum)
                    continue
                if s > 0:
                    # No invented ornamental screens on the unseen returns.
                    panel(0, level, length, tall, 0.75, 0.38, ivory)
                    continue
                # Ratios from gym.jpg (west) and gym2.jpg (south), not survey data.
                if not i:
                    cut = length * 0.42
                    centre = (cut - length) / 2
                    # Four recessed lights, including the close pair at the north end.
                    edges = [cut - length / 2]
                    slot = length * 0.012
                    for ratio in (0.065, 0.15, 0.216, 0.242):
                        u = ratio * length
                        edges.extend((u - slot / 2, u + slot / 2))
                        panel(u, level, slot, tall, 0.12, 0.56, glass)
                    edges.append(length / 2)
                    for a0, a1 in zip(edges[::2], edges[1::2]):
                        mid = (a0 + a1) / 2
                        panel(mid, level, a1 - a0, tall, 2.32, 1.26, ivory)
                    panel(centre, level, cut, tall, 0.25, 2.28, glass)
                    # Interrupt the blades at the wider vertical glazing strips.
                    pitch = cut / 7
                    for k in range(7):
                        left = centre - cut / 2 + k * pitch
                        for j in range(7):
                            u = left + (j + 0.5) * pitch / 8
                            panel(u, level + 0.2, 0.105, tall - 0.55, 0.46, 1.94, clay)
                        if k:
                            panel(left, level, 0.093, tall, 0.23, 1.48, aluminum)
                    for k in range(1, 4):
                        z = level + k * tall / 4
                        panel(centre, z, cut, 0.081, 0.19, 2.09, aluminum)
                    # Projected ribs and shadow line below the long eave.
                    for k in range(16):
                        u = -length / 2 + (k + 0.5) * length / 16
                        panel(u, level + tall - 0.29, 0.21, 0.29, 2.14, 1.07, ivory)
                    continue

                # West: nine projecting fins, with narrower openings beyond both
                # outer fins. The south return stops short of the blank east end.
                cut = length * (0.61 if along else 0.82)
                centre = -length * 0.12 if along else 0
                for sign in (-1, 1):
                    end = (length - cut) / 2 - sign * centre
                    panel(sign * (length - end) / 2, level, end, tall, 2.6, 1.3, ivory)
                panel(0, h - 0.92, length, 0.92, 0.12, -0.045, fin)
                head = tall * 0.10
                clear = tall - head
                panel(centre, level + clear, cut, head, 2.22, 1.19, ivory)
                pitch = cut / 8 if along else length * 0.088
                if not along:
                    # gym.jpg: the two narrow outer recesses start below
                    # the eight central heads; keep their glazing set back.
                    side = cut / 2 - 4 * pitch
                    drop = clear * 0.10
                    for sign in (-1, 1):
                        panel(
                            sign * (cut - side) / 2,
                            level + clear - drop,
                            side,
                            drop,
                            2.22,
                            1.19,
                            ivory,
                        )
                panel(centre, level, cut, clear, 0.25, 2.28, glass)
                # Keep the dark lower ribbon and transom visible behind the blades.
                sill = level + clear * 0.16
                rail = level + clear * 0.68
                panel(centre, sill - 0.18, cut, 0.18, 0.85, 1.80, fin)
                for z in (rail, level + clear * 0.88):
                    panel(centre, z, cut, 0.105, 0.55, 1.93, aluminum)
                bounds = [centre + k * pitch for k in range(-4, 5)]
                for u in bounds:
                    panel(u, level, 0.46, tall, 2.66, 0.96, fin)
                    panel(u, base, 0.68, h - 0.92 - base, 0.62, -0.25, ivory)
                    panel(u, base - 0.34, 0.68, 0.34, 2.25, 0.57, fin)
                if not along:
                    bounds = [-cut / 2, *bounds, cut / 2]
                for a0, a1 in pairwise(bounds):
                    width = a1 - a0 - 0.46
                    blades = max(1, round(width / 0.44))
                    for j in range(blades):
                        u = a0 + 0.23 + (j + 0.5) * width / blades
                        panel(u, sill, 0.12, clear * 0.73, 0.32, 1.89, clay)
                    panel((a0 + a1) / 2, level, 0.09, clear, 0.18, 2.10, aluminum)
        if i and b.get("solar"):
            for row in range(10):
                for col in range(3):
                    if row < 4 and col == 0 and row > 0:
                        continue
                    box(
                        x + (col - 1) * w * 0.315,
                        y + (row - 4.5) * d * 0.074,
                        h + 0.06,
                        w * 0.302,
                        d * 0.053,
                        0.12,
                        panels,
                    )
        elif not i:
            for k in range(1, 9):
                box(x + (k / 9 - 0.5) * w, y, h + 0.06, 0.105, d - 0.6, 0.07, aluminum)
            for k in range(1, 12):
                box(x, y + (k / 12 - 0.5) * d, h + 0.06, w - 0.6, 0.1, 0.07, aluminum)
    # Keep the inter-hall slot completely open full-height above the 2nd-floor
    # podium deck (26.jpg & gym.jpg show a clear double-height portal revealing
    # the sky and CONN_GYM skybridge behind, with no intermediate slabs at z=9.35
    # or z=16.1). Align the lower deck strictly with the elevated walk (4.69/5.12).
    a, c = north[1] - north[3] / 2 + 6.8, south[1] + south[3] / 2
    deck(north[0], c, a, north[2] - 0.42, slot=True)
    box(north[0], (c + a) / 2, base - 0.19, north[2] - 0.6, a - c, 0.19, aluminum)
    if not massing:
        # Single guardrail along the west edge of the 2nd-floor terrace deck.
        z = base + 0.82
        fx = north[0] - north[2] / 2 + 0.36
        for j in range(13):
            box(fx, c + (a - c) * j / 12, z, 0.065, 0.066, 1.08, aluminum)
        for dz, th in ((0.54, 0.045), (1.05, 0.085)):
            box(fx, (a + c) / 2, z + dz, 0.095, a - c, th, aluminum)
