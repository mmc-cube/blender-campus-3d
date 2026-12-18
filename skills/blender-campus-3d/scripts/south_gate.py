"""Wuxi, Xishan Avenue entrance. Estimate from the school map and Campus Impressions.
The two small gatehouse footprints are distinct from the monument. No arch across the roads.
"""

from geometry import material
from street_detail import border


def pillar(m, x, y, stone, metal):
    light = material("Gate_Lens", "ffe6a6", 0.33, 0.04)
    m.box(x, y, 0.14, 0.91, 0.91, 1.16, stone)
    m.box(x, y, 1.28, 0.735, 0.735, 4.59, metal)
    for side in (-1, 1):
        m.box(x, y + side * 0.373, 2.37, 0.29, 0.024, 2.42, light)
        m.box(x + side * 0.373, y, 2.37, 0.024, 0.29, 2.42, light)
        for u in (-0.34, -0.239, 0.239, 0.34):
            m.box(x + u, y + side * 0.377, 1.3, 0.045, 0.069, 4.57, stone)
            m.box(x + side * 0.377, y + u, 1.3, 0.069, 0.045, 4.57, stone)
    for z, r in [(1.27, 0.423), (5.78, 0.44), (6.37, 0.82)]:
        m.box(x, y, z, r * 2, r * 2, 0.08, metal)

    def square(r, z):
        return [
            (x + a * r, y + b * r, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    m.loft(square(0.43, 5.86), square(0.804, 6.37), stone)
    m.box(x, y, 6.45, 1.84, 1.84, 0.073, stone)


def barrier(m, s, start, end, metal, dark):
    # Runs on the footway behind the sign. The lights stand in front, not at its ends.
    y = 2.42
    n = max(1, round((end - start) / 0.335))
    for i in range(n + 1):
        u = start + i * (end - start) / n
        m.box(s * u, y, 0.223, 0.052, 0.085, 1.331, metal)
        if i % 4 == 0:
            m.box(s * u, y, 0.212, 0.085, 0.22, 1.414, dark)
            m.box(s * u, y, 0.152, 0.128, 0.42, 0.114, metal)
        if i:
            v = u - (end - start) / n
            for z0, z1 in ((0.292, 1.411), (1.411, 0.292)):
                m.beam((s * v, y + 0.083, z0), (s * u, y + 0.083, z1), 0.024, metal)
    for z in (0.34, 1.402):
        m.box(s * (start + end) / 2, y, z, end - start, 0.085, 0.044, metal)


def model(m, b, detail):
    w, d = b["stone_wh"]
    h = b["height"]
    granite = material("Gate_Monument", "eed4bf", 0.79)
    stone = material("Limestone", "e1dfd8", 0.57)
    metal = material("Gate_Aluminium", "9b9e9b", 0.33, 0.69)
    dark = material("Gate_Plinth", "373229", 0.32, 0.26)
    brass = material("Gate_Screen", "a78242", 0.34, 0.52)
    glass = material("Glass_Smoke", "293c48", 0.13, 0.5)
    m.box(0, 0, 0, w + 1.63, d + 1.67, 0.39, dark)
    m.box(0, 0, 0.39, w + 0.07, d + 0.16, 0.27, dark)
    # Granite has a shallow bevel and a centre joint, not a thick metal surround.
    hw = w / 2
    profile = [
        (-hw, 0.66),
        (hw, 0.66),
        (hw, h - 0.22),
        (hw - 0.14, h),
        (-hw + 0.14, h),
        (-hw, h - 0.22),
    ]
    m.loft(
        [(x, d / 2, z) for x, z in profile],
        [(x, -d / 2, z) for x, z in profile],
        granite,
    )
    for x, y, width, depth in b["parts"][1:]:
        # Low side volumes from the map. No assumptions about rooms or signage.
        m.box(x, y, 0, width, depth, h - 0.34, stone)
        m.box(x, y, h - 0.34, width + 0.46, depth + 0.46, 0.34, metal)
        if detail:
            # A simple glazed opening on the inward face, not an inferred interior.
            jamb = x - (width / 2 + 0.058) * (1 if x > 0 else -1)
            m.box(jamb, y, 0.16, 0.072, 1.81, 2.55, glass)
            for u in (-0.89, 0, 0.89):
                m.box(jamb, y + u, 0.16, 0.14, 0.063, 2.55, metal)
            for s in (-1, 1):
                m.box(
                    x + s * (width / 2 + 0.021),
                    y,
                    1.06,
                    0.05,
                    depth * 0.82,
                    1.78,
                    glass,
                )
                m.box(
                    x,
                    y + s * (depth / 2 + 0.022),
                    1.06,
                    width * 0.85,
                    0.05,
                    1.78,
                    glass,
                )
                for i in range(-5, 6):
                    m.box(
                        x + i * width * 0.078,
                        y + s * (depth / 2 + 0.078),
                        1.06,
                        0.072,
                        0.103,
                        1.8,
                        metal,
                    )
                for i in range(-2, 3):
                    m.box(
                        x + s * (width / 2 + 0.075),
                        y + i * depth * 0.17,
                        1.06,
                        0.103,
                        0.075,
                        1.8,
                        metal,
                    )
    if not detail:
        for s in (-1, 1):
            m.box(s * 20.61, -4.18, 0.17, 0.82, 0.82, 6.3, stone)
        return
    for x in (-hw * 0.5, 0, hw * 0.5):
        m.box(x, -d / 2 - 0.004, 0.66, 0.014, 0.014, h - 0.67, metal)
    m.box(0, -d / 2 - 0.006, 1.008, w, 0.014, 0.019, metal)
    for k in range(-3, 4):
        m.box(k * 3.02, -d / 2 - 0.45, 0.384, 0.104, 0.074, 0.095, metal)
    for s in (-1, 1):
        pillar(m, s * 20.61, -4.18, stone, metal)
        # Retracted for circulation; the school photo shows the closed state.
        barrier(m, s, hw - 0.07, 24.58, metal, dark)
        barrier(m, s, 27.78, 28.12, metal, dark)
        # Short fixed housings are next to the retractable screen, inside the kerb.
        u = 29.32 * s
        m.box(u, 2.41, 0.137, 2.37, 2.9, 1.81, stone)
        m.box(u, 2.41, 1.947, 2.65, 3.1, 0.126, metal)
        for k in range(-4, 5):
            m.box(u + k * 0.166, 0.919, 0.271, 0.091, 0.118, 1.51, brass)


def forecourt(m, x, y, z, shrubs):
    """Cross-set paving south of the striped promenade, cut back at both kerbs."""
    pale = material("Gate_Tiles", "d1c5b0", 0.76)
    trim = material("Gate_Trim", "afa696", 0.78)
    grass = material("Lawn_Axis", "8bae52")
    m.box(x, y + 12.55, z + 0.014, 41.5, 8.71, 0.053, grass)
    # Cleared, continuous granite apron. All marking ends before the two roads.
    for i in range(-15, 16):
        m.box(x + i * 2.04, y + 4.28, z + 0.019, 0.511, 7.81, 0.014, trim)
        for s in (-1, 1):
            m.box(x + i * 2.04 + s * 0.51, y + 4.28, z + 0.02, 0.49, 7.81, 0.014, pale)
    for i in range(-5, 6):
        m.box(x, y + 4.28 + i * 0.75, z + 0.027, 62.5, 0.014, 0.012, trim)
    for s in (-1, 1):
        border(m, shrubs, x + s * 22.92, y + 12.53, z + 0.019, 7.22, 90)
        border(m, shrubs, x + s * 29.23, y + 11.49, z + 0.019, 3.73, 90, 1)
        for i in range(4):
            m.box(
                x + s * (42.75 + i * 2.12),
                y - 1.04,
                z + 0.024,
                0.525,
                30.34,
                0.021,
                trim,
            )
        # Diagonal planted edge of the side courts, visible in plan.
        for step in range(3):
            u = 59.2 + step * 2.47
            m.line(
                [(x + s * (u - 5), y + 7.94), (x + s * (u + 9.52), y - 11.84)],
                1.89,
                z + 0.045,
                grass,
            )
    depth, width = 16.38, 62.85
    m.box(
        x,
        y - depth / 2,
        z + 0.014,
        width,
        depth,
        0.019,
        material("Gate_Setts", "807c6a", 0.86),
    )
    for s in (-1, 1):
        for i in range(-19, 20):
            # Intersect x = c + s*t with the paving rectangle, stopping at the curb.
            c = i * 3.55
            a = max(0, -width / 2 - c)
            b = min(depth, width / 2 - c)
            if b - a < 0.1:
                continue
            m.line(
                [(x + s * (c + a), y - a), (x + s * (c + b), y - b)],
                0.158,
                z + 0.042 + s * 0.003,
                pale,
            )
