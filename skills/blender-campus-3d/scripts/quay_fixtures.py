"""Small silhouettes on the Minghu steps. Positions estimated from the three views."""

from math import cos, dist, hypot, radians, sin, tau

from geometry import material
from street_detail import bench, oval


def poles(m, quay, radial, level):
    """XYJG1 and DSC_1860: a shallow disc and a separate forked fitting.

    Only the disc has a diffuser. The function of the second fitting is unclear.
    """
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    pale = material("Quay_Fitting", "d6d8d4", 0.32, 0.45)
    dark = material("Reveal", "20272b")
    lamp = material("Lamp", "ffedba")
    points = []
    for disc, fork, k in quay.get("pole_pairs", []):
        base = bed_level(quay, level, k)
        for angle in (disc, fork):
            x, y = radial(angle, k)
            points.append((x, y))
            # Bolted circular base flange seated flush on the terrace bed.
            m.cylinder(x, y, base, 0.19, 0.036, steel, 14)
            m.cylinder(x, y, base + 0.036, 0.145, 0.065, steel, 14, 0.106)
            m.cylinder(x, y, base + 0.101, 0.104, 0.44, pale, 12, 0.067)
            top = level + 3.26
            m.cylinder(x, y, base + 0.54, 0.067, top - base - 0.54, pale, 12, 0.044)
            if angle == disc:
                m.cylinder(x, y, top - 0.04, 0.068, 0.045, steel, 12)
                m.cylinder(x, y, top, 0.088, 0.115, lamp, 18, 0.32)
                m.cylinder(x, y, top + 0.115, 0.38, 0.048, steel, 22)
                m.cylinder(x, y, top + 0.163, 0.37, 0.065, pale, 22, 0.12)
                m.cylinder(x, y, top + 0.228, 0.12, 0.025, dark, 14, 0.05)
            else:
                m.cylinder(x, y, top, 0.052, 0.22, steel, 12)
                for side in (-1, 1):
                    dx = -side * 0.275 * sin(radians(angle))
                    dy = side * 0.275 * cos(radians(angle))
                    m.beam((x, y, top + 0.02), (x + dx, y + dy, top + 0.14), 0.048, pale)
                    m.box(x + dx, y + dy, top + 0.13, 0.21, 0.128, 0.106, pale, angle)
                    # Compact dark optical lens face on the twin housing head.
                    fx = x + dx + 0.092 * cos(radians(angle))
                    fy = y + dy + 0.092 * sin(radians(angle))
                    m.box(fx, fy, top + 0.145, 0.036, 0.095, 0.072, dark, angle)
    return points


def bed_level(quay, level, k):
    # XYJG1: foliage descends below the landing and the exposed stone toe
    # is lower than the adjacent handrail. Shelf depths are estimates.
    step = 0 if k < 0.435 else 1 if k < 0.449 else 2
    return level + 0.26 - 0.34 * step * quay["drop"]


def beds(m, quay, banks, radial, arc, level, shrubs, detail):
    granite = material("Quay_Granite", "dedad1")
    coping = material("Plaza_Stone", "d9cbb8")
    soil = material("Plant_405924", "405924", 0.87)
    base = level - quay["drop"]
    fittings = poles(m, quay, radial, level) if detail else []

    def plant(angle, k, radius, height, color):
        u, v = radial(angle, k)
        if any(dist((u, v), p) < radius + 0.08 for p in fittings):
            return
        center = (u, v, bed_level(quay, level, k) + height * 0.57)
        sizes = (radius, radius, height)
        # Linked sprays break up the silhouette in Cycles; only the simple
        # core enters the offline viewer.
        shrubs.append((center, sizes, color))
        mat = material("Plant_" + color, color, 0.87)
        oval(m, *center, *sizes, mat, 10, 0.07)

    for a, b in banks:
        for inner, outer in ((0.412, 0.435), (0.435, 0.449), (0.449, 0.46)):
            top = bed_level(quay, level, inner)
            m.prism(
                arc(a, b, outer) + arc(b, a, inner), base, top - base - 0.14, granite
            )
            if detail:
                m.prism(
                    arc(a, b, outer - 0.001) + arc(b, a, inner + 0.001),
                    top - 0.14,
                    0.14,
                    soil,
                )
                # Projecting granite coping cap along each stepped planter lip.
                m.line(
                    arc(a, b, outer - 0.0007),
                    0.18,
                    top + 0.045,
                    coping,
                    base=top - 0.055,
                )
        if not detail:
            continue
        for i in range(b - a):
            angle = a + i + 0.5
            for k in (0.431, 0.442, 0.454):
                h = 0.30 + 0.08 * cos(angle * 4 + k * 90)
                color = (
                    ("998326" if i % 3 else "a67b23")
                    if k == 0.454
                    else ("536414" if i % 2 else "405924")
                )
                plant(angle, k, 0.62 + 0.06 * sin(angle), h, color)
            if i % 3 == 1 and i < b - a - 1:
                r = 1.06 + 0.20 * cos(angle)
                plant(
                    angle,
                    0.423 + 0.003 * sin(i),
                    r,
                    0.82 * r,
                    "405924" if i % 2 else "536414",
                )
    if detail:
        # Two verified lakeside benches on the lower quay promenade in front of
        # the planted beds (visible in DSC_1860), clear of all step flights.
        for angle in (-22.0, 11.0):
            bx, by = radial(angle, 0.469)
            bench(m, bx, by, base, angle + 90)


def rail_ring(m, a, b, x, y, level):
    """Red loops with white retro-reflective bands on the rail in DSC_1860."""
    red = material("Quay_Ring", "c83936", 0.51)
    band = material("Quay_Ring_Band", "eceee9", 0.35)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    tx, ty = dx / length, dy / length

    def local(u, out, h):
        return x + tx * u + ty * out, y + ty * u - tx * out, level + h

    # A single continuous tube with four crisp reflective bands. A short bracket
    # clips over the rail; there is no obstacle projecting into the lower walk.
    verts = []
    red_faces, band_faces = [], []
    for i in range(28):
        theta = i * tau / 28
        is_band = i % 7 == 3
        for j in range(8):
            phi = j * tau / 8
            r = 0.333 + 0.066 * cos(phi)
            verts.append(
                local(r * cos(theta), 0.159 + 0.066 * sin(phi), 0.539 + r * sin(theta))
            )
            u, v = i * 8, ((i + 1) % 28) * 8
            k = (j + 1) % 8
            (band_faces if is_band else red_faces).append((u + j, v + j, v + k, u + k))
    m.add(verts, red_faces, red)
    m.add(verts, band_faces, band)
    for side in (-0.084, 0.084):
        m.beam(local(side, 0, 0.96), local(side, 0.16, 0.96), 0.045, steel)
        m.beam(local(side, 0.16, 0.96), local(side, 0.16, 0.889), 0.045, steel)
    m.beam(local(-0.10, 0.16, 0.90), local(0.10, 0.16, 0.90), 0.042, steel)
