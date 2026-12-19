"""
Blender 4.5 LTS / 5.x Campus Lighting & 4-Weather Atmosphere Preset Renderer (Phase 5).
Supports one-click rendering of:
  - sunset     : Golden-hour warm sunlight + cool sky fill + subtle dusk studio backdrop (AgX)
  - morning    : Bright clear Jiangnan morning daylight
  - snow       : Procedural noise-broken snow drifts on roofs/grounds/foliage + cozy window hints
  - rain_night : Moonlit night gradient + wet rain-puddle reflective roads + randomized glowing rooms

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
from season import apply_window_glow, autumn, twilight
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


def add_point(scene, name, location, energy, color, radius=1.2):
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = location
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


def set_night_world(scene):
    """Deep moonlit indigo night sky gradient so water & wet roads catch subtle sky tone."""
    world = scene.world or bpy.data.worlds.new("CampusPresetWorld")
    scene.world = world
    nt, out_n, bg_n = world_nodes(world)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c = ramp.color_ramp
    c.elements[0].position = 0.0
    c.elements[0].color = (0.042, 0.068, 0.135, 1.0)
    c.elements[1].position = 0.55
    c.elements[1].color = (0.008, 0.016, 0.042, 1.0)
    c.elements.new(0.18).color = (0.020, 0.038, 0.085, 1.0)
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    bg_n.inputs["Strength"].default_value = 0.65
    nt.links.new(ramp.outputs["Color"], bg_n.inputs["Color"])
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])


def apply_sunset_window_hints():
    """Subtle early-dusk room warmth on interior windows (leaves Sign_* untouched)."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        base_name = mat.name.split(".")[0]
        if base_name in ("Glass_Smoke", "Balcony_Glass"):
            continue
        if base_name.startswith("Glass_") or base_name in ("Mei_Glass", "Hall_Glazing"):
            apply_window_glow(
                mat,
                warm_color=(1.0, 0.68, 0.30, 1.0),
                cool_color=(1.0, 0.82, 0.56, 1.0),
                occupancy_min=0.52,
                occupancy_max=0.92,
                min_strength=0.0,
                max_strength=0.52,
            )


