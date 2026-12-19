"""Deterministic linked Jiangsu campus trees & shrubs. Render meshes never enter GLB."""

import random
from math import cos, pi, sin, sqrt

import bpy
from geometry import Mesh, material
from mathutils import Vector


def shoot(m, a, b, r, taper, mat, sides=6):
    rotation = (b - a).to_track_quat("Z", "Y")
    v = [
        rotation @ Vector((cos(i * 2 * pi / sides), sin(i * 2 * pi / sides), 0))
        for i in range(sides)
    ]
    m.loft([a + r * p for p in v], [b + taper * r * p for p in v], mat)


def _add_leaf_blade(m, center, axis, az, length, width, mat):
    u = axis * length
    v = Vector((-sin(az), cos(az), 0.0)) * width
    m.face(
        [
            center - u,
            center - 0.37 * u + v,
            center + 0.36 * u + 0.71 * v,
            center + u,
            center + 0.36 * u - 0.71 * v,
            center - 0.37 * u - v,
        ],
        mat,
    )


def _mesh_datablock(m, name):
    data = bpy.data.meshes.new(name)
    data.from_pydata(m.verts, [], m.faces)
    for mat in m.slots:
        data.materials.append(mat)
    data.polygons.foreach_set("material_index", m.indices)
    data.update()
    return data


