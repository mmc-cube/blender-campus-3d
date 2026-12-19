"""Estimated fit-out of the two existing south gate volumes, not photo evidence."""

from geometry import material


def officer(m, x, y, brass):
    """Anonymous figure facing the street (-Y), hands resting on the counter."""
    navy = material("Gate_Officer", "233953", 0.82)
    black = material("Gate_Officer_Trim", "101926", 0.42)
    skin = material("Gate_Officer_Mannequin", "dca77e", 0.85)
    for s in (-1, 1):
        leg = x + s * 0.1
        m.box(leg, y - 0.045, 0.16, 0.14, 0.27, 0.09, black)
        m.cylinder(leg, y, 0.23, 0.076, 0.84, navy, 10, top=0.099)
        shoulder = (x + s * 0.218, y, 1.57)
        elbow = (x + s * 0.267, y - 0.045, 1.24)
        wrist = (x + s * 0.19, y - 0.35, 1.17)
        m.beam(shoulder, elbow, 0.139, navy)
        m.beam(elbow, wrist, 0.122, navy)
        m.box(wrist[0], y - 0.404, 1.075, 0.1, 0.15, 0.11, skin)
        m.box(x + s * 0.158, y, 1.592, 0.128, 0.072, 0.019, brass)

    def ring(w, z):
        return [
            (x + i * w, y + j * 0.13, z)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    m.loft(ring(0.17, 1.01), ring(0.225, 1.6), navy)
    m.box(x, y, 1.065, 0.36, 0.273, 0.051, black)
    m.box(x + 0.11, y - 0.135, 1.453, 0.079, 0.012, 0.029, brass)
    m.cylinder(x, y, 1.58, 0.068, 0.103, skin, 14)
    m.cylinder(x, y - 0.012, 1.657, 0.088, 0.185, skin, 16, top=0.112)
    # Peaked cap with a projecting visor and contrasting band.
    # Low-poly, unidentifiable scale figure. Small details keep the cap, collar
    # and sleeves legible against the shaded room without a billboard portrait.
    for s in (-1, 1):
        m.cylinder(x + s * 0.105, y - 0.012, 1.718, 0.018, 0.052, skin, 10)
        m.beam(
            (x + s * 0.102, y - 0.123, 1.59),
            (x + s * 0.036, y - 0.154, 1.51),
            0.034,
            black,
        )
        m.beam(
            (x + s * 0.19, y - 0.35, 1.17), (x + s * 0.19, y - 0.39, 1.14), 0.11, black
        )
    m.box(x, y - 0.143, 1.14, 0.022, 0.012, 0.39, black)
    m.cylinder(x, y, 1.824, 0.124, 0.048, black, 18)
    m.cylinder(x, y - 0.098, 1.826, 0.108, 0.016, black, 18)
    m.cylinder(x, y, 1.858, 0.126, 0.014, brass, 18)
    m.cylinder(x, y, 1.872, 0.126, 0.064, navy, 18, top=0.152)


def guardhouse(m, part, height, detail, stone, metal, dark, brass):
    x, y, w, d = part
    inward = 1 if x < 0 else -1
    front = y - d / 2
    ceiling = height - 0.34
    bay = 1.5
    pier = (w - 9 * bay) / 2
    # Floor, rear wall, and real cutouts even in massing mode.
    m.box(x, y, 0, w, d, 0.16, stone)
    m.box(x, y + d / 2 - 0.1, 0.16, w, 0.2, ceiling - 0.16, stone)
    for s in (-1, 1):
        m.box(
            x + s * (w - pier) / 2, front + 0.1, 0.16, pier, 0.2, ceiling - 0.16, stone
        )
    m.box(x, front + 0.1, 0.16, 9 * bay, 0.2, 0.82, stone)
    m.box(x, front + 0.1, 2.84, 9 * bay, 0.2, ceiling - 2.84, stone)
    side = x + inward * (w / 2 - 0.1)
    m.box(2 * x - side, y, 0.16, 0.2, d - 0.4, ceiling - 0.16, stone)
    jamb = (d - 0.4 - 1.8) / 2
    for s in (-1, 1):
        m.box(side, y + s * (0.9 + jamb / 2), 0.16, 0.2, jamb, ceiling - 0.16, stone)
    m.box(side, y, 2.71, 0.2, 1.8, ceiling - 2.71, stone)
    m.box(x, y, ceiling, w + 0.46, d + 0.46, 0.34, metal)
    if not detail:
        m.box(x, front + 0.44, 0.16, 3.1, 0.44, 0.915, dark)
        officer(m, x, front + 0.9, brass)
        return

    m.box(x, y, ceiling - 0.05, w + 0.38, d + 0.38, 0.05, dark)
    m.box(x, y, ceiling + 0.34, w + 0.52, d + 0.52, 0.045, dark)
    m.box(x, y, 0, w + 0.06, d + 0.06, 0.16, dark)
    backing = material("Guard_Interior", "e4d9c4", 0.78)
    m.box(x, y + 1.1, 0.16, w - 0.42, 0.1, ceiling - 0.16, backing)
    # Soft warm interior light strip prevents the open service hatch from reading
    # as an unlit black void in close-ups while keeping low-key daylight realism.
    lamp = material("Guard_Ceiling_Light", "fff0d2", 0.3)
    if lamp.node_tree:
        shader = next(n for n in lamp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Emission Color"].default_value = lamp.diffuse_color
        shader.inputs["Emission Strength"].default_value = 2.4
    m.box(x, front + 0.95, ceiling - 0.07, 2.2, 0.24, 0.03, lamp)
    m.box(x, front - 0.02, 0.16, w, 0.14, 0.16, dark)
    m.box(x, front - 0.09, 2.94, 9 * bay + 0.25, 0.53, 0.088, metal)
    m.box(x, front - 0.1, 3.028, 9 * bay + 0.25, 0.54, 0.038, stone)
    m.box(x, front - 0.06, 2.905, 9 * bay + 0.18, 0.44, 0.035, dark)
    for s in (-1, 1):
        m.box(
            x + s * (w / 2 - 0.14),
            front - 0.025,
            0.32,
            0.08,
            0.076,
            ceiling - 0.32,
            metal,
        )
    m.box(x, front + 0.08, 0.98, 9 * bay + 0.18, 0.41, 0.065, stone)
    name = "Gate_Guard_Window" if x < 0 else "Gate_Guard_Window_East"
    glass = material(name, "456475", 0.18, 0.4)
    for i in range(-4, 5):
        u = x + i * bay
        # Leave the service hatch physically open below the transom.
        if i:
            m.box(u, front + 0.1, 1.045, bay, 0.035, 1.3, glass)
        transom = glass
        if not i:
            transom = material(
                "Gate_Service_Transom" + ("_East" if x > 0 else ""),
                "395363",
                0.23,
                0.39,
            )
        m.box(u, front + 0.1, 2.345, bay, 0.035, 0.495, transom)
        if i:
            m.box(u, front + 0.063, 1.045, 0.036, 0.05, 1.288, metal)
            m.box(u, front + 0.053, 1.93, bay, 0.067, 0.042, metal)
            m.box(u - 0.056, front + 0.025, 1.25, 0.035, 0.065, 0.18, metal)
    for i in range(10):
        m.box(x + (i - 4.5) * bay, front + 0.1, 1.045, 0.068, 0.15, 1.795, metal)
    for z in (1.045, 2.315, 2.78):
        m.box(x, front + 0.1, z, 9 * bay, 0.16, 0.06, metal)

    # Recessed sliding door on the passage side, one leaf open.
    for s in (-1, 1):
        m.box(side, y + s * 0.86, 0.16, 0.22, 0.08, 2.55, metal)
    m.box(side, y, 2.62, 0.22, 1.64, 0.09, metal)
    m.box(side, y + 0.41, 0.16, 0.08, 0.82, 2.46, dark)
    m.box(side + inward * 0.06, y + 0.09, 1.04, 0.05, 0.04, 0.39, metal)
    m.box(x, front + 0.44, 0.16, 3.1, 0.4, 0.88, dark)
    m.box(x, front + 0.44, 1.04, 3.2, 0.52, 0.07, stone)
    for k in (-1, 1):
        m.box(x + k * 0.74, front + 0.08, 1.06, 0.092, 0.29, 1.28, metal)
    m.box(x, front - 0.11, 1.017, 2.04, 0.52, 0.063, dark)
    m.box(x, front - 0.134, 1.08, 2.12, 0.54, 0.033, stone)
    officer(m, x, front + 0.9, brass)
