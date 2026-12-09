"""
Blender 5.3+ Campus Lighting & 4-Weather Atmosphere Preset Renderer (Phase 5).
Supports one-click rendering of:
  - sunset     : Golden-hour warm sunlight + crisp sky contrast (AgX)
  - morning    : Bright clear morning daylight
  - snow       : Procedural upward-normal snow shader overlay on roofs/grounds/foliage
  - rain_night : Deep rainy night sky + wet reflective roads + warm glowing building windows

Usage:
  blender --background build/Master.blend --python scripts/render_weather_presets.py -- \
    --out-dir build/renders --presets sunset,morning,snow,rain_night --width 1920 --height 1080
"""
import argparse
import math
import os
import sys
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Render 3D campus in 4 lighting/weather presets.")
    p.add_argument("--out-dir", required=True, help="Directory to save rendered PNGs")
    p.add_argument("--presets", default="sunset,morning,snow,rain_night", help="Comma-separated presets")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--camera", default="", help="Optional existing camera object name; auto-frames if omitted")
    return p.parse_args(argv)


def scene_bounds():
    xs, ys, zs = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        name_l = o.name.lower()
        if "horizon" in name_l or "apron" in name_l:
            continue
        pts = [o.matrix_world @ Vector(b) for b in o.bound_box]
        bxs = [p.x for p in pts]
        bys = [p.y for p in pts]
        if (max(bxs) - min(bxs)) > 1500.0 or (max(bys) - min(bys)) > 1500.0:
            continue
        xs.extend(bxs)
        ys.extend(bys)
        zs.extend(p.z for p in pts)
    if not xs:
        return -150.0, 150.0, -150.0, 150.0, 0.0, 30.0
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def ensure_camera(scene, cam_name: str):
    if cam_name and bpy.data.objects.get(cam_name):
        scene.camera = bpy.data.objects[cam_name]
        return scene.camera

    xmin, xmax, ymin, ymax, zmin, zmax = scene_bounds()
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    span = max(xmax - xmin, ymax - ymin, 120.0)

    cam_data = bpy.data.cameras.new("Cam_Phase5_Preset")
    cam_data.lens = 32.0
    cam_data.clip_start = 0.5
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Cam_Phase5_Preset", cam_data)
    loc = Vector((cx, ymin - span * 0.62, zmin + span * 0.42))
    tgt = Vector((cx, cy, zmin + (zmax - zmin) * 0.25))
    cam_obj.location = loc
    cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def clear_lights():
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)


def add_sun(scene, name, energy, color, angle_deg, direction):
    ldata = bpy.data.lights.new(name, type="SUN")
    ldata.energy = energy
    ldata.color = color
    ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lobj)
    return lobj


def setup_eevee(scene, width: int, height: int, samples: int, exposure: float):
    bpy.context.view_layer.material_override = None
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    ee = scene.eevee
    ee.taa_render_samples = samples
    if hasattr(ee, "use_shadows"):
        ee.use_shadows = True
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = False

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure


def set_sky_world(scene, elevation_deg: float, rotation_deg: float, strength: float, aerosol: float = 0.8):
    world = scene.world or bpy.data.worlds.new("CampusPresetWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    bg_n = nt.nodes.new("ShaderNodeBackground")
    sky_n = nt.nodes.new("ShaderNodeTexSky")
    sky_n.sky_type = "MULTIPLE_SCATTERING"
    sky_n.sun_disc = True
    sky_n.sun_elevation = math.radians(elevation_deg)
    sky_n.sun_rotation = math.radians(rotation_deg)
    if hasattr(sky_n, "aerosol_density"):
        sky_n.aerosol_density = aerosol
    bg_n.inputs["Strength"].default_value = strength
    nt.links.new(sky_n.outputs["Color"], bg_n.inputs["Color"])
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])


def set_solid_world(scene, color_rgba, strength: float):
    world = scene.world or bpy.data.worlds.new("CampusPresetWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = color_rgba
    bg_n.inputs["Strength"].default_value = strength
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])


