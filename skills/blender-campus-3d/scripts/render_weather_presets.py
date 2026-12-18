"""
Blender 4.5 LTS / 5.x Campus Lighting & 4-Weather Atmosphere Preset Renderer (Phase 5).
Supports one-click rendering of:
  - sunset     : Golden-hour warm sunlight + crisp sky contrast (AgX)
  - morning    : Bright clear morning daylight
  - snow       : Procedural upward-normal snow shader overlay on roofs/grounds/foliage
  - rain_night : Deep rainy night sky + wet reflective roads + warm glowing building windows

Usage:
  blender --background build/models/Master.blend --python skills/blender-campus-3d/scripts/render_weather_presets.py -- \
    --out-dir build/renders --presets sunset,morning,snow,rain_night --width 1920 --height 1080
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import select_lod
from scene_tools import camera, configure, render
from season import autumn, twilight
from surfaces import daylight


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(
        description="Render 3D campus in 4 lighting/weather presets."
    )
    p.add_argument("--out-dir", required=True, help="Directory to save rendered PNGs")
    p.add_argument(
        "--presets",
        default="sunset,morning,snow,rain_night",
        help="Comma-separated presets",
    )
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument(
        "--camera",
        default="",
        help="Optional existing camera object name; auto-frames if omitted",
    )
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument(
        "--views",
        default="",
        help="Additional named views in the morning pass, with per-camera lighting overrides",
    )
    return p.parse_args(argv)


def ensure_camera(scene, cam_name):
    if not cam_name:
        return camera(scene, "Cam_Phase5_Preset", -21, 42)
    obj = scene.objects.get(cam_name)
    if obj is None or obj.type != "CAMERA":
        raise ValueError(f"Unknown camera: {cam_name}")
    scene.camera = obj
    return obj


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
    lobj.rotation_euler = (
        Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    )
    scene.collection.objects.link(lobj)
    return lobj


def color_management(scene, exposure):
    bpy.context.view_layer.material_override = None
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = exposure


def world_nodes(world):
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    return (
        nt,
        nt.nodes.new("ShaderNodeOutputWorld"),
        nt.nodes.new("ShaderNodeBackground"),
    )


def set_sky_world(
    scene,
    elevation_deg: float,
    rotation_deg: float,
    strength: float,
    aerosol: float = 0.8,
):
    world = scene.world or bpy.data.worlds.new("CampusPresetWorld")
    scene.world = world
    nt, out_n, bg_n = world_nodes(world)
    sky_n = nt.nodes.new("ShaderNodeTexSky")
    types = sky_n.bl_rna.properties["sky_type"].enum_items.keys()
    sky_n.sky_type = (
        "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in types else "NISHITA"
    )
    # The separate SUN controls direction, intensity and shadow softness.
    if hasattr(sky_n, "sun_disc"):
        sky_n.sun_disc = False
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
    nt, out_n, bg_n = world_nodes(world)
    bg_n.inputs["Color"].default_value = color_rgba
    bg_n.inputs["Strength"].default_value = strength
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])


def apply_snow_materials():
    """Procedurally coat upward-facing roofs, grounds, and foliage with snow (skipping glass/signs)."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        name_l = mat.name.lower()
        if any(
            k in name_l
            for k in (
                "glass",
                "window",
                "lens",
                "glow",
                "sign",
                "emit",
                "studio",
                "water",
                "base_",
            )
        ):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue

        is_horizontal = any(
            k in name_l
            for k in (
                "grass",
                "lawn",
                "turf",
                "roof",
                "plaza",
                "road",
                "asphalt",
                "pave",
                "sidewalk",
                "concrete",
                "ground",
            )
        )
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.clamp = True
        map_r.inputs["From Min"].default_value = 0.28 if is_horizontal else 0.52
        map_r.inputs["From Max"].default_value = 0.60 if is_horizontal else 0.78
        nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])

        # MixRGB has unambiguous color sockets on both 4.5 and 5.x.
        mix_col = nt.nodes.new("ShaderNodeMixRGB")
        mix_col.inputs[2].default_value = (0.91, 0.94, 0.98, 1)
        if any(k in name_l for k in ("road", "sidewalk", "plaza", "track", "turf")):
            map_r.inputs["To Max"].default_value = 0.34
        base_in = bsdf.inputs["Base Color"]
        if base_in.is_linked:
            nt.links.new(base_in.links[0].from_socket, mix_col.inputs[1])
        else:
            mix_col.inputs[1].default_value = base_in.default_value
        nt.links.new(map_r.outputs["Result"], mix_col.inputs[0])
        nt.links.new(mix_col.outputs[0], base_in)


