"""Marked pitches, stadium lanes, covered grandstand and court grids."""

from math import cos, pi, sin

from geometry import material
from layout import ellipse, stadium
from street_detail import pedestrian


def track(m, b):
    rx, ry = (v / 2 for v in b["size_wh"])
    lanes = b.get("lanes", 8)
    lane = min(1.22, rx * 0.24 / lanes)
    edge = lane * lanes + 0.9
    red = material("Track", "bc503c")
    white = material("Field_Lines", "fff7dc")
    turf = material("Turf", "419869")
    stripe = material("Turf_Light", "56ab70")
    m.prism(stadium(rx, ry), 0, 0.22, red)
    for i in range(lanes + 1):
        m.line(stadium(rx, ry, 0.45 + i * lane), 0.105, 0.235, white, True)
    # Track apron and straights extend past the start/finish line. The turf
    # is clipped by the infield, leaving the two red D-zones free for events.
    offset = ry - rx
    for i in range(1, lanes):
        a = i * 2 * pi * lane / (rx - edge + i * lane)
        m.line(
            [
                ((rx - edge + i * lane + u) * cos(a), offset + (rx - edge + i * lane + u) * sin(a))
                for u in (0.44, 1.51)
            ],
            0.116,
            0.252,
            white,
        )
    m.line(stadium(rx, ry, 0.18), 0.29, 0.242, material("Track_Drain", "7e7671"), True)
    m.line(stadium(rx, ry, edge - 0.35), 0.36, 0.242, white, True)
    for s in (-1, 1):
        for j in range(3):
            m.line([(j * 2.5, s * (offset + 14)), (j * 2.5, s * (ry - edge - 2))], 0.106, 0.25, white)
        m.line(ellipse(-12, s * (ry - edge - 11), 1.35, 1.35), 0.16, 0.25, white, True)
        m.box(1.28, s * (ry - edge - 6), 0.226, 3.2, 5, 0.018, material("Sand_Pit", "c9b289"))
    turf_len = (ry - edge) * 0.707
    turf_width = min(rx - edge, ((rx - edge) ** 2 - max(0, turf_len - offset) ** 2) ** 0.5)
    m.box(0, 0, 0.22, 2 * turf_width, 2 * turf_len, 0.03, turf)
    x = turf_width * 0.94
    y = min(x * 1.58, turf_len - 2)
    for i in range(0, 14, 2):
        m.box(0, (i - 6.5) * y / 7, 0.25, 2 * x, y / 7, 0.008, stripe)
    m.line([(-x, -y), (x, -y), (x, y), (-x, y)], 0.22, 0.28, white, True)
    m.line([(-x, 0), (x, 0)], 0.2, 0.28, white)
    m.line(ellipse(0, 0, 0.27 * x, 0.27 * x), 0.19, 0.28, white, True)
    for s in (-1, 1):
        for a, dist in ((0.595, min(16.5 / x, 0.49)), (0.27, min(5.5 / x, 0.17))):
            m.line(
                [(-a * x, s * y), (-a * x, s * (y - dist * x)), (a * x, s * (y - dist * x)), (a * x, s * y)],
                0.18,
                0.28,
                white,
            )
        m.line([(s * (rx - edge), s * (ry - rx)), (s * rx, s * (ry - rx))], 0.23, 0.25, white)
        # Penalty arc, corner arcs, spot and net supports.
        m.line(ellipse(0, s * (y - 11), 9.15, 9.15, 22, -37 * s, -106 * s), 0.15, 0.281, white)
        m.cylinder(0, s * (y - 11), 0.26, 0.22, 0.025, white, 16)
        for a in (-1, 1):
            m.line(ellipse(a * x, s * y, 1.12, 1.12, 8, 90 + 90 * a, 90 * a * s), 0.115, 0.283, white)
        m.beam((-3.66, s * y, 2.7), (3.66, s * y, 2.7), 0.21, white)
        for k in range(19):
            u = k * 0.4 - 3.6
            m.beam((u, s * y, 2.7), (u, s * (y + 2), 0.26), 0.031, white)
        for u in (-3.66, 3.66):
            m.box(u, s * y, 0.25, 0.2, 0.2, 2.45, white)
            m.beam((u, s * y, 2.7), (u, s * (y + 2), 0.26), 0.097, white)
    for k in range(5):
        pedestrian(m, rx - 3.4 - k * 1.16, 0.53 * offset - k * 3, 0.235, 180, 43 + k)


