"""Campus tracks, west grandstand and court grids."""

from math import sqrt

from geometry import material
from layout import GALLERY_DECK, ellipse


def _oval(rx, ry, inset=0, steps=72):
    r, offset = rx - inset, ry - rx
    return ellipse(0, offset, r, r, steps, 0, 180) + ellipse(
        0, -offset, r, r, steps, 180, 180
    )


def _finish_numbers(m, inner, pitch, finish, white, z=0.222):
    # ty14: estimate the marking positions just before the south finish.
    # Stroke indices on a 3x3 grid, read left to right, top to bottom.
    # A runner facing south sees west on the right; lane 1 is innermost.
    digits = (
        "428",
        "136479",
        "1397 56",
        "146 39",
        "314697",
        "317964",
        "138",
        "13971 46",
    )
    for lane, strokes in enumerate(digits):
        x = -inner - (lane + 0.5) * pitch
        for path in strokes.split():
            points = []
            for digit in path:
                row, col = divmod(int(digit) - 1, 3)
                points.append(
                    (x - (col - 1) * 0.22 * pitch, finish + 1.16 + (row - 1) * 0.72)
                )
            closed = path[0] == path[-1]
            m.line(points[:-1] if closed else points, 0.115, z, white, closed)


def track(m, b):
    rx, ry = (v / 2 for v in b["size_wh"])
    west = b.get("straight") == "west"
    red = (
        material("Taoyuan_Track", "813f39")
        if west
        else material("Main_Track", "ae5547")
    )
    edge = rx * (0.245 if west else 0.235)
    m.prism(_oval(rx, ry), 0, 0.22, red)
    if west:
        # The west straight continues past both tangencies, inside size_wh.
        # Keep 1 mm proud of the oval so Track_Edge sits within 2-3 mm lift.
        m.box(-0.88 * rx, 0, 0, 0.24 * rx, 1.96 * ry, 0.221, red)
    if west:
        trim = material("Track_Edge", "d7baaa")
        m.line(_oval(rx, ry, edge - 0.18), 0.095, 0.223, trim, True)
        turf = material("Taoyuan_Turf", "43744d")
        m.prism(_oval(rx, ry, edge), 0.22, 0.03, turf)
        x, y = 0.67 * rx, 0.55 * ry
        stripe = material("Taoyuan_Mown", "507f56")
        for i in range(0, 20, 2):
            m.box(0, (i - 9.5) * y / 10, 0.25, 2 * x, y / 10, 0.002, stripe)
        m.line(
            [(-x, -y), (x, -y), (x, y), (-x, y)],
            0.09,
            0.254,
            material("Taoyuan_Boundary", "afaf91"),
            True,
        )
        return

    # Broad rectangular grass, red north end, two grass sectors to the south.
    r, offset = rx - edge, ry - rx
    white = material("Main_White", "faf7ec")
    lanes = b.get("lanes")
    line_z = 0.222
    if lanes == 8:
        # Keep both margins on the rubber. Transverse marks stop at the rails.
        outer, inner = rx - 0.16, r + 0.35
        for i in range(lanes + 1):
            inset = rx - outer + (outer - inner) * i / lanes
            m.line(_oval(rx, ry, inset), 0.085, line_z, white, True)
        for end in (-offset, offset):
            m.line([(-outer, end), (-inner, end)], 0.12, line_z, white)
        pitch = (outer - inner) / lanes
        _finish_numbers(m, inner, pitch, -offset, white, line_z)
        # The meet image shows a short dash across each lane above its number.
        # Do not extrapolate unlocated yellow marks around the rest of the oval.
        for i in range(lanes):
            x = -inner - (i + 0.5) * pitch
            y = -offset + 2.22
            m.line([(x - 0.40 * pitch, y), (x + 0.40 * pitch, y)], 0.075, line_z, white)
    else:
        m.line(
            _oval(rx, ry, edge - 0.18),
            0.095,
            line_z,
            material("Track_Edge", "d7baaa"),
            True,
        )
    turf = material("Main_Grass", "788450")
    y = min(0.615 * ry, offset + 0.48 * r)
    x = min(0.73 * rx, sqrt((0.99 * r) ** 2 - max(0, y - offset) ** 2))
    m.box(0, 0, 0.22, 2 * x, 2 * y, 0.03, turf)
    # Set the *outer face*, not the centre of the 120 mm uprights, on
    # the turf edge. The rubber beyond it is 30 mm below the grass.
    goal_line = y - 0.06
    # ty5.jpg & stand.jpg: white football pitch markings on the main stadium
    # turf only (never extrapolated to Taoyuan). Inset strictly inside turf.
    px, py = x - 1.2, goal_line - 0.08
    pitch_z = 0.252
    m.line([(-px, -py), (px, -py), (px, py), (-px, py)], 0.12, pitch_z, white, True)
    m.line([(-px, 0), (px, 0)], 0.12, pitch_z, white)
    m.line(ellipse(0, 0, 9.15, 9.15, 48), 0.12, pitch_z, white, True)
    for side in (-1, 1):
        # Penalty box & goal area (strictly inside turf and outside lane-number Y band).
        m.line(
            [
                (-20.16, side * py),
                (-20.16, side * (py - 16.5)),
                (20.16, side * (py - 16.5)),
                (20.16, side * py),
            ],
            0.12,
            pitch_z,
            white,
        )
        m.line(
            [
                (-9.16, side * py),
                (-9.16, side * (py - 5.5)),
                (9.16, side * (py - 5.5)),
                (9.16, side * py),
            ],
            0.12,
            pitch_z,
            white,
        )
        # Goal mouth faces midfield.
        for post in (-3.66, 3.66):
            m.box(post, side * goal_line, 0.25, 0.12, 0.12, 2.44, white)
        m.box(0, side * goal_line, 2.69, 7.44, 0.12, 0.12, white)
        # Rear stays and mesh are a simplified treatment of the photographed nets.
        net = material("Goal_Net", "d7d9cd")

        def rear(z, side=side):
            return side * (goal_line + 1.87 - (z - 0.25) * 0.46)

        foot = 0.22 + 0.058 / 2  # rear crossbar rests on rubber, not turf
        for post in (-3.66, 3.66):
            bottom = (post, rear(foot), foot)
            top = (post, rear(2.67), 2.67)
            m.beam((post, side * y, 0.28), bottom, 0.058, white)
            m.beam((post, side * goal_line, 2.67), top, 0.065, white)
            m.beam(bottom, top, 0.061, white)
            for j in range(1, 7):
                u = j / 7
                m.beam(
                    (
                        post,
                        side * y + u * (rear(foot) - side * y),
                        0.28 + u * (foot - 0.28),
                    ),
                    (
                        post,
                        side * goal_line + u * (rear(2.67) - side * goal_line),
                        2.67,
                    ),
                    0.012,
                    net,
                )
        for i in range(1, 37):
            u = -3.66 + i * 7.32 / 37
            m.beam((u, rear(foot), foot), (u, rear(2.67), 2.67), 0.013, net)
            m.beam((u, side * goal_line, 2.67), (u, rear(2.67), 2.67), 0.013, net)
        for i in range(13):
            z = foot + i * (2.67 - foot) / 12
            m.beam((-3.66, rear(z), z), (3.66, rear(z), z), 0.014 if i else 0.058, net)
            if 0 < i < 12:  # outer rows already have side rails
                front = 0.28 + i * (2.67 - 0.28) / 12
                for post in (-3.66, 3.66):
                    m.beam(
                        (post, side * goal_line, front), (post, rear(z), z), 0.012, net
                    )
        arc = ellipse(0, -offset, r * 0.94, r * 0.94, 14, 270 + side * 9, side * 49)
        top = -y - 0.05 * r
        if arc[-1][1] < top:
            m.prism(arc + [(arc[-1][0], top), (arc[0][0], top)], 0.22, 0.03, turf)