def twiggy_tree(seed, greens, archetype, *, painted=True):
    """Build one of six Jiangsu university tree silhouettes with root-mulch collar."""
    rng = random.Random(seed)
    m = Mesh()
    bark = material("Bark", "514437")
    lime = material("Bark_Limewash", "d3d3c8")
    mulch = material("Planter_Mulch", "42362a", 0.92)
    foliage = [material("Leaf_" + color, color, 0.50) for color in greens]

    # Subtle soil/mulch tree-pit collar grounds trunks organically into lawns (Cycles-only).
    collar_r = 0.68 if archetype in ("camphor", "plane") else 0.56
    m.cylinder(0, 0, -0.02, collar_r, 0.065, mulch, 14, collar_r * 0.78)
    # Flared root buttress transition into the lower bole.
    trunk_r = 0.22 if archetype in ("camphor", "plane") else 0.17 if archetype != "maple" else 0.145
    m.cylinder(0, 0, 0.0, trunk_r * 1.32, 0.36, lime if painted else bark, 10, trunk_r)

    base = Vector((0, 0, 0.04))
    if archetype == "pyramidal":
        # Ginkgo / Dawn Redwood: tall central leader with tiered ascending whorls.
        foot = Vector((0.02, -0.02, 1.35))
        shoot(m, base, foot, trunk_r, 0.86, lime if painted else bark, 10)
        leader_top = Vector((0.05, 0.06, 8.95))
        mid_trunk = foot.lerp(leader_top, 0.52)
        shoot(m, foot, mid_trunk, trunk_r * 0.86, 0.68, bark, 9)
        shoot(m, mid_trunk, leader_top, trunk_r * 0.58, 0.18, bark, 7)
        for i in range(16):
            level = i / 15
            z_start = 2.45 + level * 5.85
            origin = Vector((0.03 * level, 0.04 * level, z_start))
            a = 2.39996 * i + rng.uniform(-0.20, 0.20)
            reach = (2.15 * (1.0 - 0.76 * level) + 0.32) * rng.uniform(0.88, 1.12)
            end = origin + Vector((cos(a) * reach, sin(a) * reach, 0.55 + 0.45 * level))
            elbow = origin.lerp(end, 0.5) + Vector((0, 0, 0.12))
            shoot(m, origin, elbow, 0.068 * (1.0 - 0.55 * level), 0.72, bark, 5)
            shoot(m, elbow, end, 0.048 * (1.0 - 0.55 * level), 0.32, bark, 4)
            for j in range(5):
                theta = 2 * pi * j / 5 + a
                tip = end + Vector((0.58 * cos(theta), 0.58 * sin(theta), rng.uniform(-0.22, 0.52)))
                shoot(m, elbow.lerp(end, rng.uniform(0.55, 0.92)), tip, 0.020, 0.32, bark, 4)
                for _ in range(4):
                    alpha = rng.random() * 2 * pi
                    center = tip + Vector((0.46 * cos(alpha), 0.46 * sin(alpha), rng.uniform(-0.28, 0.34)))
                    for _ in range(28):
                        az = rng.random() * 2 * pi
                        rise = rng.uniform(-0.85, 1.0)
                        radial = sqrt(max(0.0, 1 - rise * rise))
                        axis = Vector((cos(az) * radial, sin(az) * radial, rise))
                        p = center + axis * (0.56 * rng.random() ** 0.42)
                        axis.z -= 0.28
                        axis.normalize()
                        mat = foliage[rng.choice((0, 1, 1, 2)) if rise < 0.45 else rng.choice((1, 2, 2, 3))]
                        _add_leaf_blade(m, p, axis, az, rng.uniform(0.08, 0.135), rng.uniform(0.042, 0.072), mat)
        return m

    if archetype == "weeping":
        # Lakeside Willow: full sunlit arching dome enveloping slender boughs,
        # cascading into soft olive-green weeping curtain sprays.
        foot = Vector((0.03, -0.04, 1.15))
        shoot(m, base, foot, trunk_r * 0.96, 0.82, bark, 10)
        fork = foot + Vector((0.08, 0.10, 1.28))
        shoot(m, foot, fork, trunk_r * 0.78, 0.78, bark, 9)
        whip_stem = foliage[0]
        # Central crown cap softens the apex so no bare bough elbows poke out.
        for c_idx in range(5):
            ca = 2 * pi * c_idx / 5 + rng.uniform(-0.3, 0.3)
            cap = fork + Vector((cos(ca) * 0.55, sin(ca) * 0.55, 2.75 + rng.uniform(0.0, 0.48)))
            for _ in range(34):
                az = rng.random() * 2 * pi
                rise = rng.uniform(-0.35, 1.0)
                radial = sqrt(max(0.0, 1 - rise * rise))
                off = Vector((cos(az) * radial * 0.85, sin(az) * radial * 0.85, rise * 0.52))
                p = cap + off * (rng.random() ** 0.45)
                axis = Vector((cos(az) * 0.55, sin(az) * 0.55, -0.58 + 0.35 * rise)).normalized()
                mat = foliage[rng.choice((1, 2, 2, 3))]
                _add_leaf_blade(m, p, axis, az, rng.uniform(0.10, 0.16), rng.uniform(0.028, 0.044), mat)
        for i in range(12):
            a = 2.39996 * i + rng.uniform(-0.24, 0.24)
            level = i / 11
            reach = (2.15 + 0.55 * sin(pi * level) - 0.50 * level**3) * rng.uniform(0.92, 1.08)
            crest = fork + Vector((cos(a) * reach * 0.48, sin(a) * reach * 0.48, 1.32 + level * 1.48))
            tip_out = fork + Vector((cos(a) * reach * 0.86, sin(a) * reach * 0.86, 1.02 + level * 1.18))
            shoot(m, fork, crest, 0.064, 0.56, bark, 6)
            shoot(m, crest, tip_out, 0.036, 0.26, bark, 5)
            # Lush arching foliage tuft right over each bough elbow/crest.
            for dome_t in (0.0, 0.32):
                dome_c = crest.lerp(tip_out, dome_t) + Vector((0.0, 0.0, 0.34))
                for _ in range(24):
                    az = rng.random() * 2 * pi
                    rise = rng.uniform(-0.45, 1.0)
                    radial = sqrt(max(0.0, 1 - rise * rise))
                    off = Vector((cos(az) * radial * 0.68, sin(az) * radial * 0.68, rise * 0.48))
                    p = dome_c + off * (rng.random() ** 0.45)
                    axis = Vector((cos(az) * 0.48, sin(az) * 0.48, -0.72 + 0.25 * rise)).normalized()
                    mat = foliage[rng.choice((1, 2, 2, 3)) if rise > 0.1 else rng.choice((0, 1, 2))]
                    _add_leaf_blade(m, p, axis, az, rng.uniform(0.10, 0.16), rng.uniform(0.026, 0.042), mat)
            for j in range(6):
                frac = 0.08 + 0.92 * (j / 5)
                hang_top = crest.lerp(tip_out, frac) + Vector(
                    (rng.uniform(-0.34, 0.34), rng.uniform(-0.34, 0.34), rng.uniform(0.08, 0.38))
                )
                hang_len = rng.uniform(1.48, 2.38)
                hang_bot = hang_top + Vector((cos(a) * 0.24, sin(a) * 0.24, -hang_len))
                shoot(m, hang_top, hang_bot, 0.006, 0.32, whip_stem, 3)
                for s_idx in range(6):
                    center = hang_top.lerp(hang_bot, s_idx / 5)
                    for _ in range(15):
                        az = rng.random() * 2 * pi
                        off = Vector((cos(az) * 0.30, sin(az) * 0.30, rng.uniform(-0.26, 0.24)))
                        p = center + off * (rng.random() ** 0.5)
                        axis = Vector((cos(az) * 0.26, sin(az) * 0.26, -0.96)).normalized()
                        mat = foliage[rng.choice((0, 1, 2)) if s_idx > 3 else rng.choice((1, 2, 3))]
                        _add_leaf_blade(m, p, axis, az, rng.uniform(0.11, 0.175), rng.uniform(0.026, 0.042), mat)
        return m

    # Broadleaf archetypes: camphor (broad dome), plane (tall airy umbrella),
    # maple (shorter layered ornamental), osmanthus (compact rounded courtyard).
    cfg = {
        "camphor": (1.15, 1.38, 13, 2.42, 2.38, 0.92, 31, (0.085, 0.145), (0.036, 0.062)),
        "plane": (1.42, 1.62, 12, 2.85, 3.35, 1.04, 28, (0.105, 0.175), (0.052, 0.088)),
        "maple": (0.86, 0.98, 11, 2.28, 1.95, 0.88, 28, (0.078, 0.132), (0.038, 0.066)),
        "osmanthus": (1.05, 1.24, 12, 1.92, 2.52, 0.84, 30, (0.075, 0.128), (0.034, 0.056)),
    }[archetype]
    foot_z, fork_dz, boughs, reach_base, rise_span, habit, leaves_per, len_rng, wid_rng = cfg
    foot = Vector((0.015, -0.03, foot_z))
    shoot(m, base, foot, trunk_r, 0.82, lime if painted else bark, 10)
    fork = foot + Vector((0.04, 0.11, fork_dz))
    shoot(m, foot, fork, trunk_r * 0.82, 0.85, bark, 10)

    for i in range(boughs):
        a = 2.39996 * i + rng.uniform(-0.24, 0.24)
        level = i / max(1, boughs - 1)
        if archetype in ("camphor", "maple"):
            reach = (reach_base * 0.74 + 0.82 * sin(pi * level) - 0.72 * level**4) * habit
        elif archetype == "plane":
            reach = (reach_base * 0.88 + 0.55 * sin(pi * level) - 0.85 * level**3) * habit
        else:
            reach = (reach_base - 1.15 * level**3) * habit
        end = fork + Vector((cos(a) * reach, sin(a) * reach, 0))
        end.z = fork.z + 1.45 + level * rise_span + rng.uniform(-0.28, 0.28)
        elbow = fork.lerp(end, 0.48) + Vector(
            (0.18 * sin(a), 0.19 * cos(a), rng.uniform(0.05, 0.52))
        )
        shoot(m, fork, elbow, 0.092, 0.72, bark)
        shoot(m, elbow, end, 0.066, 0.29, bark, 5)
        for j in range(6):
            theta = 2 * pi * j / 6 + a
            spread = 0.84 if archetype == "plane" else 0.74
            tip = end + Vector(
                (spread * cos(theta), spread * sin(theta), rng.uniform(-0.40, 0.86))
            )
            shoot(m, elbow.lerp(end, rng.uniform(0.55, 0.94)), tip, 0.025, 0.3, bark, 4)
            for _ in range(5):
                alpha = rng.random() * 2 * pi
                center = tip + Vector(
                    (0.56 * cos(alpha), 0.56 * sin(alpha), rng.uniform(-0.38, 0.38))
                )
                shoot(m, tip, center, 0.011, 0.27, bark, 3)
                for _ in range(leaves_per):
                    az = rng.random() * 2 * pi
                    rise = rng.uniform(-1, 1)
                    radial = sqrt(max(0.0, 1 - rise * rise))
                    axis = Vector((cos(az) * radial, sin(az) * radial, rise))
                    p = center + axis * (0.62 * rng.random() ** 0.38)
                    axis.z -= 0.40
                    axis.normalize()
                    mat = foliage[
                        rng.choice((0, 1, 1, 2))
                        if rise < 0.48
                        else rng.choice((1, 2, 2, 3))
                    ]
                    _add_leaf_blade(
                        m,
                        p,
                        axis,
                        az,
                        rng.uniform(*len_rng),
                        rng.uniform(*wid_rng),
                        mat,
                    )
    return m


