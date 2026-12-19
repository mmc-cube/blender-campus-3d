"""West entrance, metres. Street elevation faces -Y; lettering is external."""

from geometry import material
from street_detail import oval


def plaque(parent, b, col):
    from landmarks import add_inscription

    board = dict(
        b,
        id=b["id"] + "_Plaque",
        gate_style=None,
        sign="\n".join(b["sign"]),
        sign_mount=[b["parts"][0][2] / 2 - 0.59, -3.123, 3.55, 0, 0.65],
    )
    add_inscription(parent, board, col, finish=material("West_Ink", "20262e"))


def model(m, b, detail):
    step = b.get("end_rise", 0)
    h = b["height"] - step
    soffit = h - (3.47 if step else 3.30)
    # Read the clear span from the same footprints used for road clearance,
    # not a second set of absolute panel coordinates.
    outer = b["parts"][0][2] / 2
    inner = outer - 4
    wing_center, _, width, _ = b["parts"][2]
    passage = wing_center - width / 2
    pier = passage + 0.7
    glazed = width - 2.8
    box = m.box
    white = None if detail else material("West_White", "eeeeeb")

    def finish(name, color, rough=0.65, metal=0):
        return material("West_" + name, color, rough, metal) if detail else white

    lintel = finish("Lintel", "a9b0b8", 0.49, 0.11)
    stone = finish("Granite", "b8bbbe")
    clerestory = finish("Clerestory", "c8cbce", 0.58)
    base = finish("Base", "757f87")
    screen = finish("Screen", "a2a19b")
    trim = finish("Trim", "65727d", 0.38, 0.42)
    joint = finish("Joint", "5b6169")
    bronze = finish("Fins", "c4996e", 0.38, 0.36)
    glass = finish("Glass", "293b47", 0.14, 0.18)
    frame = finish("Frame", "343b40", 0.4, 0.45)

    def seam(x, y, z, w, height):
        # Thin flush joint strips, not a second layer of solid cladding.
        m.face(
            [
                (x - w / 2, y, z),
                (x + w / 2, y, z),
                (x + w / 2, y, z + height),
                (x - w / 2, y, z + height),
            ],
            joint,
        )

    def grid(x, y, z, w, height, nx, nz):
        if detail:
            for i in range(1, nx):
                seam(x + w * (i / nx - 0.5), y - 0.004, z, 0.018, height)
            for i in range(1, nz):
                seam(x, y - 0.005, z + height * i / nz, w, 0.019)

    def return_grid(x, y, z, depth, height, ny, nz):
        # Continue the cladding courses onto passage-facing returns.
        if not detail:
            return
        x += 0.004 if x < 0 else -0.004
        winding = 1 if x < 0 else -1
        for i in range(1, ny):
            u = y + depth * i / ny
            m.face(
                [
                    (x, u + d, z + h)
                    for d, h in ((0, 0), (0.018, 0), (0.018, height), (0, height))
                ][::winding],
                joint,
            )
        for i in range(1, nz):
            v = z + height * i / nz
            m.face(
                [
                    (x + winding * 0.001, y + d, v + h)
                    for d, h in ((0, 0), (depth, 0), (depth, 0.019), (0, 0.019))
                ][::winding],
                joint,
            )

    # The panel joints continue behind the raised letters (front y = -3).
    depth = h - 0.34 - soffit
    box(0, 0, soffit, 56, 6, depth, lintel)
    box(0, 0, h - 0.34, 55.88, 5.86, 0.24, trim)
    box(0, 0, h - 0.10, 56, 6, 0.10, base)
    if step:
        # The two raised end silhouettes in the photograph are almost level.
        # Their setback behind the main fascia is only an estimate.
        for side in (-1, 1):
            x = side * 22.52
            box(x, 0, h, 8.75, 5.46, step - 0.19, stone)
            grid(x, -2.73, h, 8.75, step - 0.19, 7, 1)
            box(x, 0, h + step - 0.19, 8.91, 5.63, 0.19, trim)
    if detail:
        for z in (soffit + 0.55, soffit + 1.47, h - 0.87):
            seam(0, -3.005, z, 56, 0.023)
        for i in range(-22, 23):
            x = i * 1.25
            seam(x, -3.004, soffit, 0.018, depth)
        for s in (-1, 1):
            for cx, count in ((12.95, 12), (23.45, 19)):
                for z in (soffit + 0.51, soffit + 2.32):
                    box(s * cx, -3.035, z, count * 0.34, 0.075, 0.068, trim)
                for i in range(count):
                    x = s * (cx + (i - (count - 1) / 2) * 0.34)
                    box(x, -3.115, soffit + 0.43, 0.076, 0.145, 1.98, bronze)

    # Two 4 m piers. Build the upper courses around nine square recesses;
    # the dark backing is set well behind the stone returns.
    for s in (-1, 1):
        x = s * (outer - 2)
        box(x, 0, 0, 4, 6, 0.35, base)
        box(x, 0, 0.35, 4, 6, soffit - 2.55, stone)
        grid(x, -3, 0.35, 4, soffit - 2.55, 4, 5)
        return_grid(s * inner, -3, 0.35, 2.62, soffit - 0.35, 2, 8)
        z0 = soffit - 2.20
        box(x, 0.32, z0, 4, 5.36, 2.20, stone)
        cursor = 0
        for row in range(3):
            bottom = 0.26 + row * 0.66
            box(x, -2.68, z0 + cursor, 4, 0.64, bottom - cursor, stone)
            for dx, width in ((-1.41, 1.18), (-0.33, 0.34), (0.33, 0.34), (1.41, 1.18)):
                box(x + dx, -2.68, z0 + bottom, width, 0.64, 0.32, stone)
            if detail:
                for dx in (-0.66, 0, 0.66):
                    box(x + dx, -2.37, z0 + bottom, 0.32, 0.02, 0.32, frame)
            cursor = bottom + 0.32
        box(x, -2.68, z0 + cursor, 4, 0.64, 2.20 - cursor, stone)
        if detail:
            for dx in (-1, -0.33, 0.33, 1):
                seam(x + dx, -3.004, z0, 0.018, 2.2)
            for dz in (0, 0.75, 1.41):
                seam(x, -3.005, z0 + dz, 4, 0.018)

    # Recessed central screen with three open lights on either side.
    box(0, 0, 0, 2 * inner, 1.1, 0.42, base)
    # About four pixels at WestFit scale. Keep the slot axes fixed; the
    # oblique view consumes up to 0.13 m of clear width through the wall.
    half_slot = 0.105
    center_width = 2 * (3.075 - half_slot)
    web = 0.57 - 2 * half_slot
    edge = 4.215 + half_slot
    box(0, 0, 0.42, center_width, 0.76, 4.28, screen)
    grid(0, -0.38, 0.42, center_width, 4.28, 7, 5)
    for s in (-1, 1):
        for x, span in ((3.36, web), (3.93, web), ((inner + edge) / 2, inner - edge)):
            box(s * x, 0, 0.42, span, 0.76, 4.28, screen)
            grid(s * x, -0.38, 0.42, span, 4.28, 1, 5)
        if detail:
            # Pale chamfered reveal lips catch soft daylight along the six slots.
            for slot_x in (3.075, 3.645, 4.215):
                for side in (-1, 1):
                    box(
                        s * (slot_x + side * (half_slot + 0.008)),
                        -0.37,
                        0.42,
                        0.016,
                        0.04,
                        4.28,
                        clerestory,
                    )
    box(0, 0, 4.70, 2 * inner, 0.76, 0.91, screen)
    grid(0, -0.38, 4.70, 2 * inner, 0.91, 13, 1)
    if detail:
        seam(0, -0.385, 4.70, 2 * inner, 0.019)
    box(0, 0, 5.61, 2 * inner, 0.88, 0.36, trim)
    box(0, 0, 5.97, 2 * inner, 0.98, 0.07, base)

    # Outer bays: recessed glazed guard rooms, open
    # clerestories. Door faces the passage, not the street.
    for s in (-1, 1):
        box(s * 27.3, 0, 0, 1.4, 6, 0.32, base)
        box(s * 27.3, 0, 0.32, 1.4, 6, 6.34 - 0.32, stone)
        # The tiled return ends short of the rear edge. Estimate its depth
        # from the narrow strip of daylight at the inboard edge of each bay.
        reveal = 3.6
        box(s * 27.3, -3 + reveal / 2, 6.34, 1.4, reveal, soffit - 6.34, clerestory)
        return_grid(s * 26.6, -3, 6.34, reveal, soffit - 6.34, 4, 2)
        # Split the inner pier into jambs: the high side light opens
        # directly into the front clerestory, above a projecting sill.
        for y in (-2.25, 2.25):
            box(s * pier, y, 0, 1.4, 1.5, 0.32, base)
            box(s * pier, y, 0.32, 1.4, 1.5, 6.34 - 0.32, stone)
            box(s * pier, y, 6.34, 1.4, 1.5, soffit - 6.34, clerestory)
            return_grid(s * passage, y - 0.75, 0.32, 1.5, soffit - 0.32, 1, 8)
        for x in (pier, 27.3):
            grid(s * x, -3, 0.32, 1.4, soffit - 0.32, 1, 8)
        box(s * (pier + 0.07), 0, 4.01, 1.26, 3, 1.83, stone)
        return_grid(s * (passage + 0.14), -1.5, 4.01, 3, 1.83, 3, 2)
        box(s * pier, 0, 5.84, 1.4, 3, 0.43, lintel)
        box(s * pier, 0, 6.27, 1.4, 3, 0.07, trim)
        # Retain the existing door location within the recessed glazing.
        box(s * pier, 0, 0, 1.4, 3, 0.32, base)
        box(s * pier, 0, 0.32, 1.4, 3, 2.60, stone)
        box(s * (pier + 0.01), 0, 2.92, 1.38, 3, 1.09, glass)
        x = s * wing_center
        box(x, 0, 0, glazed, 5.72, 0.32, base)
        box(x, 0, 0.32, glazed, 5.72, 1.13, stone)
        box(x, 0, 1.45, glazed, 5.36, 2.56, glass)
        box(x, 0, 4.01, glazed, 5.72, 1.83, stone)
        box(x, 0, 5.84, glazed, 5.94, 0.43, lintel)
        box(x, 0, 6.27, glazed, 5.98, 0.07, trim)
        if detail and s > 0:
            # Blue street-number plaque visible on the right pier (west.png / west-side.png).
            box(
                pier, -3.015, 4.46, 0.56, 0.025, 0.34, finish("Address", "1c4b8f", 0.35)
            )
            box(pier, -3.03, 4.48, 0.46, 0.008, 0.03, finish("Address_Text", "f6f5f2"))
        grid(x, -2.86, 0.32, glazed, 1.13, 4, 1)
        grid(x, -2.86, 4.01, glazed, 1.83, 4, 2)
        grid(x, -2.97, 5.84, glazed, 0.43, 4, 1)
        box(s * passage, -0.55, 0.06, 0.05, 1.68, 2.82, glass)
        if detail:
            for y in (-1.46, -0.55, 0.29, 1.46):
                box(s * (passage + 0.035), y, 2.92, 0.08, 0.075, 1.09, frame)
            box(s * (passage + 0.035), 0, 3.93, 0.08, 3, 0.08, frame)
            box(s * (passage + 0.035), 0, 2.92, 0.08, 3, 0.08, frame)
            for side in (-1, 1):
                for i in range(5):
                    box(
                        x + (glazed - 0.1) / 4 * (i - 2),
                        side * 2.72,
                        1.45,
                        0.078,
                        0.10,
                        2.56,
                        frame,
                    )
                for z in (1.45, 3.15, 3.93):
                    box(x, side * 2.73, z, glazed, 0.10, 0.08, frame)
                box(x, side * 2.79, 1.39, glazed, 0.32, 0.06, base)
            for y in (-1.39, -0.55, 0.29):
                box(s * (passage - 0.05), y, 0.05, 0.07, 0.075, 2.86, frame)
            for z in (0.06, 2.25, 2.84):
                box(s * (passage - 0.05), -0.55, z, 0.07, 1.74, 0.08, frame)
            for y in (-0.65, -0.45):
                box(s * (passage - 0.11), y, 0.92, 0.055, 0.035, 0.38, trim)

    if not detail:
        return

    # The right pier carries a separate, white vertical plaque in the photo.
    box(outer - 0.59, -3.043, 1.43, 0.86, 0.086, 4.3, trim)
    box(outer - 0.59, -3.096, 1.46, 0.81, 0.024, 4.24, finish("Plaque", "f6f5f2"))

    # Chamfered curb, low edging flowers and continuous clipped hedge (west.png).
    def bed(a, depth, z, height, mat):
        y = -4.03
        pts = [
            (-a + 0.65, y - depth),
            (a - 0.65, y - depth),
            (a, y - depth + 0.42),
            (a, y + depth),
            (-a, y + depth),
            (-a, y - depth + 0.42),
        ]
        m.prism(pts, z, height, mat)

    bed(8.18, 1.01, 0, 0.32, stone)
    bed(8.06, 0.92, 0.32, 0.08, finish("Groundcover", "4c632d"))
    leaves = [finish("Leaf", "2a4a25"), finish("LeafLight", "36592d")]
    flowers = [finish("GoldBloom", "dfb326"), finish("LemonBloom", "ebc93d")]
    # Continuous tightly clipped boxwood core with soft chamfered shoulders,
    # tuned to match WestFit hedge bounds without bumpy column artifacts.
    hx, hy, hd = 6.16, -3.86, 0.54
    for z0, z1, d0, d1, x0, x1 in (
        (0.38, 1.44, hd, hd * 0.94, hx, hx - 0.05),
        (1.44, 1.61, hd * 0.94, hd * 0.72, hx - 0.05, hx - 0.22),
    ):
        m.loft(
            [
                (-x0, hy - d0, z0),
                (x0, hy - d0, z0),
                (x0, hy + d0, z0),
                (-x0, hy + d0, z0),
            ],
            [
                (-x1, hy - d1, z1),
                (x1, hy - d1, z1),
                (x1, hy + d1, z1),
                (-x1, hy + d1, z1),
            ],
            leaves[0],
        )
    for i in range(33):
        x = (i - 16) * 0.36
        for j in range(2):
            oval(
                m,
                x,
                hy - 0.20 + 0.40 * j,
                1.59 + 0.022 * ((i * 5 + j) % 3),
                0.28,
                0.26,
                0.085 + 0.025 * ((i + j) % 3),
                leaves[(i + j) % 2],
                8,
                0.10,
            )
    # Continuous low marigold edging hugging the front and chamfered corners.
    for i in range(72):
        x = (i - 35.5) * 0.192
        y = -4.66 + (i % 3) * 0.036
        oval(m, x, y, 0.43, 0.19, 0.28, 0.13, leaves[i % 2], 7, 0.12)
        for j in range(3):
            oval(
                m,
                x + 0.038 * ((j * 2 + i) % 5 - 2),
                y + 0.145 * (j - 1),
                0.515 + 0.014 * ((i + 2 * j) % 4),
                0.124,
                0.114,
                0.106,
                flowers[(i + j) % 2],
                6,
                0.18,
            )

    # Fixed pedestrian railings only, centred in the strip between lanes.
    rail = finish("Rail", "ecedef", 0.45, 0.28)
    for s in (-1, 1):
        x = s * 17.55
        for i in range(6):
            y = -3.2 - 2 * i
            box(x, y, 0.237, 0.23, 0.26, 0.124, base)
            box(x, y, 0.361, 0.105, 0.105, 0.82, rail)
            box(x, y, 1.181, 0.14, 0.14, 0.045, rail)
            if i < 5:
                for j in range(1, 9):
                    box(x, y - 2 * j / 9, 0.441, 0.031, 0.031, 0.64, rail)
        for z in (0.391, 1.061):
            box(x, -8.2, z, 0.066, 10, 0.065, rail)