def apply_snow_materials():
    """Noise-broken winter snow drifts on roofs/grounds/foliage + cozy warm window hints."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        base_name = mat.name.split(".")[0]
        name_l = base_name.lower()
        bsdf = next(
            (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None
        )
        if not bsdf:
            continue
        if base_name not in ("Glass_Smoke", "Balcony_Glass") and (
            base_name.startswith("Glass_") or base_name in ("Mei_Glass", "Hall_Glazing")
        ):
            apply_window_glow(
                mat,
                warm_color=(1.0, 0.72, 0.36, 1.0),
                cool_color=(1.0, 0.86, 0.64, 1.0),
                occupancy_min=0.58,
                occupancy_max=0.94,
                min_strength=0.0,
                max_strength=0.55,
            )
            continue
        if any(
            k in name_l
            for k in (
                "glass",
                "window",
                "lens",
                "glow",
                "sign",
                "boulder_text",
                "emit",
                "studio",
                "water",
                "base_",
                "lamp",
            )
        ):
            continue

        nt = mat.node_tree
        is_cleared = any(
            k in name_l for k in ("road", "sidewalk", "plaza", "track", "pave", "asphalt")
        )
        is_horizontal = is_cleared or any(
            k in name_l for k in ("grass", "lawn", "turf", "roof", "concrete", "ground")
        )

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        # Organic wind-drift noise so cleared paths and snowbanks have natural contrast.
        drift = nt.nodes.new("ShaderNodeTexNoise")
        drift.inputs["Scale"].default_value = 0.08 if is_horizontal else 0.35
        drift.inputs["Detail"].default_value = 4.0
        nt.links.new(geom.outputs["Position"], drift.inputs["Vector"])

        drift_bias = nt.nodes.new("ShaderNodeMapRange")
        drift_bias.clamp = True
        drift_bias.inputs["From Min"].default_value = 0.25
        drift_bias.inputs["From Max"].default_value = 0.78
        drift_bias.inputs["To Min"].default_value = -0.18 if is_cleared else -0.10
        drift_bias.inputs["To Max"].default_value = 0.16 if is_cleared else 0.12
        nt.links.new(drift.outputs["Fac"], drift_bias.inputs["Value"])

        up_mod = nt.nodes.new("ShaderNodeMath")
        up_mod.operation = "ADD"
        nt.links.new(sep.outputs["Z"], up_mod.inputs[0])
        nt.links.new(drift_bias.outputs["Result"], up_mod.inputs[1])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.clamp = True
        map_r.inputs["From Min"].default_value = 0.34 if is_horizontal else 0.56
        map_r.inputs["From Max"].default_value = 0.66 if is_horizontal else 0.82
        map_r.inputs["To Max"].default_value = 0.26 if is_cleared else 0.94
        nt.links.new(up_mod.outputs[0], map_r.inputs["Value"])

        mix_col = nt.nodes.new("ShaderNodeMixRGB")
        mix_col.inputs[2].default_value = (0.90, 0.94, 0.99, 1.0)
        base_in = bsdf.inputs["Base Color"]
        if base_in.is_linked:
            nt.links.new(base_in.links[0].from_socket, mix_col.inputs[1])
        else:
            mix_col.inputs[1].default_value = base_in.default_value
        nt.links.new(map_r.outputs["Result"], mix_col.inputs[0])
        nt.links.new(mix_col.outputs[0], base_in)

        # Crisp frosty snow roughness + light specular coat on snow-covered areas.
        rough_in = bsdf.inputs["Roughness"]
        r_mix = nt.nodes.new("ShaderNodeMixRGB")
        r_mix.inputs[2].default_value = (0.44, 0.44, 0.44, 1.0)
        if rough_in.is_linked:
            nt.links.new(rough_in.links[0].from_socket, r_mix.inputs[1])
        else:
            rv = float(rough_in.default_value)
            r_mix.inputs[1].default_value = (rv, rv, rv, 1.0)
        nt.links.new(map_r.outputs["Result"], r_mix.inputs[0])
        nt.links.new(r_mix.outputs[0], rough_in)
        if "Coat Weight" in bsdf.inputs:
            c_scale = nt.nodes.new("ShaderNodeMath")
            c_scale.operation = "MULTIPLY"
            c_scale.inputs[1].default_value = 0.26
            nt.links.new(map_r.outputs["Result"], c_scale.inputs[0])
            nt.links.new(c_scale.outputs[0], bsdf.inputs["Coat Weight"])


def apply_rain_night_materials(scene):
    """Wet puddle-reflective roads/plazas + randomized room lights + warm campus accents."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        base_name = mat.name.split(".")[0]
        name_l = base_name.lower()
        bsdf = next(
            (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None
        )
        if not bsdf:
            continue
        if base_name in ("Glass_Smoke", "Balcony_Glass"):
            continue
        if any(k in name_l for k in ("lamp", "sign_")):
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.74, 0.36, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = (
                    14.0 if "lamp" in name_l else 2.2
                )
        elif any(k in name_l for k in ("glass", "window", "glazing")):
            apply_window_glow(
                mat,
                warm_color=(1.0, 0.64, 0.26, 1.0),
                cool_color=(1.0, 0.86, 0.64, 1.0),
                occupancy_min=0.34,
                occupancy_max=0.80,
                min_strength=0.02,
                max_strength=2.15,
            )
        elif base_name == "Water":
            # Calm glossy night lake mirror so library windows & quay lamps shimmer across Ming Lake.
            if "Roughness" in bsdf.inputs:
                bsdf.inputs["Roughness"].default_value = 0.018
            if "IOR" in bsdf.inputs:
                bsdf.inputs["IOR"].default_value = 1.62
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.92
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.78
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.015
            for node in mat.node_tree.nodes:
                if node.type == "BUMP":
                    node.inputs["Strength"].default_value = min(
                        float(node.inputs["Strength"].default_value), 0.055
                    )
        elif any(
            k in name_l
            for k in (
                "road",
                "asphalt",
                "plaza",
                "pave",
                "sidewalk",
                "concrete",
                "granite",
                "quay_granite",
                "hall_setts",
                "gate_tiles",
                "gate_setts",
            )
        ):
            # Procedural wet rain-puddle roughness & gloss breakup (0.03 mirror puddles vs 0.38 damp stone).
            nt = mat.node_tree
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            puddle = nt.nodes.new("ShaderNodeTexNoise")
            puddle.inputs["Scale"].default_value = 0.16
            puddle.inputs["Detail"].default_value = 5.0
            puddle.inputs["Roughness"].default_value = 0.58
            nt.links.new(geom.outputs["Position"], puddle.inputs["Vector"])

            p_rough = nt.nodes.new("ShaderNodeMapRange")
            p_rough.clamp = True
            p_rough.inputs["From Min"].default_value = 0.36
            p_rough.inputs["From Max"].default_value = 0.64
            p_rough.inputs["To Min"].default_value = 0.03
            p_rough.inputs["To Max"].default_value = 0.38
            nt.links.new(puddle.outputs["Fac"], p_rough.inputs["Value"])
            nt.links.new(p_rough.outputs["Result"], bsdf.inputs["Roughness"])
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.88
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.03

    # Warm architectural accent light pools across hero campus landmarks & Ming Lake.
    if "library_light_ring" in scene:
        x, y, r = scene["library_light_ring"]
        for k in range(12):
            a = k * math.tau / 12
            add_point(
                scene,
                f"Night_Quay_{k}",
                (x + (r + 3.0) * math.cos(a), y + (r + 3.0) * math.sin(a), 2.0),
                1200,
                (1.0, 0.56, 0.22),
                radius=1.0,
            )
    for idx, (lx, ly, lz, energy) in enumerate(
        (
            (11.0, -408.0, 6.0, 14000),  # South Gate forecourt
            (11.0, -290.0, 10.0, 18000),  # Auditorium promenade
            (-137.0, -101.0, 9.0, 14000),  # Activity forum
            (270.0, -30.0, 14.0, 18000),  # Gym & sports plaza
            (-325.0, -84.0, 9.0, 12000),  # West Gate
        )
    ):
        add_point(scene, f"Night_Hub_{idx}", (lx, ly, lz), energy, (1.0, 0.72, 0.38), radius=4.0)


def _configure_studio(preset):
    """Architectural-maquette studio floor with soft radial vignette instead of a flat slab."""
    studio = bpy.data.materials.get("Studio")
    if not studio or not studio.node_tree:
        return
    nt = studio.node_tree
    shader = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        return
    palettes = {
        "morning": ((0.40, 0.52, 0.61), (0.24, 0.35, 0.45)),
        "sunset": ((0.32, 0.23, 0.22), (0.14, 0.13, 0.18)),
        "snow": ((0.14, 0.22, 0.32), (0.06, 0.11, 0.19)),
        "rain_night": ((0.032, 0.056, 0.102), (0.012, 0.022, 0.044)),
    }
    inner, outer = palettes[preset]
    if shader.inputs["Base Color"].is_linked:
        for link in list(shader.inputs["Base Color"].links):
            nt.links.remove(link)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])
    rad = nt.nodes.new("ShaderNodeMapRange")
    rad.clamp = True
    rad.inputs["From Min"].default_value = 350.0
    rad.inputs["From Max"].default_value = 1650.0
    nt.links.new(vec_len.outputs["Value"], rad.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*inner, 1.0)
    mix.inputs[2].default_value = (*outer, 1.0)
    nt.links.new(rad.outputs["Result"], mix.inputs[0])
    nt.links.new(mix.outputs[0], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.88


def _configure_water(preset):
    """3-layer Jiangnan lake shader: breeze/calm patches, anisotropic wavelets, ripples & shore AO."""
    water = bpy.data.materials.get("Water")
    if not water or not water.node_tree:
        return
    nt = water.node_tree
    shader = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        return
    # Clear previous links so each preset gets clean water color & wave parameters.
    for sock_name in ("Base Color", "Roughness", "Normal"):
        sock = shader.inputs.get(sock_name)
        if sock and sock.is_linked:
            for link in list(sock.links):
                nt.links.remove(link)

    tints = {
        "morning": (0.022, 0.068, 0.062),
        "sunset": (0.020, 0.052, 0.054),
        "snow": (0.026, 0.064, 0.076),
        "rain_night": (0.008, 0.022, 0.032),
    }
    rgb = tints.get(preset, tints["morning"])
    shader.inputs["Metallic"].default_value = 0.04
    if "IOR" in shader.inputs:
        shader.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in shader.inputs:
        shader.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Weight" in shader.inputs:
        shader.inputs["Coat Weight"].default_value = 0.85
    if "Coat Roughness" in shader.inputs:
        shader.inputs["Coat Roughness"].default_value = 0.015

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Shoreline shallow/contact darkening near quay walls, riprap, bridges & islands.
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 2.6
    ao_map = nt.nodes.new("ShaderNodeMapRange")
    ao_map.clamp = True
    ao_map.inputs["To Min"].default_value = 0.42
    ao_map.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_map.inputs["Value"])
    col_mix = nt.nodes.new("ShaderNodeMixRGB")
    col_mix.blend_type = "MULTIPLY"
    col_mix.inputs[0].default_value = 0.65
    col_mix.inputs[1].default_value = (*rgb, 1.0)
    nt.links.new(ao_map.outputs["Result"], col_mix.inputs[2])
    nt.links.new(col_mix.outputs[0], shader.inputs["Base Color"])

    # Layer 1: Macro breeze vs mirror-calm patches (visible in both aerial & eye-level shots!).
    breeze = nt.nodes.new("ShaderNodeTexNoise")
    breeze.inputs["Scale"].default_value = 0.055
    breeze.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], breeze.inputs["Vector"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.30
    r_map.inputs["From Max"].default_value = 0.72
    r_map.inputs["To Min"].default_value = 0.020 if preset != "rain_night" else 0.035
    r_map.inputs["To Max"].default_value = 0.088 if preset != "rain_night" else 0.12
    nt.links.new(breeze.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], shader.inputs["Roughness"])

    # Layer 2: Medium wind wavelets (stretched slightly along prevailing wind).
    wind_map = nt.nodes.new("ShaderNodeMapping")
    wind_map.inputs["Scale"].default_value = (0.55, 1.25, 1.0)
    nt.links.new(geom.outputs["Position"], wind_map.inputs["Vector"])
    wave_med = nt.nodes.new("ShaderNodeTexNoise")
    wave_med.inputs["Scale"].default_value = 0.55
    wave_med.inputs["Detail"].default_value = 4.0
    nt.links.new(wind_map.outputs["Vector"], wave_med.inputs["Vector"])

    # Layer 3: Fine capillary ripples (higher frequency in rain_night).
    wave_fine = nt.nodes.new("ShaderNodeTexNoise")
    wave_fine.inputs["Scale"].default_value = 4.2 if preset == "rain_night" else 2.8
    wave_fine.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], wave_fine.inputs["Vector"])

    w_mix = nt.nodes.new("ShaderNodeMixRGB")
    w_mix.inputs[0].default_value = 0.42 if preset == "rain_night" else 0.32
    nt.links.new(wave_med.outputs["Fac"], w_mix.inputs[1])
    nt.links.new(wave_fine.outputs["Fac"], w_mix.inputs[2])

    # Modulate bump strength by breeze patch mask (calm glass vs gentle wind ripples).
    str_map = nt.nodes.new("ShaderNodeMapRange")
    str_map.clamp = True
    str_map.inputs["From Min"].default_value = 0.25
    str_map.inputs["From Max"].default_value = 0.75
    str_map.inputs["To Min"].default_value = 0.055 if preset != "rain_night" else 0.14
    str_map.inputs["To Max"].default_value = 0.165 if preset != "rain_night" else 0.26
    nt.links.new(breeze.outputs["Fac"], str_map.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.042
    nt.links.new(str_map.outputs["Result"], bump.inputs["Strength"])
    nt.links.new(w_mix.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def surface_details(preset):
    _configure_studio(preset)
    _configure_water(preset)


def lighting(scene, preset, width, height, samples, cycles=False):
    configure(scene, width, height, samples, cycles)
    if cycles:
        # Deeper GI bounce cleans up colonnade undersides & glazing reflections.
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 4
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
        color_management(scene, exposure=-0.32)
        add_sun(scene, "Amber", 7.6, (1, 0.795, 0.53), 2.15, (-0.84, 0.56, -0.51))
    elif preset == "sunset":
        apply_sunset_window_hints()
        color_management(scene, exposure=-0.30)
        set_sky_world(
            scene, elevation_deg=11.5, rotation_deg=72.0, strength=0.28, aerosol=1.25
        )
        add_sun(scene, "SunsetKey", 7.8, (1.0, 0.62, 0.32), 2.4, (0.78, 0.48, -0.28))
        add_sun(scene, "SunsetFill", 0.95, (0.44, 0.62, 1.0), 6.0, (-0.55, -0.58, -0.52))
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
        color_management(scene, exposure=-0.72)
        set_sky_world(
            scene, elevation_deg=24.0, rotation_deg=48.0, strength=0.52, aerosol=0.55
        )
        add_sun(scene, "SnowKey", 4.1, (1.0, 0.94, 0.86), 2.2, (-0.52, 0.62, -0.58))
        add_sun(scene, "SnowFill", 1.25, (0.58, 0.78, 1.0), 6.0, (0.58, -0.50, -0.64))
    elif preset == "rain_night":
        apply_rain_night_materials(scene)
        color_management(scene, exposure=0.24)
        set_night_world(scene)
        add_sun(scene, "MoonKey", 1.15, (0.40, 0.62, 1.0), 4.5, (-0.45, 0.55, -0.70))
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