def stand(m, b):
    w, d = b["size_wh"]
    h = b["height"]
    stone = material("Precast", "c9c8bd")
    seats = material("Seats", "2a7395")
    blue = material("Seats_Blue", "185775")
    steel = material("Stainless", "aaafb0", 0.26, 0.78)
    frame = material("Canopy", "f9f7ed", 0.38, 0.15)
    m.box(-w * 0.32, 0, 0, w * 0.33, d, h * 0.42, stone)
    for i in range(14):
        x = w * (0.48 - 0.042 * i)
        level = h * (0.08 + 0.025 * i)
        m.box(x, 0, 0, w * 0.042, d, level, stone)
        for j in range(7):
            y = d * ((j + 0.5) / 7 - 0.5)
            count = max(1, int((d / 7 - 1.7) / 0.56))
            for k in range(count):
                u = y + (k + 0.5 - count / 2) * 0.56
                color = seats if (i + k + j) % 5 else blue
                m.box(x, u, level, 0.55, 0.49, 0.25, color)
                m.box(x - 0.23, u, level + 0.25, 0.105, 0.486, 0.34, color)
            if i == 0:
                for z in (0.49, 0.83):
                    m.box(x + 0.39, y, level + z, 0.064, d / 7 - 1.7, 0.07, steel)
                for a in range(8):
                    m.box(x + 0.39, y + (a - 3.5) * (d / 7 - 1.7) / 7, level, 0.061, 0.061, 0.86, steel)
    for i in range(11):
        y = d * (i / 10 - 0.5)
        m.box(-w * 0.32, y, 0, 0.6, 0.6, h * 0.91, frame)
        m.beam((-w * 0.32, y, h * 0.6), (w * 0.19, y, h * 0.88), 0.43, frame)
        m.beam((-w * 0.32, y, h * 0.89), (w * 0.5, y, h * 0.992), 0.27, frame)
        if i == 10:
            break
        # A ribbed fabric canopy, rising out toward the field.
        for j in range(8):
            x1, x2 = w * (j / 8 - 0.5), w * ((j + 1) / 8 - 0.5)
            z1, z2 = h * (0.87 + 0.32 * (x1 / w + 0.12) ** 2), h * (0.87 + 0.32 * (x2 / w + 0.12) ** 2)
            m.face([(x1, y, z1), (x2, y, z2), (x2, y + d / 10, z2), (x1, y + d / 10, z1)], frame)
            m.beam((x1, y, z1 + 0.04), (x2, y, z2 + 0.04), 0.24, steel)
            if j in (0, 7):
                u, level = (x1, z1) if j == 0 else (x2, z2)
                m.beam((u, y, level), (u, y + d / 10, level), 0.26, frame)
                m.beam((u, y, level - 0.89), (u, y + d / 10, level - 0.89), 0.18, frame)
                for k in range(6):
                    m.beam(
                        (u, y + k * d / 60, level - 0.8 * (k % 2)),
                        (u, y + (k + 1) * d / 60, level - 0.8 * ((k + 1) % 2)),
                        0.116,
                        frame,
                    )


def courts(m, b):
    w, d = b["size_wh"]
    nx, ny = b["grid"]
    kind = b.get("sport", "basket")
    surface = material("Court_Apron", "508c89")
    paint = material("Court_Red", "cd7056") if kind == "basket" else material("Court_Blue", "3a6da1")
    ink = material("Court_Lines", "faf4dc")
    m.box(0, 0, 0, w, d, 0.2, surface)
    rail = material("Court_Fence", "385852", 0.42, 0.35)
    for side in (-1, 1):
        for a in range(nx * 4 + 1):
            x = w * (a / (nx * 4) - 0.5)
            m.box(x, d * side * 0.498, 0.21, 0.098, 0.098, 3.36, rail)
        for z in (0.48, 1.75, 3.54):
            m.box(0, d * side * 0.498, z, w, 0.068, 0.088, rail)

    for i in range(nx):
        for j in range(ny):
            x, y = w * ((i + 0.5) / nx - 0.5), d * ((j + 0.5) / ny - 0.5)
            a, c = 0.43 * w / nx, 0.445 * d / ny
            m.box(x, y, 0.2, 2 * a, 2 * c, 0.025, paint)
            m.line([(x - a, y - c), (x + a, y - c), (x + a, y + c), (x - a, y + c)], 0.13, 0.25, ink, True)
            m.line([(x - a, y), (x + a, y)], 0.11, 0.25, ink)
            if kind == "basket":
                m.line(ellipse(x, y, a * 0.26, a * 0.26, 20), 0.12, 0.25, ink, True)
                for s in (-1, 1):
                    m.line(ellipse(x, y + c * s, a * 0.8, a * 0.8, 20, 0, -180 * s), 0.13, 0.25, ink)
                    m.box(x, y + s * c * 0.83, 0.23, a * 0.54, c * 0.34, 0.017, surface)
                    m.box(x, y + s * c, 0.25, 0.16, 0.16, 3.4, ink)
                    m.box(x, y + s * c, 3.25, 1.84, 0.15, 0.95, ink)
                    m.line(ellipse(x, y + s * (c - 0.31), 0.226, 0.226, 14), 0.076, 3.31, rail, True)
            else:
                for s in (-1, 1):
                    m.line([(x + s * a * 0.71, y - c), (x + s * a * 0.71, y + c)], 0.11, 0.25, ink)
                m.beam((x - a, y, 1.3), (x + a, y, 1.3), 0.1, ink)
