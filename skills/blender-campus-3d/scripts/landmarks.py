"""Glazed hall, school entrance and curved ancillary buildings."""

import math
from math import cos, pi, radians, sin

import bpy
from activity import activity
from geometry import material
from layout import chinese_font


def curved(m, b):
    brick = material("Copper_Tile", "bc663e", 0.49, 0.12)
    white = material("Porcelain", "f5f4ee")
    glass = material("Glass_Azure", "496373", 0.095, 0.55)
    alu = material("Aluminium", "485663", 0.33, 0.58)
    h, r = b["height"], b["size_wh"][0] / 2
    if b["template"] == "arc":
        activity(m, b, r, h, brick, white, glass, alu)
        return
    # The low annex tapers towards its roof. The glass follows that slope,
    # with arched, rather than rectangular, openings in the ceramic skin.
    taper = b.get("roof_inset", 0)
    m.cylinder(0, 0, 0, r - 0.26, h, glass, 96, r - 0.26 - taper)

    def edge(t, z, inset=0):
        rad = r - inset - z * taper / h
        return rad * cos(t), rad * sin(t), z

    def sill(t):
        return h * 0.77 * max(0, 1 - abs((t * 2 / pi + 0.5) % 1 - 0.5) ** 2 * 4) ** 0.82

    for j in range(96):
        a, c = pi * j / 48, pi * (j + 1) / 48
        za, zc = sill(a), sill(c)
        m.face([edge(a, za), edge(c, zc), edge(c, h), edge(a, h)], brick)
        m.face([edge(a, za), edge(a, za, 0.26), edge(c, zc, 0.26), edge(c, zc)], brick)
        if min(za, zc) > 0.2:
            m.beam(edge(a, 0.12, 0.22), edge(a, za, 0.22), 0.069, alu)
        for z in (h * 0.31, h * 0.55):
            if z < min(za, zc):
                m.beam(edge(a, z, 0.2), edge(c, z, 0.2), 0.09, alu)
        if j % 4 == 0:
            x, y, z = edge(a, h * 0.84)
            m.box(x, y, z, 0.24, 0.39, 0.46, alu, math.degrees(a))
    m.cylinder(0, 0, h - 0.07, r - taper + 0.08, 0.12, white, 96)


