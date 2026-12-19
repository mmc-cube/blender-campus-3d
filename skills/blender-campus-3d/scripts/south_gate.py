"""Wuxi, Xishan Avenue entrance. Estimate from the school map and Campus Impressions.
The two small gatehouse footprints are distinct from the monument. No arch across the roads.
"""

from geometry import material
from guardhouse import guardhouse
from street_detail import border


def pillar(m, x, y, stone, metal, brass=None):
    light = material("Gate_Lens", "ffe6a6", 0.33, 0.04)
    m.box(x, y, 0.06, 1.04, 1.04, 0.08, metal)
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
    if brass is not None:
        m.box(x, y, 5.71, 0.84, 0.84, 0.05, brass)

    def square(r, z):
        return [
            (x + a * r, y + b * r, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    m.loft(square(0.43, 5.86), square(0.804, 6.37), stone)
    m.box(x, y, 6.45, 1.84, 1.84, 0.073, stone)
    m.box(x, y, 6.523, 1.72, 1.72, 0.032, metal)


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


def monument(m, w, d, h, granite, detail):
    # south-front.png: a narrow highlight on the black ledge, not a row of studs.
    base = material("South_Polished_Base", "131012", 0.32)

    def ledge(width, depth, bottom, top, bevel):
        a, b = width / 2, depth / 2
        profile = [
            (-b, bottom),
            (b, bottom),
            (b, top),
            (-b + bevel, top),
            (-b, top - bevel),
        ]
        m.loft(
            [(-a, y, z) for y, z in profile],
            [(a, y, z) for y, z in profile],
            base,
        )

    ledge(w + 1.63, d + 1.67, 0, 0.39, 0.02)
    ledge(w + 0.07, d + 0.16, 0.39, 0.66, 0.018)

    # One subtle center joint between the inner characters. The low horizontal
    # reveal sits ~10 px above the foot of a 116 px face; outer ends taper
    # smoothly inward from base to top (south.png) while preserving 21.6 m base.
    front = -d / 2
    sill = 0.66 + (h - 0.66) * 0.086
    hw = w / 2
    spans = [(-hw, hw)]
    if detail:
        spans = [(-hw, -0.006), (0.006, hw)]
        joint = material("South_Stone_Joint", "8d7b70", 0.84)
        m.box(0, 0.008, 0.66, 0.012, d - 0.016, h - 0.66, joint)

    def course(left, right, z, inset=0):
        frac = max(0.0, (z - 0.66) / max(0.01, h - 0.66))
        taper = 0.14 * frac + (0.03 if z == h else 0.0)
        if left == -hw:
            left += taper
        if right == hw:
            right -= taper
        front_inset = inset + (0.022 if z == h else 0.0)
        return [
            (left, front + front_inset, z),
            (right, front + front_inset, z),
            (right, -front, z),
            (left, -front, z),
        ]

    for left, right in spans:
        rings = [course(left, right, 0.66)]
        if detail:
            rings.extend(
                [
                    course(left, right, sill - 0.009),
                    course(left, right, sill, 0.012),
                    course(left, right, sill + 0.009),
                ]
            )
        rings.extend([course(left, right, h - 0.04), course(left, right, h)])
        vertices = [point for ring in rings for point in ring]
        faces = [(3, 2, 1, 0), tuple(range(len(vertices) - 4, len(vertices)))]
        for start in range(0, len(vertices) - 4, 4):
            for i in range(4):
                p, q = start + i, start + (i + 1) % 4
                faces.append((p, q, q + 4, p + 4))
        m.add(vertices, faces, granite)


def model(m, b, detail):
    w, d = b["stone_wh"]
    h = b["height"]
    # Keep a plain PBR colour in the GLB; the master adds fine, non-tiled grain.
    granite = material("Gate_Monument", "d6b9aa", 0.72)
    stone = material("South_Limestone", "e1dfd8", 0.57)
    metal = material("Gate_Aluminium", "9b9e9b", 0.33, 0.69)
    dark = material("Gate_Plinth", "373229", 0.32, 0.26)
    brass = material("Gate_Screen", "a78242", 0.34, 0.52)
    hw = w / 2
    monument(m, w, d, b.get("stone_top", h), granite, detail)
    for part in b["parts"][1:]:
        guardhouse(m, part, h, detail, stone, metal, dark, brass)
    if not detail:
        for s in (-1, 1):
            m.box(s * 20.61, -4.18, 0.17, 0.82, 0.82, 6.3, stone)
        return
    for s in (-1, 1):
        pillar(m, s * 20.61, -4.18, stone, metal, brass)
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
    m.box(x, y + 12.55, z, 41.5, 8.71, 0.067, grass)
    # A shallow planted verge rises to the front of the plinth behind a crisp
    # granite kerb (uses Lawn_Axis for frozen axes.py SouthFit compatibility).
    # Leave the adjacent gate passages at grade.
    profile = [(8.19, 0), (10.84, 0), (10.84, 0.261), (8.19, 0.145)]
    m.loft(
        [(x - 12.4, y + v, z + h) for v, h in profile],
        [(x + 12.4, y + v, z + h) for v, h in profile],
        grass,
    )
    m.box(x, y + 8.13, z, 24.92, 0.12, 0.145, trim)
    # Cleared, continuous granite apron. All marking ends before the two roads.
    for i in range(-15, 16):
        m.box(x + i * 2.04, y + 4.28, z + 0.019, 0.511, 7.81, 0.014, trim)
        for s in (-1, 1):
            m.box(x + i * 2.04 + s * 0.51, y + 4.28, z + 0.02, 0.49, 7.81, 0.014, pale)
    for i in range(-5, 6):
        m.box(x, y + 4.28 + i * 0.75, z + 0.027, 62.5, 0.014, 0.012, trim)
    for s in (-1, 1):
        border(m, shrubs, x + s * 22.92, y + 12.53, z, 7.22, 90)
        border(m, shrubs, x + s * 29.23, y + 11.49, z, 3.73, 90, 1)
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
        # Leave paved landings in front of the service windows. The old strips
        # were floating faces extending over the sloping edge of the forecourt.
        edge = [(57.8, 3.0), (62.0, 3.0), (74.3, -12.0), (70.1, -12.0)]
        ring = [(x + s * u, y + v) for u, v in edge]
        m.prism(ring, 0, z + 0.046, grass)
        m.line(ring, 0.18, z + 0.051, trim, True)
    y += 1.26
    depth, width = 17.64, 62.85
    m.box(
        x,
        y - depth / 2,
        z,
        width,
        depth,
        0.039,
        material("Gate_Setts", "49494a", 0.86),
    )
    amber = material("Gate_Hatching", "f8c52e", 0.71)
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
                amber,
            )
