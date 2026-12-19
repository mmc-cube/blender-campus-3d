"""Curved student centre: glazed entrance, screened stair and roof terrace."""

from math import cos, pi, radians, sin

from geometry import material
from layout import ellipse


def activity(m, b, r, h, brick, white, glass, alu):

    floors = b.get("floors", 3)
    step = h / floors
    dark = material("Glass_Smoke", "293c48", 0.13, 0.5)
    # Canonical Glass_Clear signature shared across all campus scripts.
    clear = material("Glass_Clear", "5e7b8a", 0.08, 0.12)
    plinth = material("Entry_Stone", "99958e", 0.64)
    step_stone = material("Entry_Steps", "bbb9b1", 0.76)
    stainless = material("Stainless", "aaafb0", 0.26, 0.78)
    reveal = material("Reveal", "20272b")

    def ring(a, c):
        return ellipse(0, 0, c, c, 64, 0, 85) + ellipse(0, 0, a, a, 64, 85, -85)

    m.prism(ring(0.72 * r + 0.52, r - 0.52), 0, h, dark)
    # Ground-floor granite water-table plinth grounds the curved facade cleanly at z = 0.
    m.prism(ring(0.72 * r + 0.12, r + 0.12), 0, 0.38, plinth)
    for i in range(floors):
        z = step * i
        m.prism(ring(0.72 * r - 0.64, r + 0.64), z, 0.41, white)
        for side in (-1, 1):
            radius = r if side == 1 else r * 0.72
            for j in range(68):
                degrees = (j + 0.5) * 85 / 68
                a = radians(degrees)

                def item(
                    offset,
                    depth,
                    width,
                    base,
                    height,
                    mat,
                    a=a,
                    z=z,
                    degrees=degrees,
                    side=side,
                    radius=radius,
                ):
                    u = radius + offset * side
                    m.box(
                        u * cos(a),
                        u * sin(a),
                        z + base,
                        depth,
                        width,
                        height,
                        mat,
                        degrees,
                    )

                item(
                    -0.41,
                    0.08,
                    radius * 0.0216,
                    0.41,
                    step - 0.48,
                    (glass, clear, dark)[(i + j // 2) % 3],
                )
                item(-0.32, 0.12, 0.067, 0.41, step - 0.42, alu)
                item(-0.298, 0.182, radius * 0.022, step * 0.74, 0.111, alu)
                item(-0.298, 0.182, radius * 0.022, step * 0.23, 0.111, alu)
                if j % 5 in (0, 1) and not (12 < j < 31 and i < 2):
                    item(-0.11, 0.84, radius * 0.022, 0.41, step - 0.4, brick)
                    for k in range(1, 6):
                        item(0.316, 0.021, radius * 0.022, k * step / 6, 0.03, alu)
                if not j % 5:
                    item(0.27, 0.45, 0.19, 0, step, white)
        for t in (0, 85):
            a = radians(t)
            m.box(
                0.86 * r * cos(a), 0.86 * r * sin(a), z, 0.28 * r, 0.57, step, white, t
            )
            for k in range(3):
                u = (0.76 + 0.049 * k) * r
                m.box(
                    u * cos(a), u * sin(a), z + 0.63, 1.31, 0.7, step - 1.07, glass, t
                )
                m.box(
                    u * cos(a), u * sin(a), z + step * 0.68, 1.33, 0.76, 0.085, alu, t
                )
    m.prism(ring(r * 0.72 - 0.54, r + 0.56), h, 0.65, white)
    m.prism(ring(r * 0.72 + 0.44, r - 0.45), h + 0.65, 0.08, alu)
    # Deep entrance portico, curved granite entry steps, column plinths & door pulls.
    for j in range(9):
        t = 21 + j * 2.18
        a = radians(t)
        u = 0.72 * r - 0.12
        # Two-step curved granite threshold seated solidly at z = 0.
        m.box((u - 1.35) * cos(a), (u - 1.35) * sin(a), 0.0, 2.75, 1.56, 0.19, step_stone, t)
        m.box((u - 0.78) * cos(a), (u - 0.78) * sin(a), 0.19, 1.62, 1.56, 0.20, step_stone, t)
        m.box(u * cos(a), u * sin(a), 0.39, 0.21, 1.42, 3.13, clear, t)
        m.box((u - 0.19) * cos(a), (u - 0.19) * sin(a), 0.39, 0.21, 0.099, 3.14, alu, t)
        if j in (3, 4, 5):
            m.box(
                (u - 0.30) * cos(a),
                (u - 0.30) * sin(a),
                1.18,
                0.055,
                0.045,
                0.72,
                stainless,
                t,
            )
        m.box((u - 1.62) * cos(a), (u - 1.62) * sin(a), 3.54, 3.7, 1.55, 0.22, white, t)
        m.box((u - 1.62) * cos(a), (u - 1.62) * sin(a), 3.76, 3.74, 1.56, 0.05, alu, t)
        if j % 4 == 0:
            m.box(
                (u - 2.91) * cos(a), (u - 2.91) * sin(a), 0, 0.48, 0.41, 3.54, white, t
            )
            m.box(
                (u - 2.91) * cos(a), (u - 2.91) * sin(a), 0, 0.56, 0.49, 0.36, plinth, t
            )
    # Glazed cylindrical stair with independent vertical fins.
    if "stair_drum" in b:
        stair(m, b["stair_drum"], floors, step, h, brick, dark, white, alu, plinth)
    for k in range(6):
        t = radians(12 + k * 10)
        m.box(
            0.83 * r * cos(t),
            0.83 * r * sin(t),
            h + 0.69,
            3.5,
            1.27,
            0.69,
            white,
            12 + k * 10,
        )
        m.box(
            0.83 * r * cos(t),
            0.83 * r * sin(t),
            h + 1.38,
            3.66,
            1.32,
            0.108,
            alu,
            12 + k * 10,
        )
    if "sign_mount" in b:
        x, y, z, angle, width = b["sign_mount"]
        # Slim dark architectural bracing keeps the skyline lettering clean.
        m.box(x, y, h + 1.013, width, 0.068, 0.065, reveal, angle)
        for i in range(-4, 5):
            u = i * width / 8
            m.box(
                x + u * cos(radians(angle)),
                y + u * sin(radians(angle)),
                h + 0.63,
                0.052,
                0.056,
                z - h - 0.30,
                reveal,
                angle,
            )


def stair(m, drum, floors, step, h, brick, dark, white, alu, plinth):
    cx, cy, radius = drum
    m.cylinder(cx, cy, 0, radius, h + 0.82, dark, 84)
    m.cylinder(cx, cy, 0, radius + 0.42, 0.36, plinth, 84)
    for i in range(floors + 1):
        m.cylinder(cx, cy, i * step, radius + 0.26, 0.69, brick, 84)
        m.cylinder(cx, cy, i * step + 0.69, radius + 0.32, 0.11, alu, 84)
        if i < floors:
            m.cylinder(cx, cy, (i + 0.68) * step, radius + 0.14, 0.09, alu, 84)
    for j in range(84):
        a = j * 2 * pi / 84
        m.box(
            cx + (radius + 0.32) * cos(a),
            cy + (radius + 0.32) * sin(a),
            0.19,
            0.59,
            0.148,
            h + 0.58,
            brick,
            360 * j / 84,
        )
    m.cylinder(cx, cy, h + 0.8, radius + 0.67, 0.32, white, 84)
    m.cylinder(cx, cy, h + 1.12, radius + 0.70, 0.06, alu, 84)
