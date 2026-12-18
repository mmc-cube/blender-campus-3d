"""Deterministic linked broadleaf trees. Render meshes never enter the mobile GLB."""

import random
from math import cos, pi, sin, sqrt

import bpy
from geometry import Mesh, material
from mathutils import Vector


def shoot(m, a, b, r, taper, mat, sides=6):
    rotation = (b - a).to_track_quat("Z", "Y")
    v = [rotation @ Vector((cos(i * 2 * pi / sides), sin(i * 2 * pi / sides), 0)) for i in range(sides)]
    m.loft([a + r * p for p in v], [b + taper * r * p for p in v], mat)


def twiggy_tree(seed, greens, habit):
    rng = random.Random(seed)
    m = Mesh()
    bark = material("Bark", "514437")
    lime = material("Bark_Limewash", "d3d3c8")
    foliage = [material("Leaf_" + color, color, 0.75) for color in greens]
    base = Vector((0, 0, 0))
    foot = Vector((0.015, -0.03, 1.14))
    shoot(m, base, foot, 0.192, 0.81, lime, 10)
    fork = foot + Vector((0.04, 0.12, 1.38))
    shoot(m, foot, fork, 0.157, 0.85, bark, 10)
    # Thirty to fifty sprays per bough. The same six meshes are shared across the campus.
    for i in range(13):
        a = 2.4 * i + rng.uniform(-0.24, 0.24)
        level = i / 12
        end = fork + Vector((cos(a), sin(a), 0)) * ((2.05 - 1.28 * level**3) * habit)
        end.z = 4.12 + level * 3.58 + rng.uniform(-0.3, 0.3)
        elbow = fork.lerp(end, 0.48) + Vector((0.18 * sin(a), 0.19 * cos(a), rng.uniform(0.03, 0.55)))
        shoot(m, fork, elbow, 0.096, 0.72, bark)
        shoot(m, elbow, end, 0.07, 0.29, bark, 5)
        for j in range(7):
            theta = 2 * pi * j / 7 + a
            tip = end + Vector((0.77 * cos(theta), 0.77 * sin(theta), rng.uniform(-0.46, 0.93)))
            shoot(m, elbow.lerp(end, rng.uniform(0.56, 0.95)), tip, 0.027, 0.3, bark, 4)
            for _ in range(5):
                alpha = rng.random() * 2 * pi
                center = tip + Vector((0.57 * cos(alpha), 0.57 * sin(alpha), rng.uniform(-0.45, 0.42)))
                shoot(m, tip, center, 0.011, 0.27, bark, 3)
                for _ in range(33):
                    az = rng.random() * 2 * pi
                    rise = rng.uniform(-1, 1)
                    radial = sqrt(1 - rise * rise)
                    axis = Vector((cos(az) * radial, sin(az) * radial, rise))
                    p = center + axis * (0.64 * rng.random() ** 0.38)
                    axis.z -= 0.42
                    axis.normalize()
                    u = axis * rng.uniform(0.085, 0.151)
                    v = Vector((-sin(az), cos(az), rng.uniform(-0.75, 0.75))) * rng.uniform(0.034, 0.063)
                    mat = foliage[rng.choice((0, 1, 1, 2)) if rise < 0.48 else rng.choice((1, 2, 2, 3))]
                    m.face([p - u, p + v, p + u, p - v], mat)
    return m


def shrub_mesh(color, seed):
    """A metre-radius cloud of small leaves over each clipped planting core."""
    rng = random.Random(seed)
    plant = material("Spray_" + color, color, 0.77)
    shadow = material("Spray_Dark_" + color, tuple(v * 0.58 for v in plant.diffuse_color[:3]), 0.8)
    m = Mesh()
    for _ in range(1700):
        z = rng.uniform(-0.64, 1)
        a = rng.uniform(0, 2 * pi)
        r = sqrt(1 - z * z)
        p = Vector((r * cos(a), r * sin(a), z)) * rng.uniform(0.945, 1.136)
        axis = Vector((cos(a), sin(a), z + rng.uniform(-1, 1))).normalized()
        u = axis * rng.uniform(0.06, 0.135)
        v = Vector((-sin(a), cos(a), rng.uniform(-1, 1))) * rng.uniform(0.028, 0.06)
        m.face([p - u, p + v, p + u, p - v], plant if rng.random() < 0.64 else shadow)
    return m


def grove(points, seed, parent, shrubs):

    # Photographic trees are render-only; the lighter clustered silhouettes stay interactive.
    col = bpy.data.collections.new("Canopies • Render")
    parent.children.link(col)
    col.hide_viewport = True
    palettes = [
        ("182e12", "395721", "608127", "a6b948"),
        ("223912", "4a6426", "7e9836", "a4bb52"),
        ("112c1a", "254822", "48702f", "90a737"),
        ("27350e", "556c12", "849730", "d1bd4d"),
        ("402a12", "7c451c", "b56b26", "dd9535"),
        ("142e23", "23573a", "4e8035", "83a150"),
    ]
    rng = random.Random(seed)
    prototypes = {}
    for x, y, z in points:
        k = rng.choices(range(6), [24, 24, 24, 12, 3, 13])[0]
        if k not in prototypes:
            obj = twiggy_tree(seed + k, palettes[k], rng.uniform(0.83, 1.1)).link("Tree", col)
            prototypes[k] = obj.data
        else:
            obj = bpy.data.objects.new("Tree", prototypes[k])
            col.objects.link(obj)
        s = rng.uniform(0.89, 1.19)
        obj.location = x, y, z
        obj.scale = s * 1.04, s * 1.06, s * rng.uniform(0.91, 1.1)
        obj.rotation_euler.z = rng.uniform(0, 2 * pi)

    # Only six shrub meshes, irrespective of the number of beds.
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
