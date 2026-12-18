"""Small, batched mesh primitives. Coordinates are metres; Z is always the bottom."""

import itertools
from math import cos, hypot, radians, sin

import bpy
from layout import ellipse
from mathutils import Vector


def linear(hex_color):
    def channel(i):
        v = int(hex_color[i : i + 2], 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(channel(i) for i in (0, 2, 4))


def material(name, color, rough=0.65, metallic=0):
    rgb = linear(color) if isinstance(color, str) else tuple(color[:3])
    mat = bpy.data.materials.get(name)
    if mat and all(abs(a - b) < 1e-5 for a, b in zip(mat.diffuse_color, rgb)):
        return mat
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metallic
    return mat


def offset_path(points, offset, closed=False):
    """Miter joins with a limited extension at sharp hairpins."""

    def normal(a, b):
        x, y = b[0] - a[0], b[1] - a[1]
        d = max(1e-9, hypot(x, y))
        return -y / d, x / d

    normals = [normal(a, b) for a, b in itertools.pairwise(points)]
    if closed:
        normals.append(normal(points[-1], points[0]))
    out = []
    for i, (x, y) in enumerate(points):
        a, b = normals[i - 1 if i or closed else 0], normals[min(i, len(normals) - 1)]
        scale = offset / max(0.25, 1 + a[0] * b[0] + a[1] * b[1])
        out.append((x + (a[0] + b[0]) * scale, y + (a[1] + b[1]) * scale))
    return out


class Mesh:
    def __init__(self):
        self.verts, self.faces, self.indices = [], [], []
        self.slots = {}

    def add(self, vertices, faces, mat):
        start = len(self.verts)
        self.verts.extend(vertices)
        slot = self.slots.setdefault(mat, len(self.slots))
        for face in faces:
            self.faces.append(tuple(start + i for i in face))
            self.indices.append(slot)

    def face(self, pts, mat):
        self.add(pts, [range(len(pts))], mat)

    def loft(self, bottom, top, mat):
        n = len(bottom)
        faces = [range(n - 1, -1, -1), range(n, 2 * n)]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        self.add(bottom + top, faces, mat)

    def prism(self, pts, z, height, mat):
        if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        self.loft([(x, y, z) for x, y in pts], [(x, y, z + height) for x, y in pts], mat)

    def box(self, x, y, z, w, d, h, mat, angle=0):
        c, s = cos(radians(angle)), sin(radians(angle))
        u, v, p, q = w * c / 2, w * s / 2, -d * s / 2, d * c / 2
        pts = [(x - u - p, y - v - q), (x + u - p, y + v - q), (x + u + p, y + v + q), (x - u + p, y - v + q)]
        self.loft([(a, b, z) for a, b in pts], [(a, b, z + h) for a, b in pts], mat)

    def cylinder(self, x, y, z, radius, h, mat, steps=32, top=None):
        rim = ellipse(0, 0, 1, 1, steps)
        end = radius if top is None else top
        self.loft(
            [(x + u * radius, y + v * radius, z) for u, v in rim],
            [(x + u * end, y + v * end, z + h) for u, v in rim],
            mat,
        )

    def beam(self, start, end, width, mat):
        a, b = Vector(start), Vector(end)
        q = (b - a).to_track_quat("Z", "Y")
        ring = [q @ Vector((i * width / 2, j * width / 2, 0)) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        self.loft([a + v for v in ring], [b + v for v in ring], mat)

    def line(self, points, width, z, mat, closed=False):
        n = len(points)
        left = offset_path(points, width / 2, closed)
        right = offset_path(points, -width / 2, closed)
        faces = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.append((i, i + n, j + n, j))
        self.add([(x, y, z) for x, y in left + right], faces, mat)

    def link(self, name, col=None, location=(0, 0, 0), rotation=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.verts, [], self.faces)
        for mat in self.slots:
            data.materials.append(mat)
        data.polygons.foreach_set("material_index", self.indices)
        data.update()
        obj = bpy.data.objects.new(name, data)
        (col or bpy.context.collection).objects.link(obj)
        obj.location = location
        obj.rotation_euler.z = radians(rotation)
        return obj
