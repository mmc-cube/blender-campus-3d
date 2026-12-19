"""Parameterized teaching, residence and service wings. No selection or object joins."""

import random

from facades import PROFILES, elevation, floor_bands, lakeside_wing, solar_roof
from geometry import Mesh, material
from layout import blocks


def make_pbr_mat(name, rgba, rough=0.65, metallic=0.0):
    return material(name, rgba, rough, metallic)


def add_wings(mesh, b):
    dorm = b.get("cat") == "dorm"
    gym = b.get("cat") == "sport"
    # Canonical Limestone (#e7e1d6) & Glass_Clear (#5e7b8a, 0.08, 0.12) across all modules.
    wall = material("Limestone", "e7e1d6")
    trim = material("Porcelain", "f5f4ee")
    plinth = material("Entry_Stone", "99958e", 0.64)
    step_stone = material("Entry_Steps", "bbb9b1", 0.76)
    roof = material(
        "Roof_Zinc" if dorm else "Roof_Metal",
        "7d8d98" if dorm else "a4aab0",
        0.48,
        0.18,
    )
    for key in ("wall_rgb", "trim_rgb", "roof_rgb"):
        if key in b:
            custom = material(b["id"] + "_" + key, b[key])
            if key == "wall_rgb":
                wall = custom
            elif key == "trim_rgb":
                trim = custom
            else:
                roof = custom
    copper = material("Terracotta", "ba6038", 0.56)
    metal = material("Aluminium", "485663", 0.33, 0.58)
    joint = material("Reveal", "20272b")
    panes = [
        material("Glass_Azure", "496373", 0.095, 0.55),
        material("Glass_Clear", "5e7b8a", 0.08, 0.12),
        material("Glass_Smoke", "293c48", 0.13, 0.5),
    ]
    kind = b.get("facade")
    styled = kind in PROFILES
    palette = wall, trim, copper, metal, panes
    lake = kind == "lakeside" and b["id"] in ("QINXUE", "DUXUE", "MINXUE")
    if lake:
        lake_palette = (
            material("Lake_Pier", "686974"),
            trim,
            material("Lake_Clay", "cc7848"),
            metal,
            panes,
            joint,
        )
    rng = random.Random(b["id"])
    for x, y, w, d, floors, height in blocks(b):
        cap = min(0.54, height * 0.08)
        step = (height - cap) / floors
        accent = not dorm and floors <= 2 and not gym
        skin = copper if accent else wall
        # Recessed glazing: the structure, glass, mullions and reveals have different depths.
        recess = min(0.54, 0.12 * min(w, d))
        if lake:
            entry = b["id"] == "QINXUE" and y < 0 and floors == 5 and w > d
            lakeside_wing(mesh, x, y, w, d, floors, step, lake_palette, entry)
        else:
            mesh.box(x, y, 0, w - recess * 2, d - recess * 2, height - cap, joint)
        mesh.box(x, y, height - cap, w + 0.51, d + 0.51, cap * 0.58, roof)
        for side in (-1, 1):
            mesh.box(x, y + side * d / 2, height - cap, w + 0.57, 0.32, cap, trim)
            mesh.box(x + side * w / 2, y, height - cap, 0.32, d, cap, trim)
            # Crisp thin metal parapet coping flashing along top edge (height + 0.04 m).
            mesh.box(x, y + side * d / 2, height, w + 0.61, 0.36, 0.045, metal)
            mesh.box(x + side * w / 2, y, height, 0.36, d, 0.045, metal)
        if styled and not lake:
            floor_bands(mesh, kind, x, y, w, d, floors, step, trim, metal)
        for along in () if lake else (True, False):
            length, depth = (w, d) if along else (d, w)
            bays = max(1, round(length / (3.42 if dorm else 4.05)))
            pitch = length / bays
            short = length < depth * 0.52
            for side in (-1, 1):

                def part(
                    u,
                    z,
                    width,
                    h,
                    t,
                    offset,
                    mat,
                    *,
                    x=x,
                    y=y,
                    sign=side,
                    along=along,
                    depth=depth,
                ):
                    v = sign * (depth / 2 + offset)
                    if along:
                        mesh.box(x + u, y + v, z, width, t, h, mat)
                    else:
                        mesh.box(x + v, y + u, z, t, width, h, mat)

                if styled:
                    elevation(part, kind, length, depth, floors, step, recess, palette)
                    continue

                pier = min(0.42 * pitch, 1.22 if short else 0.75 if dorm else 0.91)
                for i in range(bays + 1):
                    u = i * pitch - length / 2
                    part(
                        u,
                        0.0,
                        pier if 0 < i < bays else 0.62,
                        height - cap,
                        recess + 0.11,
                        -recess * 0.42,
                        skin,
                    )
                    if 0 < i < bays and dorm and i % 3 == 1:
                        part(
                            u,
                            0.18,
                            pier * 0.71,
                            height - cap - 0.19,
                            0.13,
                            0.07,
                            copper,
                        )
                for i in range(bays):
                    off = (i + 0.5) * pitch - length / 2
                    part(
                        off,
                        0.12,
                        0.075,
                        height - cap - 0.1,
                        0.13,
                        -recess + 0.136,
                        metal,
                    )
                    for level in range(floors):
                        z = level * step
                        door = (
                            level == 0 and i == bays // 2 and not short and length > 8
                        )
                        base = 0.1 if door else z + step * 0.19
                        high = z + 0.88 * step
                        part(
                            off,
                            base,
                            pitch,
                            high - base,
                            0.12,
                            -recess + 0.075,
                            rng.choice(panes),
                        )
                        part(
                            off,
                            z + step * 0.676,
                            pitch,
                            0.088,
                            0.13,
                            -recess + 0.146,
                            metal,
                        )
                        if door:
                            canopy_w = pitch * 1.32
                            part(off, 0.84 * step, canopy_w, 0.19, 2.53, 0.74, metal)
                            part(off, 0.0, pitch * 1.15, 0.13, 1.38, 0.42, step_stone)
                            for edge in (-1, 1):
                                part(
                                    off + edge * 0.26 * pitch,
                                    base,
                                    0.089,
                                    step * 0.84,
                                    0.13,
                                    -recess + 0.14,
                                    metal,
                                )
                                # Slim canopy support columns seated at z = 0.
                                part(
                                    off + edge * (canopy_w * 0.44),
                                    0.0,
                                    0.13,
                                    0.84 * step,
                                    0.13,
                                    1.78,
                                    metal,
                                )
                        elif level == 0:
                            part(off, 0, pitch, 0.21 * step, 0.55, -0.21, skin)
                            part(off, 0, pitch + 0.02, 0.36, 0.59, -0.19, plinth)
                        # Narrow reveals under the slab and the occasional external blind.
                        if level and dorm:
                            part(
                                off,
                                z + 0.255 * step,
                                pitch - 0.25,
                                0.15,
                                0.49,
                                0.16,
                                trim,
                            )
                        if (
                            level == 0
                            and not dorm
                            and not gym
                            and floors >= 5
                            and not door
                            and not short
                        ):
                            for k in range(5):
                                part(
                                    off + pitch * (k / 5 - 0.4),
                                    0.24 * step,
                                    0.125,
                                    step * 1.68,
                                    0.49,
                                    0.10,
                                    copper,
                                )
                for i in range(floors):
                    z = (i + 0.88) * step
                    over = 0.39 if not dorm else 0.18
                    h = (0.31 if i < floors - 1 else 0.144) * step
                    part(
                        0,
                        z,
                        length + 0.65,
                        h,
                        recess + over,
                        0.5 * (over - recess),
                        skin,
                    )
                    part(
                        0,
                        z - 0.086,
                        length + 0.52,
                        0.087,
                        recess + 0.03,
                        -recess / 2,
                        joint,
                    )
                    part(
                        0,
                        z + h - 0.117,
                        length + 0.74,
                        0.118,
                        over + 0.22,
                        over * 0.52,
                        trim,
                    )
                    if not dorm and not gym:
                        for k in range(1, bays):
                            part(
                                k * pitch - length / 2,
                                z,
                                0.024,
                                h,
                                0.029,
                                over + 0.011,
                                metal,
                            )
        if b.get("roof_type") == "pitched":
            rise = min(w, d) * 0.17
            # A low ridge; roof skins are visible in both rendered and exported models.
            for side in (-1, 1):
                mesh.face(
                    [
                        (x + u, y + v, z)
                        for u, v, z in [
                            (-w / 2, side * d / 2, height),
                            (w / 2, side * d / 2, height),
                            (w / 2, 0, height + rise),
                            (-w / 2, 0, height + rise),
                        ]
                    ][::-side],
                    roof,
                )
        elif min(w, d) > 6 and height > 7:
            if kind == "residence" and b.get("solar", True):
                solar_roof(mesh, x, y, w, d, height, trim)
            elif gym:
                for i in range(1, 16):
                    mesh.box(
                        x - w / 2 + i * w / 16,
                        y,
                        height - 0.25,
                        0.14,
                        d - 0.4,
                        0.13,
                        trim,
                    )
                if b.get("solar") and w > d:
                    pv = material("Photovoltaic", "415563", 0.26, 0.58)
                    for i in range(9):
                        for j in range(20 if i > 2 else 14):
                            u, v = x + w * (0.42 - j * 0.043), y + d * (i - 4) * 0.091
                            mesh.box(
                                u, v, height - 0.075, w * 0.042, d * 0.068, 0.18, trim
                            )
                            mesh.box(
                                u, v, height + 0.105, w * 0.041, d * 0.066, 0.037, pv
                            )
                            mesh.box(
                                u, v, height + 0.142, w * 0.041, 0.045, 0.032, trim
                            )
            else:
                # Architectural roof bulkhead + HVAC bank (strictly <= height + 0.84 m).
                deck = height - cap * 0.43
                bw = min(w * 0.30, 5.8)
                bd = min(d * 0.30, 4.6)
                bx = x + rng.uniform(-0.08, 0.08) * w
                by = y + rng.uniform(-0.08, 0.08) * d
                mesh.box(bx, by, deck, bw, bd, 0.72, wall)
                mesh.box(bx, by, deck + 0.72, bw + 0.22, bd + 0.22, 0.11, metal)
                # Recessed louver grille & access door reveal on bulkhead side.
                mesh.box(bx, by - bd / 2 - 0.02, deck + 0.14, min(1.4, bw * 0.35), 0.06, 0.50, joint)
                mesh.box(bx, by + bd / 2 + 0.02, deck + 0.18, min(1.8, bw * 0.45), 0.06, 0.42, metal)
                # Raised equipment curb + ventilation/chiller units break up flat roofs.
                count = min(5, int(max(w, d) // 10))
                if count > 0:
                    curb_l = count * 0.96 + 0.7
                    if w > d:
                        mesh.box(x + 0.31 * w, y - 0.1, deck, 1.84, curb_l, 0.14, plinth)
                    else:
                        mesh.box(x - 0.1, y + 0.31 * d, deck, curb_l, 1.84, 0.14, plinth)
                for j in range(count):
                    u = x + 0.31 * w if w > d else x + (j - (count - 1) / 2) * 0.96
                    v = y + (j - (count - 1) / 2) * 0.96 if w > d else y + 0.31 * d
                    mesh.box(
                        u,
                        v,
                        deck + 0.14,
                        1.62 if w > d else 0.79,
                        0.79 if w > d else 1.62,
                        0.52,
                        trim,
                    )
                    mesh.cylinder(u, v, deck + 0.66, 0.34, 0.08, metal, 12)
                    mesh.cylinder(u, v, deck + 0.74, 0.23, 0.015, joint, 10)
                if min(w, d) > 8 and max(w, d) > 17:
                    mesh.box(x - 0.28 * w, y - 0.21 * d, deck, 1.18, 1.18, 0.80, metal)
                    mesh.box(
                        x - 0.28 * w, y - 0.21 * d, deck + 0.80, 1.34, 1.34, 0.10, wall
                    )


def make_slab_building(
    name,
    xy,
    size_wh,
    height,
    ground_z=0.0,
    rotation_deg=0.0,
    floors=5,
    wall_rgb=(0.62, 0.26, 0.18),
    trim_rgb=(0.88, 0.87, 0.84),
    roof_rgb=(0.70, 0.42, 0.28),
    roof_type="flat",
    collection=None,
):
    mesh = Mesh()
    add_wings(
        mesh,
        {
            "id": name,
            "size_wh": size_wh,
            "height": height,
            "floors": floors,
            "wall_rgb": wall_rgb,
            "trim_rgb": trim_rgb,
            "roof_rgb": roof_rgb,
            "roof_type": roof_type,
        },
    )
    return mesh.link(name, collection, (*xy, ground_z), rotation_deg)


def make_sports_court(
    name,
    xy,
    size_wh=(28.0, 15.0),
    ground_z=0.0,
    outer_rgb=(0.14, 0.48, 0.34),
    inner_rgb=(0.76, 0.32, 0.20),
    collection=None,
):
    w, d = size_wh
    objects = []
    for key, scale, z, height, rgb in (
        ("Outer", 1.0, 0.0, 0.12, outer_rgb),
        ("Inner", 0.85, 0.12, 0.04, inner_rgb),
    ):
        m = Mesh()
        m.box(0, 0, z, w * scale, d * scale, height, material(name + "_" + key, rgb))
        objects.append(m.link(name + "_" + key, collection, (*xy, ground_z)))
    return tuple(objects)


def scatter_trees(points_xyz, seed=42, collection=None):
    from landscape import plant

    return plant(points_xyz, seed, collection)