def auditorium(m, b):
    w, d = (v / 2 for v in b["size_wh"])
    h = b["height"]
    stone = material("Porcelain", "f5f4ee")
    joint = material("Reveal", "20272b")
    ceramic = material("Terracotta", "ba6038", 0.56)
    shade = material("Copper_Shade", "a35232", 0.54, 0.18)
    panes = [
        material("Glass_Azure", "496373", 0.095, 0.55),
        material("Glass_Clear", "627984", 0.095, 0.63),
        material("Glass_Smoke", "293c48", 0.13, 0.5),
    ]
    roof = material("Roof_StandingSeam", "7a8184", 0.34, 0.52)
    steel = material("Stainless", "aaafb0", 0.26, 0.78)

    def peak(x):
        return h * (1 - 0.372 * abs(x) / w)

    for side in (-1, 1):
        y = -side * (d - 2.42)

        def detail(x, z, width, depth, height, mat, offset, y=y, side=side):
            m.box(x, y - side * offset, z, width, depth, height, mat)

        # Full-height glazed gable with transoms, sidelights and recessed doors.
        pitch = 1.8 * w / 36
        for i in range(36):
            x = (i - 18) * pitch
            a, c = peak(x) - 0.68, peak(x + pitch) - 0.68
            m.face(
                [(x, y, 0.15), (x + pitch, y, 0.15), (x + pitch, y, c), (x, y, a)][
                    ::side
                ],
                panes[(i * 5 % 7) // 3],
            )
            detail(x, 0.1, 0.083, 0.15, a, joint, 0.065)
            for k in range(1, 12):
                if k * 1.83 < min(a, c):
                    detail(x + pitch / 2, k * 1.83, pitch, 0.15, 0.091, joint, 0.065)
            if abs(x) < 4.5:
                detail(x, 0.1, 0.087, 0.2, 3.55, steel, 0.15)
                detail(x + 0.24, 1.28, 0.046, 0.075, 1.36, steel, 0.25)
        detail(0, 3.6, 10, 0.25, 0.17, steel, 0.24)
        for i in range(-5, 5):
            x = w * 0.181 * (i + 0.5)
            detail(x, 0.28, 0.36, 0.64, peak(x) - 0.59, stone, 2.15)
        detail(0, h * 0.484, w * 0.386, 0.088, h * 0.106, panes[2], 2.48)
        # Deep horizontal louvres sit in slots cut through the orange fins.
        for i in range(1, 5):
            for sign in (-1, 1):
                x = sign * w * (0.18 * i + 0.052)
                for direction in (-1, 1):
                    detail(
                        x + direction * 0.054 * w,
                        0.54,
                        w * 0.054,
                        1.13,
                        h * 0.456,
                        ceramic,
                        1.53,
                    )
                for j in range(21):
                    detail(
                        x,
                        0.69 + j * 0.466,
                        w * 0.054,
                        0.64,
                        0.179,
                        ceramic if j % 3 else shade,
                        1.34,
                    )
                    if i < 4:
                        detail(
                            x + sign * w * 0.09,
                            0.69 + j * 0.466,
                            w * 0.027,
                            0.42,
                            0.123,
                            ceramic,
                            1.27,
                        )
        for z in (4.1, 8.84, 13.54):
            detail(0, z, 1.8 * w, 0.12, 0.53, stone, -0.45)
        for x in (-w * 0.95, w * 0.95):
            detail(x, 0.34, 0.44, 1.14, peak(x) - 0.67, stone, 2.12)
        for s in (-1, 1):
            m.beam((0, -d * side, h), (w * s, -d * side, peak(w)), 1.03, stone)
            m.beam(
                (0, -d * side, h - 0.62),
                (w * s, -d * side, peak(w) - 0.62),
                0.093,
                joint,
            )
        for j in range(17):
            yy = (j - 8) * (d - 2.42) / 8
            m.box(side * 0.9 * w, yy, 0, 0.58, 1.01, peak(0.9 * w) - 0.45, ceramic)
        m.box(
            side * (w * 0.9 - 0.16),
            0,
            0,
            0.27,
            2 * d - 4.8,
            peak(0.9 * w) - 0.56,
            panes[0],
        )
        for j in range(4):
            m.box(0, side * (d + j * 0.43), 0.14, w * 1.94, 0.86, 0.14 * (4 - j), stone)
        # Continuous return of the white eave and thin standing seams.
        m.face(
            [(0, -d, h), (side * w, -d, peak(w)), (side * w, d, peak(w)), (0, d, h)][
                ::side
            ],
            roof,
        )
        m.box(side * w, 0, peak(w) - 0.93, 0.64, 2 * d, 0.98, stone)
        for i in range(1, 55):
            yy = d * (i / 27.5 - 1)
            m.beam((0, yy, h), (w * side, yy, peak(w)), 0.045, steel)
        for x in (-w * 0.925, w * 0.925):
            m.box(x, -side * (d - 1), 0, 0.48, 0.45, peak(x) - 0.45, stone)
    m.box(0, 0, 0, 2 * w - 1, 2 * d, 0.69, stone)
    m.box(0, 0, h - 0.34, 0.53, d * 2 + 1.035, 0.825, stone)


def gate(m, b):
    w, d = b["size_wh"]
    h = b["height"]
    stone = material("Granite", "e7cebb", 0.56)
    white = material("Porcelain", "f5f4ee")
    metal = material("Stainless", "aaafb0", 0.26, 0.78)
    base = material("Basalt", "292827", 0.32, 0.22)
    gold = material("Lamp", "ffedba")
    m.box(0, 0, 0, w * 0.48, d * 0.51, 0.34, base)
    m.box(0, 0, 0.34, w * 0.468, d * 0.43, 0.18, base)
    hw = w * 0.225
    profiles = [
        [-hw, 0.52],
        [hw, 0.52],
        [hw, h - 0.36],
        [hw - 0.2, h],
        [-hw + 0.2, h],
        [-hw, h - 0.36],
    ]
    m.loft(
        [(x, d * 0.16, z) for x, z in profiles],
        [(x, -d * 0.16, z) for x, z in profiles],
        stone,
    )
    m.box(0, 0, 0.48, w * 0.453, d * 0.33, 0.17, metal)
    for s in (-1, 1):
        x = s * w * 0.47
        m.box(x, 0, 0, 1.08, 1.08, 0.92, white)
        m.box(x, 0, 0.92, 0.86, 0.86, h, metal)
        for offset in (-0.42, -0.28, 0.28, 0.42):
            m.box(x + offset, -0.44, 0.92, 0.083, 0.16, h, white)
        m.box(x, -0.456, 1.94, 0.38, 0.095, 1.8, gold)

        def square(width, z, x=x):
            return [
                (x + u * width, v * width, z)
                for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]

        m.loft(square(0.44, h + 0.92), square(1.08, h + 1.54), white)
        m.box(x, 0, h + 1.54, 2.27, 2.27, 0.105, metal)
        # Retractable metal rail segments flanking the granite slab.
        start, end = hw + w * 0.016, w * 0.458
        n_posts = max(2, round((end - start) / 0.307))
        for n in range(n_posts + 1):
            u = start + n * (end - start) / n_posts
            m.box(s * u, d * 0.234, 0.23, 0.047, 0.066, 1.44, metal)
            if n % 6 == 0:
                m.box(s * u, d * 0.234, 0.19, 0.113, 0.14, 1.57, base)
        for z in (0.39, 1.52):
            m.box(s * (start + end) / 2, d * 0.234, z, end - start, 0.11, 0.07, metal)


def add_inscription(parent, b, col, *, tilt=pi / 2, finish=None):
    # Convert to a mesh, not an external font dependency in the saved .blend or GLB.
    curve = bpy.data.curves.new("Inscription", "FONT")
    curve.body = b["sign"]
    if not b["sign"].isascii():
        curve.font = bpy.data.fonts.load(chinese_font(inscription=True))
    curve.align_x = curve.align_y = "CENTER"
    mount = b.get("sign_mount")
    hall = b.get("template") == "auditorium"
    stone_sign = "stone_wh" in b
    curve.space_character = (
        2.6 if stone_sign else 1.26 if mount else 1.49 if hall else 2.42
    )
    curve.resolution_u = 8 if stone_sign or not mount else 3
    curve.bevel_depth = 0.006
    curve.bevel_resolution = 0 if mount and not stone_sign else 1
    curve.extrude = 0.022
    obj = bpy.data.objects.new(b["id"] + "_Sign", curve)
    col.objects.link(obj)
    obj.parent = parent
    obj.rotation_euler.x = tilt
    obj.location = (
        0,
        -b["size_wh"][1] * (0.5 if hall else 0.16) - 0.17,
        b["height"] * (0.536 if hall else 0.57),
    )
    bpy.context.view_layer.update()
    scale = min(
        b["height"] * 0.72 / max(0.01, obj.dimensions.y),
        b["size_wh"][0] * 0.39 / max(0.01, obj.dimensions.x),
    )
    if mount:
        obj.location = mount[:3]
        obj.rotation_euler.z = radians(mount[3])
        scale = mount[4] / max(0.01, obj.dimensions.x)
    elif hall:
        scale *= 0.47
    obj.scale = (scale,) * 3
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(
        obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    )
    sign = bpy.data.objects.new(obj.name + "_Mesh", mesh)
    col.objects.link(sign)
    sign.parent = parent
    sign.matrix_basis = obj.matrix_basis
    if stone_sign:
        finish = material("Sign_Brass", "dba439", 0.2, 0.81)
    if finish is None:
        finish = (
            material("Sign_Gold", "ffda7f", 0.23, 0.46)
            if hall or mount
            else material("Sign_Bronze", "bc8127", 0.23, 0.71)
        )
    mesh.materials.append(finish)
    sign["campus_part"] = "inscription"
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)
    return sign