def apply_snow_materials():
    """Procedurally coat upward-facing roofs, grounds, and foliage with snow (skipping glass/signs)."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        name_l = mat.name.lower()
        if any(k in name_l for k in ("glass", "window", "lens", "glow", "sign", "emit")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue

        is_horizontal = any(
            k in name_l
            for k in ("grass", "lawn", "turf", "roof", "plaza", "road", "asphalt", "pave", "sidewalk", "concrete", "ground")
        )
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.clamp = True
        map_r.inputs["From Min"].default_value = 0.28 if is_horizontal else 0.52
        map_r.inputs["From Max"].default_value = 0.60 if is_horizontal else 0.78
        nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])

        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        mix_col.inputs["B"].default_value = (0.91, 0.94, 0.98, 1.0)
        base_in = bsdf.inputs["Base Color"]
        if base_in.is_linked:
            nt.links.new(base_in.links[0].from_socket, mix_col.inputs["A"])
        else:
            mix_col.inputs["A"].default_value = tuple(base_in.default_value)
        nt.links.new(map_r.outputs["Result"], mix_col.inputs["Factor"])
        nt.links.new(mix_col.outputs["Result"], base_in)


def apply_rain_night_materials():
    """Make roads/plazas wet-reflective and illuminate building windows with warm interior glow."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        name_l = mat.name.lower()
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if any(k in name_l for k in ("glass", "window")):
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.42, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 3.2
        elif any(k in name_l for k in ("road", "asphalt", "plaza", "pave", "sidewalk", "concrete")):
            bsdf.inputs["Roughness"].default_value = 0.14
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.65


def render_preset(scene, preset: str, out_path: str, width: int, height: int, samples: int):
    clear_lights()
    if preset == "sunset":
        setup_eevee(scene, width, height, samples, exposure=-0.95)
        set_sky_world(scene, elevation_deg=11.0, rotation_deg=72.0, strength=0.65, aerosol=1.35)
        add_sun(scene, "SunsetKey", 5.2, (1.0, 0.72, 0.44), 1.6, (-0.78, 0.48, -0.39))
        add_sun(scene, "SunsetFill", 0.75, (0.48, 0.66, 1.0), 5.0, (0.65, -0.55, -0.52))
    elif preset == "morning":
        setup_eevee(scene, width, height, samples, exposure=-1.05)
        set_sky_world(scene, elevation_deg=36.0, rotation_deg=60.0, strength=0.72, aerosol=0.55)
        add_sun(scene, "MorningKey", 4.3, (1.0, 0.97, 0.91), 1.2, (-0.58, 0.56, -0.59))
        add_sun(scene, "MorningFill", 0.90, (0.68, 0.86, 1.0), 4.0, (0.62, -0.52, -0.55))
    elif preset == "snow":
        apply_snow_materials()
        setup_eevee(scene, width, height, samples, exposure=-1.10)
        set_sky_world(scene, elevation_deg=24.0, rotation_deg=48.0, strength=0.78, aerosol=0.65)
        add_sun(scene, "SnowKey", 3.6, (0.94, 0.97, 1.0), 2.5, (-0.52, 0.62, -0.58))
        add_sun(scene, "SnowFill", 1.15, (0.76, 0.88, 1.0), 6.0, (0.58, -0.50, -0.64))
    elif preset == "rain_night":
        apply_rain_night_materials()
        setup_eevee(scene, width, height, samples, exposure=-0.35)
        set_solid_world(scene, (0.018, 0.032, 0.068, 1.0), strength=0.55)
        add_sun(scene, "MoonKey", 0.55, (0.48, 0.64, 0.98), 4.5, (-0.45, 0.55, -0.70))
    else:
        raise ValueError(f"Unknown preset: {preset}")

    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered preset '{preset}' -> {out_path}")


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    presets = [p.strip() for p in args.presets.split(",") if p.strip()]
    blend_path = bpy.data.filepath

    # Non-destructive presets first; reload clean Master.blend before destructive shader overrides (snow/rain_night)
    destructive = {"snow", "rain_night"}
    for idx, preset in enumerate(presets):
        if idx > 0 and blend_path and (preset in destructive or presets[idx - 1] in destructive):
            bpy.ops.wm.open_mainfile(filepath=blend_path)
        scene = bpy.context.scene
        ensure_camera(scene, args.camera)
        out_path = os.path.join(args.out_dir, f"campus_{preset}.png")
        render_preset(scene, preset, out_path, args.width, args.height, args.samples)


if __name__ == "__main__":
    main()