def apply_rain_night_materials():
    """Make roads/plazas wet-reflective and illuminate building windows with warm interior glow."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        name_l = mat.name.lower()
        bsdf = next(
            (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None
        )
        if not bsdf:
            continue
        if "glass_smoke" in name_l:
            continue
        if any(k in name_l for k in ("glass", "window", "sign", "lamp")):
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.42, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = (
                    11 if "lamp" in name_l else 1.35
                )
        elif any(
            k in name_l
            for k in ("road", "asphalt", "plaza", "pave", "sidewalk", "concrete")
        ):
            bsdf.inputs["Roughness"].default_value = 0.14
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.65


def surface_details(preset):
    studio = bpy.data.materials.get("Studio")
    if studio and studio.node_tree:
        colors = {
            "morning": (0.29, 0.46, 0.56),
            "sunset": (0.56, 0.32, 0.23),
            "snow": (0.076, 0.145, 0.22),
            "rain_night": (0.028, 0.065, 0.125),
        }
        shader = next(n for n in studio.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = (*colors[preset], 1)
    water = bpy.data.materials.get("Water")
    if water and water.node_tree:
        nt = water.node_tree
        shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        if shader.inputs["Normal"].is_linked:
            return
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.84
        noise.inputs["Detail"].default_value = 5.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.29
        bump.inputs["Distance"].default_value = 0.078
        nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def lighting(scene, preset, width, height, samples, cycles=False):
    configure(scene, width, height, samples, cycles)
    select_lod(cycles)
    clear_lights()
    surface_details("morning" if preset in ("autumn", "twilight", "west") else preset)
    if preset == "west":
        # Broad afternoon key and diffuse plaza bounce for the recessed entrance.
        daylight(scene)
        color_management(scene, exposure=0.09)
        add_sun(scene, "WestKey", 2.12, (1, 0.92, 0.81), 17, (0.85, 0.23, -0.42))
        add_sun(scene, "DiffuseFill", 1.26, (1, 0.92, 0.86), 34, (0.89, -0.43, -0.07))
    elif preset == "twilight":
        twilight(scene)
        color_management(scene, exposure=0.16)
        add_sun(scene, "BlueHour", 0.73, (0.49, 0.66, 1), 4, (-0.44, 0.41, -0.7))
    elif preset == "autumn":
        autumn(proxies=not cycles)
        daylight(scene)
        color_management(scene, exposure=-0.35)
        add_sun(scene, "Amber", 7.6, (1, 0.795, 0.53), 2.15, (-0.84, 0.56, -0.51))
    elif preset == "sunset":
        color_management(scene, exposure=-0.36)
        set_sky_world(
            scene, elevation_deg=11.0, rotation_deg=72.0, strength=0.24, aerosol=1.35
        )
        add_sun(scene, "SunsetKey", 7.9, (1.0, 0.46, 0.17), 2.9, (0.78, 0.48, -0.28))
        add_sun(scene, "SunsetFill", 0.75, (0.48, 0.66, 1.0), 5.0, (0.65, -0.55, -0.52))
    elif preset == "morning":
        color_management(scene, exposure=-0.26)
        scene.world = scene.world or bpy.data.worlds.new("CampusDaylight")
        if scene.world.node_tree is None:
            scene.world.use_nodes = True
        daylight(scene)
        add_sun(
            scene, "MorningKey", 7.14, (1.0, 0.913, 0.773), 0.83, (-0.76, 0.73, -0.65)
        )
    elif preset == "snow":
        apply_snow_materials()
        color_management(scene, exposure=-0.82)
        set_sky_world(
            scene, elevation_deg=24.0, rotation_deg=48.0, strength=0.50, aerosol=0.65
        )
        add_sun(scene, "SnowKey", 3.6, (0.94, 0.97, 1.0), 2.5, (-0.52, 0.62, -0.58))
        add_sun(scene, "SnowFill", 1.15, (0.76, 0.88, 1.0), 6.0, (0.58, -0.50, -0.64))
    elif preset == "rain_night":
        apply_rain_night_materials()
        color_management(scene, exposure=0.14)
        set_solid_world(scene, (0.018, 0.032, 0.068, 1.0), strength=0.55)
        add_sun(scene, "MoonKey", 1.04, (0.38, 0.59, 1.0), 4.5, (-0.45, 0.55, -0.70))
    else:
        raise ValueError(f"Unknown preset: {preset}")


def main():
    args = parse_args()
    presets = [p.strip() for p in args.presets.split(",") if p.strip()]
    if not presets or set(presets) - {"morning", "sunset", "snow", "rain_night"}:
        raise ValueError(f"Invalid presets: {presets}")
    blend_path = bpy.data.filepath
    if not blend_path:
        raise ValueError("Load a saved Master.blend before rendering presets.")
    out = Path(args.out_dir).resolve()
    for idx, preset in enumerate(presets):
        if idx:
            bpy.ops.wm.open_mainfile(filepath=blend_path)
        scene = bpy.context.scene
        lighting(
            scene,
            preset,
            args.width,
            args.height,
            args.samples,
            args.engine == "cycles",
        )
        ensure_camera(scene, args.camera)
        render(scene, out / f"campus_{preset}.png")
        if preset == "morning":
            current = preset
            for view in filter(None, map(str.strip, args.views.split(","))):
                study = ensure_camera(scene, view).get("campus_lighting", "morning")
                if current != study:
                    bpy.ops.wm.open_mainfile(filepath=blend_path)
                    scene = bpy.context.scene
                    lighting(
                        scene,
                        study,
                        args.width,
                        args.height,
                        args.samples,
                        args.engine == "cycles",
                    )
                    ensure_camera(scene, view)
                    current = study
                render(scene, out / f"detail_{view}.png")


if __name__ == "__main__":
    main()
