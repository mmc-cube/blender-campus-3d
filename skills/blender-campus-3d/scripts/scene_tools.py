"""Framing and Blender-version differences shared by all entry points."""

from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Vector


def configure(scene, width, height, samples, cycles=False):
    if min(width, height, samples) < 1:
        raise ValueError("Resolution and samples must be positive")
    render = scene.render
    render.resolution_x, render.resolution_y = width, height
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.film_transparent = False
    if cycles:
        render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.cycles.use_adaptive_sampling = True
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = backend
            except TypeError:
                continue
            devices = prefs.get_devices_for_type(backend)
            if any(d.type == backend for d in devices):
                for d in devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                print("Cycles:", backend)
                break
        else:
            scene.cycles.device = "CPU"
    else:
        try:
            render.engine = "BLENDER_EEVEE"
        except TypeError:
            render.engine = "BLENDER_EEVEE_NEXT"  # Blender 4.5 LTS
        ee = getattr(scene, "eevee", None)
        for key, value in (("taa_render_samples", samples), ("use_raytracing", False), ("use_shadows", True)):
            if hasattr(ee, key):
                setattr(ee, key, value)


def mesh_bounds(scene):
    bpy.context.view_layer.update()
    points = [
        obj.matrix_world @ Vector(v)
        for obj in scene.objects
        if obj.type == "MESH"
        and not obj.hide_render
        and not obj.get("backdrop")
        and not any(s in obj.name.lower() for s in ("horizon", "apron"))
        for v in obj.bound_box
    ]
    if not points:
        raise ValueError("No renderable campus mesh. Load Master.blend first.")
    return tuple(x for axis in zip(*points) for x in (min(axis), max(axis)))


def camera(scene, name, azimuth=0, elevation=90, target=None, span=None, margin=1.09):
    """Orthographic span is always the horizontal extent, even for portrait output."""
    obj = scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(obj)
    if obj.type != "CAMERA":
        raise ValueError(f"Not a camera: {name}")
    cam = obj.data
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start = 0.5
    rotation = Euler((radians(90 - elevation), 0, radians(azimuth)))
    q = rotation.to_quaternion()
    if target is None:
        xmin, xmax, ymin, ymax, zmin, zmax = mesh_bounds(scene)
        edge = scene.get("campus_outline")
        if edge is None:
            edge = [(x, y) for x in (xmin, xmax) for y in (ymin, ymax)]
        pts = [q.inverted() @ Vector((x, y, z)) for x, y in edge for z in (zmin, zmax)]
        x, y, z = zip(*pts)
        target = q @ Vector([(min(v) + max(v)) / 2 for v in (x, y, z)])
        aspect = scene.render.resolution_x / scene.render.resolution_y
        span = max(max(x) - min(x), (max(y) - min(y)) * aspect) * margin
    dist = max(1500, 2 * span)
    obj.rotation_euler = rotation
    obj.location = Vector(target) + q @ Vector((0, 0, dist))
    cam.clip_end = dist * 3
    cam.ortho_scale = span
    scene.camera = obj
    return obj


def perspective(scene, view):
    """Two-point perspective. Shift the film instead of tipping the verticals."""
    eye, target = Vector(view["eye"]), Vector(view["target"])
    direction = target - eye
    cam = bpy.data.cameras.new(view["name"])
    cam.lens = view["lens_mm"]
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 0.2, 4000
    if view.get("level", True):
        cam.shift_y = (direction.z / direction.xy.length) * cam.lens / cam.sensor_width
        direction.z = 0
    obj = bpy.data.objects.new(view["name"], cam)
    scene.collection.objects.link(obj)
    obj.location = eye
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def render(scene, output):
    path = Path(output).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f"Render failed: {path}")


def save(scene, output):
    path = Path(output).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//renders/"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_end = 10000
                space.region_3d.view_distance = scene.camera.data.ortho_scale
                space.region_3d.view_perspective = "CAMERA"
                space.shading.color_type = "MATERIAL"
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True):
        raise RuntimeError(f"Could not save: {path}")
