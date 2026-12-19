"""West entrance study. See lib.cwxu.edu.cn/info/1096/{1940,2243}.htm.
The opening, stairs and stone are recognizable in both views. Dimensions are estimates.
Local u goes to camera-right, d outwards from the drum centre.
"""

from math import atan2, cos, radians, sin

from geometry import material
from landmarks import add_inscription

# The stone slopes down the upper flight towards the plaza.
STONE_BACK, STONE_FRONT = 28.50, 32.98
STONE_TOP, STONE_LOW = 4.44, 2.72


def point(angle, u, d, z):
    a = radians(angle)
    return d * cos(a) - u * sin(a), d * sin(a) + u * cos(a), z


def entry_signs(parent, b, col):
    angle = b["entrance_angle_deg"]
    finish = material("Entry_Relief", "d3d0c3", 0.59)
    tilt = atan2(STONE_TOP - STONE_LOW, STONE_FRONT - STONE_BACK)
    for i, (name, width, fraction, lift) in enumerate(
        zip(b["entry_inscription"], (3.53, 3.96), (0.63, 0.89), (0.014, 0.004))
    ):
        d = STONE_BACK + fraction * (STONE_FRONT - STONE_BACK)
        z = STONE_TOP + fraction * (STONE_LOW - STONE_TOP)
        label = {
            "id": b["id"] + "_Relief_" + str(i),
            "sign": name,
            "size_wh": b["size_wh"],
            "height": b["height"],
            "sign_mount": [*point(angle, 0, d, z + lift), angle + 90, width],
        }
        add_inscription(parent, label, col, tilt=tilt, finish=finish)