def stand(m, b, massing=False):
    w, d = b["size_wh"]
    h = b["height"]
    stone = material("Stand_Precast", "d4d1c7")
    blue = material("Stand_Blue", "65b2db")
    warm = material("Stand_Centre", "da805f")
    frame = material("Stand_Steel", "343b42", 0.43, 0.4)
    soffit_mat = material("Stand_Soffit", "282e34", 0.52, 0.26)
    rail = material("Stand_Rail", "d5d8da", 0.30, 0.68)
    vip_glass = material("Stand_VIP_Glass", "446172", 0.08, 0.14)
    vip_frame = material("Stand_VIP_Frame", "c8cccf", 0.34, 0.45)
    clay = material("Stand_Fins", "985941")
    shadow = material("Stand_Recess", "493c37")
    roof = material("Stand_Roof", "d7d7cc", 0.45, 0.18)

    # West service volume and lower projecting gallery behind the seats.
    # stand.jpg: keep rear volume at gallery cornice height (0.635*h = 10.80 m,
    # still 2.93 m above the 7.87 m blind recess soffit) so no bright wall
    # pokes up behind the open dark steel canopy trusses.
    west, rear = -w / 2, -0.18 * w
    rear_h = 0.635 * h
    if "landing" in b:
        mid, depth, floor = b["landing"]
        deck_end = west + depth
        soffit = floor + 2.75
        back = west + 3.2
        for lo, hi in ((-d / 2, mid - 2.5), (mid + 2.5, d / 2)):
            m.box(-0.34 * w, (lo + hi) / 2, 0, rear - west, hi - lo, rear_h, stone)
        m.box(-0.34 * w, mid, soffit, rear - west, 5, rear_h - soffit, stone)
        m.box((back + rear) / 2, mid, 0, rear - back, 5, soffit, stone)
        m.box(
            (west + deck_end) / 2,
            mid,
            0,
            deck_end - west,
            5,
            floor - GALLERY_DECK,
            stone,
        )
        m.box((deck_end + back) / 2, mid, 0, back - deck_end, 5, floor, stone)
    else:
        m.box(-0.34 * w, 0, 0, rear - west, d, rear_h, stone)
    m.box(-0.135 * w, 0, 0, 0.09 * w, 0.82 * d, 0.62 * h, stone)
    first, increment = 0.123, 0.022
    if massing:
        for i in range(6):
            m.box(
                (0.50 - (i + 0.5) * 0.59 / 6) * w,
                0,
                0,
                0.59 * w / 6,
                d,
                (first + 2 * increment * i) * h,
                stone,
            )
        m.box(0.10 * w, 0, 0.982 * h, 0.8 * w, 0.76 * d, 0.018 * h, roof)
        for i in range(-5, 6):
            m.box(-0.14 * w, i * 0.074 * d, 0.62 * h, 0.49, 0.49, 0.362 * h, frame)
        return
    # Clean coping lip on rear volume & outer terracotta louver bays.
    m.box(-0.34 * w, 0, rear_h, rear - west + 0.08, d + 0.08, 0.09, vip_frame)
    for side in (-1, 1):
        y = side * 0.446 * d
        m.box(-0.175 * w, y, 0.37 * h, 0.01 * w, 0.072 * d, 0.24 * h, shadow)
        for i in range(17):
            m.box(
                -0.164 * w,
                y + (i - 8) * 0.0042 * d,
                0.37 * h,
                0.016 * w,
                0.16,
                0.24 * h,
                clay,
            )
    m.box(-0.083 * w, 0, 0.55 * h, 0.016 * w, 0.82 * d, 0.07 * h, stone)
    # stand.jpg: central glazed VIP/commentary box flanked by 5+5 terracotta
    # louver bays. Keep the single Stand_Recess backing at y=0 for test parity.
    vip_w = 0.166 * d
    m.box(-0.088 * w, 0, 0.39 * h, 0.004 * w, vip_w, 0.16 * h, shadow)
    m.box(-0.085 * w, 0, 0.395 * h, 0.005 * w, vip_w - 0.18, 0.15 * h, vip_glass)
    for z in (0.39 * h, 0.495 * h, 0.545 * h):
        m.box(-0.082 * w, 0, z, 0.009 * w, vip_w, 0.075, vip_frame)
    for k in range(7):
        y = (k / 6 - 0.5) * (vip_w - 0.08)
        m.box(-0.082 * w, y, 0.39 * h, 0.009 * w, 0.085, 0.16 * h, vip_frame)
    for j in (*range(-6, -1), *range(2, 7)):
        y = j * 0.06 * d
        m.box(-0.088 * w, y, 0.39 * h, 0.004 * w, 0.047 * d, 0.16 * h, shadow)
        for i in range(-4, 5):
            m.box(
                -0.08 * w, y + i * 0.005 * d, 0.39 * h, 0.012 * w, 0.15, 0.16 * h, clay
            )

    # Seat backs on the west edge of each tread: spectators face +X.
    # A taller exposed base needs an extra approach tread. Keep both the
    # field clearance and the connection at the back of the stand.
    aisle, run, steps = 0.725, 0.31, 8
    front = w / 2 - steps * run
    step = (front + 0.09 * w) / 12
    rise = increment * h
    approach = (first * h - rise / 2) / (steps + 1)
    for j in range(-4, 5):
        y = j * d / 9
        central = abs(j) <= 1
        for sign in (-1, 1):
            u = y + sign * (d / 18 - aisle / 2)
            for k in range(steps):
                m.box(
                    w / 2 - (k + 0.5) * run, u, 0, run, aisle, (k + 1) * approach, stone
                )
        count = max(1, int((d / 9 - 1.45) / 0.56))
        for i in range(12):
            x = front - (i + 0.5) * step
            z = (first + increment * i) * h
            # Split each seating rise into two treads in the clear aisles.
            m.box(x, y, 0, step, d / 9 - 2 * aisle, z, stone)
            for sign in (-1, 1):
                u = y + sign * (d / 18 - aisle / 2)
                m.box(x + step / 4, u, 0, step / 2, aisle, z - rise / 2, stone)
                m.box(x - step / 4, u, 0, step / 2, aisle, z, stone)
            color = warm if central and i < 6 else blue
            # One continuous plinth per row supports the thinner seat pans.
            m.box(x - 0.04, y, z, 0.39, count * 0.56 - 0.09, 0.17, frame)
            for k in range(count):
                u = y + (k + 0.5 - count / 2) * 0.56
                m.box(x, u, z + 0.17, 0.55, 0.49, 0.08, color)
                m.box(x - 0.22, u, z + 0.25, 0.10, 0.49, 0.34, color)
        # stand.jpg / ty14.jpg: silver safety guardrail along the front plinth
        # of each seating bay, stopping cleanly at the aisle stair openings.
        bay_w = d / 9 - 2 * aisle
        rail_x = front - 0.07
        rail_z = first * h
        for k in range(5):
            u = y + (k / 4 - 0.5) * (bay_w - 0.16)
            m.box(rail_x, u, rail_z, 0.045, 0.045, 0.90, rail)
        for dz in (0.45, 0.88):
            m.box(rail_x, y, rail_z + dz, 0.045, bay_w - 0.12, 0.042, rail)

    # Outer stepped side cheek handrails at both ends of the open blue wings (ty14.jpg).
    for side in (-1, 1):
        ey = side * (d / 2 - 0.08)
        m.beam(
            (front - 0.2, ey, first * h + 0.95),
            (-0.09 * w + 0.2, ey, (first + 11 * increment) * h + 0.95),
            0.052,
            rail,
        )
        for i in (0, 3, 6, 9, 11):
            px = front - (i + 0.5) * step
            pz = (first + increment * i) * h
            m.box(px, ey, pz, 0.048, 0.048, 0.95, rail)

    # stand.jpg / ty14.jpg: upward-sloping tapered cantilever canopy with dark
    # enclosed soffit, dark fascia trim, and bold V-strut steel roof trusses.
    x_back, x_front = -0.30 * w, 0.50 * w
    half_c = 0.38 * d
    z_b0, z_b1 = 0.908 * h, 0.946 * h
    z_f0, z_f1 = 0.972 * h, 1.000 * h
    z_bm, z_fm = (z_b0 + z_b1) / 2, (z_f0 + z_f1) / 2
    for z0_b, z1_b, z0_f, z1_f, mat in (
        (z_b0, z_bm, z_f0, z_fm, soffit_mat),
        (z_bm, z_b1, z_fm, z_f1, roof),
    ):
        section = [
            (x_back, z0_b),
            (x_front, z0_f),
            (x_front, z1_f),
            (x_back, z1_b),
        ]
        m.loft(
            [(x, -half_c, z) for x, z in section],
            [(x, half_c, z) for x, z in section],
            mat,
        )
    # Dark perimeter fascia edging on front, rear, and both gable ends of canopy.
    m.box(
        x_front + 0.04,
        0,
        z_f0 - 0.02,
        0.14,
        2 * half_c + 0.16,
        z_f1 - z_f0 + 0.02,
        frame,
    )
    m.box(
        x_back - 0.04,
        0,
        z_b0 - 0.02,
        0.14,
        2 * half_c + 0.16,
        z_b1 - z_b0 + 0.02,
        frame,
    )
    gable = [
        (x_back, z_b0 - 0.02),
        (x_front, z_f0 - 0.02),
        (x_front, z_f1),
        (x_back, z_b1),
    ]
    for side in (-1, 1):
        y0, y1 = (side * half_c, side * (half_c + 0.08))
        if y0 > y1:
            y0, y1 = y1, y0
        m.loft(
            [(x, y0, z) for x, z in gable],
            [(x, y1, z) for x, z in gable],
            frame,
        )

    def soffit_z(x):
        return z_b0 + (z_f0 - z_b0) * (x - x_back) / (x_front - x_back)

    for i in range(11):
        y = (i - 5) * 0.074 * d
        col_x = -0.14 * w
        col_top = soffit_z(col_x)
        m.box(col_x, y, 0.62 * h, 0.48, 0.48, col_top - 0.62 * h, frame)
        # Main tapered cantilever bottom chord rising cleanly to the front nose.
        nodes = [((-0.14 + j * 0.15) * w, y, (0.72 + j * 0.063) * h) for j in range(5)]
        m.beam(
            (x_back + 0.2, y, soffit_z(x_back + 0.2) - 0.08),
            (x_front - 0.2, y, soffit_z(x_front - 0.2) - 0.08),
            0.26,
            frame,
        )
        m.beam(
            nodes[0], (x_front - 0.3, y, soffit_z(x_front - 0.3) - 0.10), 0.30, frame
        )
        for j in range(1, 4):
            top = (nodes[j][0], y, soffit_z(nodes[j][0]) - 0.08)
            m.beam(nodes[j], top, 0.16, frame)
            m.beam(nodes[j - 1], top, 0.16, frame)
        # Bold dark V-bracing under the rear canopy bay (stand.jpg).
        if i:
            last = y - 0.074 * d
            foot = (col_x, last, 0.635 * h)
            mid = (col_x, (last + y) / 2, col_top - 0.12)
            m.beam(foot, mid, 0.25, frame)
            m.beam(mid, (col_x, y, 0.635 * h), 0.25, frame)
            m.beam(
                (col_x, last, col_top - 0.12), (col_x, y, col_top - 0.12), 0.28, frame
            )
    for j in range(9):
        px = -0.26 * w + j * 0.092 * w
        m.box(px, 0, soffit_z(px) - 0.14, 0.15, 2 * half_c, 0.14, frame)


