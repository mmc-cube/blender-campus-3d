"""Check a built Wuxi master against three fixed photo frames, without the photos.

blender -b --factory-startup --python-exit-code 1 -P tests/library_projection.py -- build/models/Master.blend
See examples/wuxi/实景校核.md for crops and limitations. This checks the actual
mesh, not the layout parameters. It neither changes a camera nor saves the file.
"""

import json
import math
import sys
from pathlib import Path
from statistics import mean

import bpy
from mathutils import Vector


def check_frame(lib, view):
    width, height = view["size"]
    sx, sy = view["shift"]
    cx, cy = width * (0.5 - sx), height / 2 + width * sy
    focal = width * view["lens_mm"] / 36
    eye = Vector(view["eye"])
    forward = (Vector(view["target"]) - eye).normalized()
    up = Vector((0, 0, 1))
    right = forward.cross(up).normalized()
    inverse = lib.matrix_world.inverted()
    origin = inverse @ eye
    basis = inverse.to_3x3()
    forward = basis @ (forward * focal)
    up, right = basis @ up, basis @ right
    materials = [m.name for m in lib.data.materials]
    faces = lib.data.polygons

    def sample(x, y):
        ray = forward + (x + 0.5 - cx) * right + (cy - y - 0.5) * up
        hit, _, _, face = lib.ray_cast(origin, ray.normalized())
        return materials[faces[face].material_index] if hit else None

    # The high arch is below the lowest fascia. Follow its upper edge, not
    # whichever pixel in the glass happens to be nearest to a control point.
    window = {
        "Copper_Shade",
        "Glass_Smoke",
        "Glass_Clear",
        "Glass_Lake",
        "Aluminium",
        "Glass_Azure",
        "Library_Lake_Doors",
        "Library_Frame",
        "Stainless",
    }
    points = view["arch"]
    columns = {u for x, _ in points for u in range(x - 48, x + 49)}
    bottom = min(height, max(y for _, y in points) + 64)
    contour = []
    for x in columns:
        for y in range(view["arch_start"], bottom):
            if sample(x, y) in window:
                contour.append((x, y))
                break
    if not contour:
        raise AssertionError("No lake arch visible below the first fascia")
    arch = [min(math.dist(p, q) for q in contour) for p in points]
    sides = []
    for i, (x, y) in enumerate(view["sides"]):
        row = range(width) if i % 2 == 0 else reversed(range(width))
        edge = next(u for u in row if sample(u, y))
        sides.append(edge - x)
    tip = view["tip"]
    tip_error = None
    if tip:
        x, y = tip
        top = next(
            v for v in range(height) if any(sample(u, v) for u in range(x - 25, x + 26))
        )
        tip_error = top - y
    return mean(arch), sides, tip_error


def main():
    if "--" not in sys.argv:
        raise SystemExit("Pass -- path/to/Master.blend")
    path = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True)
    frames = json.loads(Path(__file__).with_name("library_views.json").read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.view_layer.update()
    lib = bpy.context.scene.objects["LIB"]
    failures = []
    for name, view in frames.items():
        arch, sides, tip = check_frame(lib, view)
        side = mean(map(abs, sides))
        print(f"{name}: arch={arch:.2f}px side={side:.2f}px dx={sides} tip_dy={tip}")
        # Regression limits for these particular crops, not a survey tolerance.
        if arch > 10 or side > 25 or (tip is not None and abs(tip) > 10):
            failures.append(name)
    if failures:
        raise AssertionError(f"Recheck projected library geometry: {failures}")
    print("LIBRARY_PROJECTION_OK")


if __name__ == "__main__":
    main()
