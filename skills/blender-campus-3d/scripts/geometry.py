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
        self.loft(
            [(x, y, z) for x, y in pts], [(x, y, z + height) for x, y in pts], mat
        )

    def box(self, x, y, z, w, d, h, mat, angle=0):
        c, s = cos(radians(angle)), sin(radians(angle))
        u, v, p, q = w * c / 2, w * s / 2, -d * s / 2, d * c / 2
        pts = [
            (x - u - p, y - v - q),
            (x + u - p, y + v - q),
            (x + u + p, y + v + q),
            (x - u + p, y - v + q),
        ]
        self.loft([(a, b, z) for a, b in pts], [(a, b, z + h) for a, b in pts], mat)

    def cylinder(self, x, y, z, radius, h, mat, steps=32, top=None):
        rim = ellipse(0, 0, 1, 1, steps)
        end = radius if top is None else top
        self.loft(
            [(x + u * radius, y + v * radius, z) for u, v in rim],
            [(x + u * end, y + v * end, z + h) for u, v in rim],
            mat,
        )

    def beam(self, start, end, width, mat, *, floor=None):
        a, b = Vector(start), Vector(end)
        q = (b - a).to_track_quat("Z", "Y")
        ring = [
            q @ Vector((i * width / 2, j * width / 2, 0))
            for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        near, far = [a + v for v in ring], [b + v for v in ring]
        if floor is not None:
            # An inclined mullion has a sloped end cut. Intersect its four
            # longitudinal edges with the sill instead of lifting the frame.
            for i, (u, v) in enumerate(zip(near, far)):
                if u.z < floor < v.z:
                    near[i] = u.lerp(v, (floor - u.z) / (v.z - u.z))
                elif v.z < floor < u.z:
                    far[i] = v.lerp(u, (floor - v.z) / (u.z - v.z))
                elif max(u.z, v.z) <= floor:
                    raise ValueError("Beam does not clear sill")
        self.loft(near, far, mat)

    def returning_walk(self, points, width, z, mat, base):
        """A path around an island returning to an earlier junction in its stem."""
        k = points.index(points[-1])
        prev, joint, nxt = points[k - 1 : k + 2]
        tail = points[-2]
        # The stem and loop share three miter vertices. Rounding the endpoint
        # to an estimated kerb coordinate either leaves a slit or overlaps it.
        cross = (nxt[0] - joint[0]) * (tail[1] - joint[1]) - (nxt[1] - joint[1]) * (
            tail[0] - joint[0]
        )
        inner = 1 if cross < 0 else 0
        offsets = (width / 2, -width / 2)
        n = len(points) - 1
        xy = offset_path(points, offsets[0])[:-1] + offset_path(points, offsets[1])[:-1]
        outgoing = inner * n + k
        opposite = (1 - inner) * n + k
        xy[outgoing] = offset_path((tail, joint, nxt), offsets[inner])[1]
        incoming = len(xy)
        xy.append(offset_path((prev, joint, tail), offsets[inner])[1])

        left, right = (incoming, outgoing) if inner else (outgoing, incoming)
        faces = [(opposite, left, right)]
        for i in range(n):
            end = [i + 1, n + i + 1]
            if i + 1 == k:
                end[inner] = incoming
            if i + 1 == n:
                end = [left, right]
            faces.append((i, n + i, end[1], end[0]))
        # Extrude only the outside boundary, including the inside of the loop.
        edges = {(a, b) for f in faces for a, b in zip(f, f[1:] + f[:1])}
        m = len(xy)
        for a, b in sorted(edges):
            if (b, a) not in edges:
                faces.append((a + m, b + m, b, a))
        self.add([(*pt, h) for h in (z, base) for pt in xy], faces, mat)

    def line(self, points, width, z, mat, closed=False, *, base=None, gaps=()):
        """Flat paint by default. Pavement gets side faces down to its bed."""
        n = len(points)
        left = offset_path(points, width / 2, closed)
        right = offset_path(points, -width / 2, closed)
        for i in gaps:
            # Stop at the square end of the actual bridge, not a miter across it.
            for edge, offset in ((left, width / 2), (right, -width / 2)):
                edge[i : i + 2] = offset_path(points[i : i + 2], offset)
        verts = [(x, y, z) for x, y in left + right]
        if base is not None:
            verts.extend((x, y, base) for x, y in left + right)
        faces = []
        for i in range(n if closed else n - 1):
            if i in gaps:
                continue
            j = (i + 1) % n
            faces.append((i, i + n, j + n, j))
            if base is not None:
                faces.append((2 * n + j, 2 * n + i, i, j))
                faces.append((3 * n + i, 3 * n + j, n + j, n + i))
                if not closed and (not i or i - 1 in gaps):
                    faces.append((2 * n + i, 3 * n + i, n + i, i))
                if not closed and (j == n - 1 or j in gaps):
                    faces.append((3 * n + j, 2 * n + j, j, n + j))
        if faces:
            self.add(verts, faces, mat)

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