def courts(m, b):
    w, d = b["size_wh"]
    nx, ny = b["grid"]
    kind = b.get("sport", "basket")
    blue = b.get("surface") == "blue"
    green = material("Court_Apron", "508c89")
    surface = paint = green
    if kind == "basket":
        surface = material("Court_Red", "cd605c")
        if blue:
            paint = material("Court_Navy", "25395b")
            surface = material("Court_Clay", "ae6e60")
    elif kind == "tennis":
        surface = material("Court_Blue", "3a6da1")
        paint = material("Tennis_Green", "547d70")
    ink = material("Court_Lines", "faf4ec")
    rail = material("Court_Fence", "304443", 0.42, 0.35)
    m.box(0, 0, 0, w, d, 0.2, surface)

    if kind == "grass":
        grass = material("North_Turf", "356549")
        m.box(0, 0, 0.20, w, d, 0.02, grass)
        stripe = material("North_Turf_Light", "427452")
        for j in range(1, 18, 2):
            m.box(0, (j - 8.5) * d / 18, 0.22, w, d / 18, 0.002, stripe)
        for i in range(nx):
            x = w * ((i + 0.5) / nx - 0.5)
            a, c = w * 0.43 / nx, d * 0.437
            m.line(
                [(x - a, -c), (x + a, -c), (x + a, c), (x - a, c)],
                0.083,
                0.224,
                ink,
                True,
            )
            m.line([(x - a, 0), (x + a, 0)], 0.083, 0.224, ink)
            m.line(ellipse(x, 0, 2.65, 2.65, 32), 0.08, 0.224, ink, True)
        return

    # Shared fences belong to the grid, not to both adjacent courts.
    for j in range(ny + 1):
        if j not in (0, ny) and kind != "tennis":
            continue
        y = (d - 0.12) * (j / ny - 0.5)
        for i in range(nx * 4 + 1):
            x = (w - 0.12) * (i / (nx * 4) - 0.5)
            m.box(x, y, 0.2, 0.098, 0.098, 3.36, rail)
        for z in (0.48, 1.75, 3.54):
            m.box(0, y, z, w, 0.068, 0.088, rail)
    if kind == "basket" and not blue:
        # Perimeter mesh and twin luminaires visible in the sports department's
        # outdoor-court photograph. Leave gaps at both ends of the side fence.
        for side in (-1, 1):
            xx = side * (w / 2 - 0.06)
            for j in range(8):
                m.box(xx, (j - 3.5) * (d - 4) / 7, 0.2, 0.10, 0.10, 3.36, rail)
            for z in (0.48, 1.75, 3.54):
                m.box(xx, 0, z, 0.067, d - 4, 0.088, rail)
            for j in range(1, nx, 2):
                xx = w * (j / nx - 0.5)
                yy = side * (d / 2 - 0.22)
                m.box(xx, yy, 0.2, 0.125, 0.125, 6.5, rail)
                m.box(xx, yy, 6.54, 1.6, 0.13, 0.13, rail)
                for t in (-1, 1):
                    m.box(xx + t * 0.57, yy, 6.65, 0.53, 0.35, 0.28, rail)
                    m.box(xx + t * 0.57, yy - side * 0.18, 6.69, 0.47, 0.03, 0.21, ink)
    if kind == "tennis":
        for i in range(nx + 1):
            x = (w - 0.12) * (i / nx - 0.5)
            for j in range(1, ny * 8):
                if j % 8:
                    m.box(
                        x,
                        (d - 0.12) * (j / (ny * 8) - 0.5),
                        0.2,
                        0.098,
                        0.098,
                        3.36,
                        rail,
                    )
            for z in (0.48, 1.75, 3.54):
                m.box(x, 0, z, 0.068, d, 0.088, rail)
    if kind not in ("basket", "tennis"):
        # The east side of the Taoyuan field suggests a 4×3 grid, but the
        # image doesn't establish the sport. Keep the blue margins only.
        prefix = "Court_" if kind == "court" else "Volley_"
        base = material(prefix + "Field", "456395" if kind == "court" else "bf7368")
        pad = material(prefix + "Pad", "98a7ae" if kind == "court" else "547d70")
        m.box(0, 0, 0.2, w, d, 0.01, base)
        for i in range(nx):
            for j in range(ny):
                if [i, j] in b.get("row_gaps", []):
                    continue
                x, y = w * ((i + 0.5) / nx - 0.5), d * ((j + 0.5) / ny - 0.5)
                if kind == "volley":
                    hw, hd = min(4.5, 0.35 * w / nx), min(9.0, 0.38 * d / ny)
                    pad_w = max(w * 0.71 / nx, 2 * hw + 0.14)
                    pad_d = max(d * 0.76 / ny, 2 * hd + 0.14)
                    m.box(x, y, 0.21, pad_w, pad_d, 0.012, pad)
                    m.line(
                        [
                            (x - hw, y - hd),
                            (x + hw, y - hd),
                            (x + hw, y + hd),
                            (x - hw, y + hd),
                        ],
                        0.065,
                        0.224,
                        ink,
                        True,
                    )
                    for k in (-1, 0, 1):
                        m.line(
                            [(x - hw, y + k * hd / 3), (x + hw, y + k * hd / 3)],
                            0.065,
                            0.224,
                            ink,
                        )
                    for s in (-1, 1):
                        m.box(x + s * (hw + 0.85), y, 0.2, 0.105, 0.105, 2.5, rail)
                    m.box(x, y, 2.57, 2 * hw + 1.71, 0.05, 0.069, ink)
                    for k in range(7):
                        m.box(x, y, 1.61 + k * 0.135, 2 * hw + 1.71, 0.025, 0.019, rail)
                else:
                    m.box(x, y, 0.21, w * 0.71 / nx, d * 0.76 / ny, 0.012, pad)
        return

    coat = 0.025
    line_z = 0.2 + coat + 0.002
    for i in range(nx):
        for j in range(ny):
            x, y = w * ((i + 0.5) / nx - 0.5), d * ((j + 0.5) / ny - 0.5)
            a, c = 0.43 * w / nx, 0.445 * d / ny
            if kind == "tennis":
                a, c = 0.36 * w / nx, 0.36 * d / ny
            # Carry the paint 20 mm past the outer half of the boundary stroke
            # so zero corner/miter vertices overhang onto the lower apron.
            width = 0.085
            m.box(x, y, 0.2, 2 * a + width + 0.04, 2 * c + width + 0.04, coat, paint)
            boundary = [(x - a, y - c), (x + a, y - c), (x + a, y + c), (x - a, y + c)]
            m.line(boundary, width, line_z, ink, True)
            if kind == "tennis":
                _tennis(m, x, y, a, c, ink, rail, line_z)
            else:
                _basket(m, x, y, a, c, ink, rail, surface, line_z)