def shrub_mesh(color, seed):
    """A metre-radius cloud of small leaves over each clipped planting core."""
    rng = random.Random(seed)
    plant = material("Spray_" + color, color, 0.58)
    shadow = material(
        "Spray_Dark_" + color, tuple(v * 0.56 for v in plant.diffuse_color[:3]), 0.64
    )
    m = Mesh()
    for _ in range(1850):
        z = rng.uniform(-0.66, 1.0)
        a = rng.uniform(0, 2 * pi)
        r = sqrt(max(0.0, 1 - z * z))
        p = Vector((r * cos(a), r * sin(a), z)) * rng.uniform(0.92, 1.14)
        axis = Vector((cos(a), sin(a), z + rng.uniform(-0.9, 0.9))).normalized()
        u = axis * rng.uniform(0.055, 0.130)
        v = Vector((-sin(a), cos(a), rng.uniform(-0.9, 0.9))) * rng.uniform(0.026, 0.058)
        m.face([p - u, p + v, p + u, p - v], plant if rng.random() < 0.66 else shadow)
    return m


def grove(points, seed, parent, shrubs, *, scales=None):
    # Photographic trees are render-only; the lighter clustered silhouettes stay interactive.
    col = bpy.data.collections.new("Canopies • Render")
    parent.children.link(col)
    col.hide_viewport = True

    # Six distinct Jiangsu/Wuxi archetypes (strictly <= 6 mesh datablocks for smoke tests).
    # Order matches season.py:autumn() mesh slots Tree, Tree.001 .. Tree.005!
    archetypes = [
        ("camphor", ("162b14", "345424", "557b2a", "96ae44"), True),
        ("pyramidal", ("203814", "466424", "729032", "a8bd4c"), False),
        ("plane", ("1a3418", "3c5c26", "658632", "9eb44a"), True),
        ("weeping", ("1f3a1c", "43682e", "6f9238", "a4ba52"), False),
        ("maple", ("3c1d14", "7c361a", "b25624", "da8532"), False),
        ("osmanthus", ("142c21", "225236", "467834", "7c9c4a"), True),
    ]
    prototypes = [
        _mesh_datablock(
            twiggy_tree(seed + k, palette, kind, painted=painted),
            "Tree" if k == 0 else f"Tree.{k:03}",
        )
        for k, (kind, palette, painted) in enumerate(archetypes)
    ]

    rng = random.Random(seed)
    for i, (x, y, z) in enumerate(points):
        # Weight lakeside weeping willows near Ming Lake & North Park water basins.
        near_lake = (
            (-105 < x < 185 and -130 < y < 120)
            or (15 < x < 180 and 195 < y < 365)
        )
        weights = (
            [24, 15, 16, 26, 6, 13]
            if near_lake
            else [28, 18, 26, 4, 5, 19]
        )
        k = rng.choices(range(6), weights)[0]
        obj = bpy.data.objects.new("Tree", prototypes[k])
        col.objects.link(obj)
        s = rng.uniform(0.80, 1.24) * (scales[i] if scales is not None else 1)
        obj.location = x, y, z
        obj.scale = s * rng.uniform(0.96, 1.08), s * rng.uniform(0.96, 1.08), s * rng.uniform(0.88, 1.12)
        obj.rotation_euler = (
            rng.uniform(-0.036, 0.036),
            rng.uniform(-0.036, 0.036),
            rng.uniform(0, 2 * pi),
        )

    # Shared shrub spray meshes, irrespective of the number of beds.
    cache = {}
    for place, scale, color in shrubs:
        if color not in cache:
            obj = shrub_mesh(color, seed + len(cache)).link("Shrub", col)
            cache[color] = obj.data
        else:
            obj = bpy.data.objects.new("Shrub", cache[color])
            col.objects.link(obj)
        obj.location = place
        obj.scale = scale
        obj.rotation_euler.z = rng.uniform(-0.25, 0.25)


def select_lod(cycles):
    detail = bpy.data.collections.get("Canopies • Render")
    if detail:
        detail.hide_render = not cycles
        for obj in bpy.data.collections["06_Foliage_Props"].objects:
            if obj.name.startswith("Trees_"):
                obj.hide_render = cycles