def entrance(m, angle, massing=False):
    frame = material("Entry_Frame", "303d46", 0.29, 0.54)
    doors = material("Library_Doors", "263e54", 0.14, 0.66)
    glazing = material("Glass_Entry", "394e5d", 0.13, 0.29)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    wall = material("Entry_Cladding", "c57044", 0.56, 0.04)
    joint = material("Copper_Shade", "a35232", 0.54, 0.18)
    soffit = material("Entry_Soffit", "eceae4")
    stone = material("Entry_Steps", "bbb9b1", 0.76)
    plaque = material("Entry_Stone", "99958e", 0.64)
    led = material("Entry_Display", "193b4d", 0.22, 0.15)
    shader = next(n for n in led.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Emission Color"].default_value = (0.04, 0.24, 0.36, 1)
    shader.inputs["Emission Strength"].default_value = 0.14
    lamp = material("Lamp", "ffedba")
    line = material("Door_Safety_Band", "3783ac", 0.44)

    def pt(u, d, z):
        return point(angle, u, d, z)

    def box(u, d, z, w, depth, h, mat):
        m.box(*pt(u, d, z), w, depth, h, mat, angle + 90)

    def bar(a, b, width, mat=steel):
        m.beam(pt(*a), pt(*b), width, mat)

    # The lobby is cut into the body, not pasted on a curved wall.
    deck = 4.33
    box(0, 25.6, 0, 15.6, 6.1, deck, stone)
    box(0, 30.7, 11.65, 23.4, 15.8, 1.99, wall)
    box(0, 30.7, 11.59, 22.2, 15.8, 0.06, soffit)
    for d, width in ((28.2, 13.12), (34.3, 18.55)):
        box(0, d, 11.05, width, 0.47, 0.58, soffit)
    if massing:
        for side in (-1, 1):
            box(side * 10.45, 30.65, 0, 2.4, 15.8, 11.65, wall)
        box(0, 23.53, deck, 18.64, 0.22, 11.63 - deck, glazing)
        box(0, 23.7, deck, 6.22, 0.1, 2.58, doors)
        for k in range(12):
            box(0, 38.5 - (k + 0.5) * 0.84, 0, 18.5, 0.84, 0.13 + (k + 1) * 0.35, stone)
        return
    # Subtle soffit panel joints and recessed architectural downlights.
    for d_light in (26.2, 31.3, 36.2):
        bar((-8.8, d_light - 1.4, 11.585), (8.8, d_light - 1.4, 11.585), 0.022, plaque)
        for u_light in (-6.4, -3.2, 0.0, 3.2, 6.4):
            lx, ly, lz = pt(u_light, d_light, 11.56)
            m.cylinder(lx, ly, lz, 0.145, 0.032, frame, 12)
            m.cylinder(lx, ly, lz - 0.004, 0.105, 0.014, lamp, 12)
    for side in (-1, 1):
        # Side returns flare in steps as the flight widens.
        for start, end, inside in (
            (22.4, 28.45, 6.14),
            (28.45, 33.8, 7.69),
            (33.8, 38.55, 9.27),
        ):
            outer = 11.65
            mid = side * (inside + outer) * 0.5
            box(mid, (start + end) / 2, 0, outer - inside, end - start, 11.66, wall)
            box(side * (inside + 0.05), end - 0.23, 0, 0.49, 0.46, 11.65, wall)
            # Granite plinth kick-base along stepped terracotta side walls.
            box(
                side * (inside - 0.015),
                (start + end) / 2,
                0,
                0.06,
                end - start,
                0.24,
                stone,
            )
            if start == 22.4:
                box(side * (inside - 0.055), 25.19, deck, 0.13, 2.41, 2.43, frame)
            for h in range(1, 10):
                bar(
                    (side * inside, start, 1.18 * h),
                    (side * inside, end, 1.18 * h),
                    0.022,
                    joint,
                )
            for j in range(1, 4):
                d = start + (end - start) * j / 4
                bar((side * inside, d, 0.24), (side * inside, d, 11.54), 0.022, joint)
    # Dark head rail behind the glazed transom. The paired doors sit on the landing.
    box(0, 23.84, deck + 2.49, 12.1, 0.57, 0.37, frame)
    for k in range(-3, 4):
        box(k * 1.57, 23.99, deck + 2.465, 0.106, 0.106, 0.026, soffit)
    # Back glass wall, transoms and paired metal handles with a horizontal safety band.
    box(0, 23.38, deck, 12.38, 0.16, 11.64 - deck, frame)
    for i in range(8):
        x = (i - 3.5) * 1.53
        box(x, 23.56, deck + 2.56, 1.505, 0.085, 4.7, glazing)
        if 2 <= i < 6:
            for s in (-1, 1):
                u = x + s * 0.38
                box(u, 23.62, deck + 0.04, 0.732, 0.095, 2.49, doors)
                box(u, 23.675, deck + 0.04, 0.72, 0.015, 0.18, steel)
                box(u + s * 0.37, 23.68, deck, 0.061, 0.08, 2.55, frame)
                bar(
                    (x + s * 0.104, 23.79, deck + 0.54),
                    (x + s * 0.104, 23.79, deck + 1.87),
                    0.048,
                )
                for dz in (0.62, 1.78):
                    bar(
                        (x + s * 0.104, 23.66, deck + dz),
                        (x + s * 0.104, 23.8, deck + dz),
                        0.03,
                    )
        else:
            box(x, 23.59, deck + 0.03, 1.502, 0.095, 2.5, glazing)
        box(x, 23.714, deck + 0.92, 1.501, 0.012, 0.076, line)
    for i in range(9):
        box((i - 4) * 1.53, 23.65, deck, 0.067, 0.16, 7.25, frame)
    for z in (deck + 0.03, deck + 2.53, deck + 2.95, deck + 5.61, deck + 6.61):
        box(0, 23.64, z, 12.32, 0.19, 0.093, frame)

    # Curved display hardware only. A temporary event banner isn't permanent signage.
    def screen(j, z, depth=0):
        x = (j / 44 - 0.5) * 15.24
        return pt(x, 30.04 - 0.77 * (x / 7.62) ** 2 + depth, z)

    for i in range(44):
        for a, b, mat in ((7.64, 7.78, frame), (7.78, 9.38, led), (9.38, 9.49, frame)):
            m.face(
                [screen(i, a), screen(i + 1, a), screen(i + 1, b), screen(i, b)], mat
            )
        if i % 4 == 0:
            m.beam(screen(i, 7.78, 0.01), screen(i, 9.38, 0.01), 0.024, frame)
        for z in (7.64, 9.49):
            m.face(
                [
                    screen(i, z),
                    screen(i + 1, z),
                    screen(i + 1, z, -0.49),
                    screen(i, z, -0.49),
                ],
                frame,
            )
        m.face(
            [
                screen(i, 7.64, -0.49),
                screen(i, 9.49, -0.49),
                screen(i + 1, 9.49, -0.49),
                screen(i + 1, 7.64, -0.49),
            ],
            frame,
        )

    # Two flights, with a landing and an inclined name stone between the upper runs.
    for flight, (front, back, width, base) in enumerate(
        ((38.46, 33.98, 18.42, 0.13), (32.98, 28.5, 15.24, 2.23))
    ):
        for i in range(14):
            z = base + (i + 1) * 0.15
            d = front - (i + 0.5) * 0.32
            box(0, d, 0, width, 0.32, z, stone)
            box(0, d + 0.15, z - 0.035, width, 0.04, 0.026, plaque)
        for side in (-1, 1):
            for u in (side * (width / 2 - 0.29), side * 6.33):
                bar((u, front, base + 1.1), (u, back, base + 3.2), 0.059)
                for i in range(15):
                    d = front - i * 0.32
                    z = base + i * 0.15
                    bar((u, d, z - 0.06), (u, d, z + 1.1), 0.034)
                    fx, fy, fz = pt(u, d, z)
                    m.cylinder(fx, fy, fz - 0.01, 0.055, 0.028, steel, 8)
                if not flight:
                    end_u = side * min(abs(u), 7.33)
                    bar((u, 33.98, 3.33), (end_u, 32.98, 3.33), 0.059)
    box(0, 33.48, 0, 17, 0.999, 2.23, stone)
    coords = [
        (-4.23, STONE_FRONT),
        (4.23, STONE_FRONT),
        (4.23, STONE_BACK),
        (-4.23, STONE_BACK),
    ]
    m.loft(
        [pt(u, d, 2.17) for u, d in coords],
        [
            pt(u, d, z)
            for (u, d), z in zip(coords, [STONE_LOW, STONE_LOW, STONE_TOP, STONE_TOP])
        ],
        plaque,
    )
    for side in (-1, 1):
        bar(
            (side * 4.22, STONE_BACK, STONE_TOP),
            (side * 4.22, STONE_FRONT, STONE_LOW),
            0.115,
            stone,
        )
    # Simplified raised medallion above the school name; no invented rim text.
    relief = material("Entry_Relief", "d3d0c3", 0.59)

    def emblem(u, v):
        f = 0.305 - v / 4.8
        return (
            u,
            STONE_BACK + f * (STONE_FRONT - STONE_BACK),
            STONE_TOP + f * (STONE_LOW - STONE_TOP) + 0.043,
        )

    for i in range(48):
        a, b = radians(i * 7.5), radians((i + 1) * 7.5)
        for r in (0.636, 0.497):
            bar(
                emblem(r * cos(a), r * sin(a)),
                emblem(r * cos(b), r * sin(b)),
                0.043,
                relief,
            )
    for u in (-0.065, 0.22):
        bar(emblem(u, -0.32), emblem(u + 0.03, 0.204), 0.062, relief)
    for i in range(16):
        u = -0.408 + 0.048 * i
        bar(
            emblem(u, 0.23 - 0.92 * (u - 0.04) ** 2),
            emblem(u + 0.048, 0.23 - 0.92 * (u + 0.008) ** 2),
            0.059,
            relief,
        )
    for z in (5.27, 5.39):
        bar((-4.1, 28.46, z), (4.1, 28.46, z), 0.057)
    for i in range(-8, 9):
        u = i * 0.51
        bar((u, 28.46, 4.33), (u, 28.46, 5.39), 0.034)