def _tennis(m, x, y, a, c, ink, rail, line_z):
    singles, service = a * 8.23 / 10.97, c * 6.4 / 11.885
    span = a * (1 + 0.914 / 5.485)
    m.line([(x, y - service), (x, y + service)], 0.075, line_z, ink)
    m.box(x, y, 0.225, 0.055, 0.03, 0.915, ink)
    for s in (-1, 1):
        u, v = x + s * singles, y + s * service
        m.line([(u, y - c), (u, y + c)], 0.075, line_z, ink)
        m.line([(x - singles, v), (x + singles, v)], 0.075, line_z, ink)
        post = x + s * span
        m.box(post, y, 0.2, 0.10, 0.10, 1.10, rail)
        m.beam((post, y, 1.295), (x, y, 1.14), 0.065, ink)
        for k in range(1, 6):
            m.beam((post, y, 0.225 + 0.18 * k), (x, y, 0.225 + 0.155 * k), 0.03, rail)


def _basket(m, x, y, a, c, ink, rail, accent, line_z):
    # A 1 mm accent coat keeps continuous strokes 1–2 mm above both colors.
    sx, sy = a / 7.5, c / 14
    board_glass = material("Court_Backboard", "dce8ee", 0.08, 0.10)
    rim_mat = material("Court_Rim", "e35524", 0.30, 0.48)
    net_mat = material("Goal_Net", "d7d9cd")
    m.prism(ellipse(x, y, 1.8 * sx, 1.8 * sy, 32), 0.225, 0.001, accent)
    m.line(ellipse(x, y, 1.8 * sx, 1.8 * sy, 32), 0.08, line_z, ink, True)
    m.line([(x - a, y), (x + a, y)], 0.08, line_z, ink)
    for s in (-1, 1):
        base, free = y + s * c, y + s * 8.2 * sy
        key = 2.45 * sx
        m.box(x, (base + free) / 2, 0.225, 2 * key, 5.8 * sy, 0.001, accent)
        m.line(
            [(x - key, base), (x - key, free), (x + key, free), (x + key, base)],
            0.08,
            line_z,
            ink,
        )
        m.line(ellipse(x, free, 1.8 * sx, 1.8 * sy, 20, 0, -180 * s), 0.08, line_z, ink)
        hoop = base - s * 1.575 * sy
        arc = ellipse(x, hoop, 6.75 * sx, 6.75 * sy, 32, -9.37 * s, -161.26 * s)
        m.line([(arc[0][0], base), *arc, (arc[-1][0], base)], 0.08, line_z, ink)
        post = base + s * 0.8 * sy
        board = hoop + s * 0.375
        m.box(x, post, 0.2, 0.19, 0.19, 2.55, rail)
        m.beam((x, post, 2.65), (x, board, 3.55), 0.16, rail)
        # ty2.jpg: twin diagonal side braces + framed tempered-glass backboard +
        # shooter's square + orange steel rim + tapered white nylon net.
        for side in (-1, 1):
            m.beam((x, post, 2.55), (x + side * 0.68, board, 3.65), 0.045, rail)
        m.box(x, board, 3.125, 1.8, 0.06, 1.05, board_glass)
        for z_bar in (3.125, 4.13):
            m.box(x, board - s * 0.025, z_bar, 1.82, 0.045, 0.045, ink)
        for side in (-1, 1):
            m.box(x + side * 0.885, board - s * 0.025, 3.125, 0.045, 0.045, 1.05, ink)
        # Shooter's box behind the rim.
        for z_bar in (3.24, 3.67):
            m.box(x, board - s * 0.036, z_bar, 0.59, 0.015, 0.035, ink)
        for side in (-1, 1):
            m.box(x + side * 0.278, board - s * 0.036, 3.24, 0.035, 0.015, 0.46, ink)
        # A flange and short arm overlap both the board and the flat rim strip.
        m.box(x, hoop + s * 0.32, 3.15, 0.22, 0.08, 0.23, rail)
        m.box(x, hoop + s * 0.275, 3.215, 0.13, 0.13, 0.065, rail)
        rim_pts = ellipse(x, hoop, 0.226, 0.226, 16)
        m.line(rim_pts, 0.055, 3.275, rim_mat, True)
        net_bot = ellipse(x, hoop, 0.125, 0.125, 8)
        for k in range(8):
            rx0, ry0 = rim_pts[k * 2]
            bx0, by0 = net_bot[k]
            bx1, by1 = net_bot[(k + 1) % 8]
            m.beam((rx0, ry0, 3.26), (bx0, by0, 2.86), 0.014, net_mat)
            m.beam((rx0, ry0, 3.26), (bx1, by1, 2.86), 0.014, net_mat)
