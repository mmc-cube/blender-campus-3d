"""Photographic lighting studies and shared procedural room-light shaders."""

from math import cos, pi, sin

import bpy
from geometry import linear
from surfaces import packed_image


def _set_leaf_color(mat, hex_color):
    if not mat or not mat.node_tree:
        return
    rgba = (*linear(hex_color), 1.0)
    tint = mat.node_tree.nodes.get("LeafTint")
    if tint is not None and "Color" in tint.inputs:
        tint.inputs["Color"].default_value = rgba
    bsdf = next(
        (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"),
        None,
    )
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = rgba


def apply_window_glow(
    mat,
    *,
    warm_color=(1.0, 0.62, 0.26, 1.0),
    cool_color=(1.0, 0.84, 0.62, 1.0),
    occupancy_min=0.32,
    occupancy_max=0.80,
    min_strength=0.03,
    max_strength=1.55,
    cell_scale=(0.24, 0.24, 1.0 / 4.575),
):
    """Per-room randomized warm/neutral interior glow with vertical ceiling gradient."""
    if not mat or not mat.node_tree:
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or "Emission Strength" not in bsdf.inputs:
        return

    pos = nodes.new("ShaderNodeNewGeometry")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = cell_scale
    quant = nodes.new("ShaderNodeVectorMath")
    quant.operation = "FLOOR"
    rnd_occ = nodes.new("ShaderNodeTexWhiteNoise")
    rnd_occ.noise_dimensions = "3D"
    power = nodes.new("ShaderNodeMapRange")
    power.clamp = True
    power.inputs["From Min"].default_value = occupancy_min
    power.inputs["From Max"].default_value = occupancy_max
    power.inputs["To Min"].default_value = min_strength
    power.inputs["To Max"].default_value = max_strength
    links.new(pos.outputs["Position"], scale.inputs[0])
    links.new(scale.outputs[0], quant.inputs[0])
    links.new(quant.outputs[0], rnd_occ.inputs["Vector"])
    links.new(rnd_occ.outputs["Value"], power.inputs[0])

    # Vary interior color temperature between cozy amber and neutral study lighting.
    if "Emission Color" in bsdf.inputs:
        temp_shift = nodes.new("ShaderNodeVectorMath")
        temp_shift.operation = "ADD"
        temp_shift.inputs[1].default_value = (17.3, -9.1, 4.7)
        rnd_temp = nodes.new("ShaderNodeTexWhiteNoise")
        rnd_temp.noise_dimensions = "3D"
        col_mix = nodes.new("ShaderNodeMixRGB")
        col_mix.inputs[1].default_value = warm_color
        col_mix.inputs[2].default_value = cool_color
        links.new(quant.outputs[0], temp_shift.inputs[0])
        links.new(temp_shift.outputs[0], rnd_temp.inputs["Vector"])
        links.new(rnd_temp.outputs["Value"], col_mix.inputs[0])
        links.new(col_mix.outputs[0], bsdf.inputs["Emission Color"])

    # Upper ceiling strip reads brighter than the lower sill and spandrel.
    axes = nodes.new("ShaderNodeSeparateXYZ")
    fraction = nodes.new("ShaderNodeMath")
    fraction.operation = "FRACT"
    shade = nodes.new("ShaderNodeMapRange")
    shade.clamp = True
    shade.inputs["From Min"].default_value = 0.30
    shade.inputs["From Max"].default_value = 0.84
    shade.inputs["To Min"].default_value = 0.35
    shade.inputs["To Max"].default_value = 1.32
    mix = nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    links.new(scale.outputs[0], axes.inputs[0])
    links.new(axes.outputs[2], fraction.inputs[0])
    links.new(fraction.outputs[0], shade.inputs[0])
    links.new(shade.outputs[0], mix.inputs[0])
    links.new(power.outputs[0], mix.inputs[1])
    links.new(mix.outputs[0], bsdf.inputs["Emission Strength"])


def autumn(proxies=False):
    if proxies:
        # EEVEE uses the small proxy meshes, not the Cycles canopy collection.
        for original, color in (
            ("53864a", "a33b13"),
            ("659640", "e2ae24"),
            ("85a545", "dd6236"),
            ("b8bc52", "ffd764"),
        ):
            _set_leaf_color(bpy.data.materials.get("Leaf_" + original), color)
        return
    # Six Jiangsu archetypes: keep Camphor (0) & Osmanthus (5) evergreen; turn
    # Ginkgo (1) gold, Plane (2) amber-russet, Willow (3) olive-gold, Maple (4) crimson.
    for i, colors in enumerate(
        [
            None,
            ["6b4e14", "b8861c", "e2ae24", "ffdb58"],
            ["592816", "a54a18", "d4681c", "ef9e28"],
            ["524c1a", "8f7e22", "c9a832", "ebd15c"],
            ["481a18", "8e221a", "c22f1d", "e4562c"],
            None,
        ]
    ):
        if colors is None:
            continue
        obj = bpy.data.meshes.get("Tree" if i == 0 else f"Tree.{i:03}")
        if not obj:
            continue
        leaves = [mat for mat in obj.materials if mat.name.startswith("Leaf_")]
        for mat, color in zip(leaves, colors):
            _set_leaf_color(mat, color)


def twilight(scene):
    nt = scene.world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    clouds = nt.nodes.new("ShaderNodeTexEnvironment")
    clouds.image = packed_image("sky")
    axis = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Generated"], axis.inputs[0])
    nt.links.new(coord.outputs["Generated"], clouds.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c = ramp.color_ramp
    c.elements[0].color = (1.54, 0.49, 0.245, 1)
    c.elements[1].position = 0.48
    c.elements[1].color = (0.016, 0.043, 0.135, 1)
    c.elements.new(0.065).color = (0.72, 0.394, 0.47, 1)
    c.elements.new(0.153).color = (0.143, 0.236, 0.518, 1)
    c.elements.new(0.28).color = (0.037, 0.104, 0.294, 1)
    nt.links.new(axis.outputs["Z"], ramp.inputs[0])
    tint = nt.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.68
    nt.links.new(ramp.outputs["Color"], tint.inputs[1])
    nt.links.new(clouds.outputs[0], tint.inputs[2])
    nt.links.new(tint.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])

    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        base_name = mat.name.split(".")[0]
        if base_name in ("Glass_Smoke", "Balcony_Glass"):
            continue
        if not base_name.startswith(("Glass_", "Lamp", "Sign_", "Library_Fascia")):
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        if not base_name.startswith("Glass_"):
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.62, 0.26, 1.0)
            bsdf.inputs["Emission Strength"].default_value = (
                0.55 if base_name == "Library_Fascia" else 8.2
            )
            continue
        if base_name == "Glass_Clear":
            apply_window_glow(
                mat,
                warm_color=(1.0, 0.78, 0.52, 1.0),
                cool_color=(1.0, 0.88, 0.72, 1.0),
                occupancy_min=0.28,
                occupancy_max=0.80,
                min_strength=0.04,
                max_strength=1.58,
            )
        else:
            apply_window_glow(
                mat,
                warm_color=(1.0, 0.58, 0.22, 1.0),
                cool_color=(1.0, 0.76, 0.46, 1.0),
                occupancy_min=0.29,
                occupancy_max=0.81,
                min_strength=0.034,
                max_strength=1.56,
            )

    if "library_light_ring" in scene:
        x, y, r = scene["library_light_ring"]
        for k in range(20):
            a = k * pi / 10
            data = bpy.data.lights.new("Quay", "POINT")
            data.energy = 740
            data.color = (1, 0.49, 0.17)
            data.shadow_soft_size = 0.66
            obj = bpy.data.objects.new("Quay", data)
            obj.location = (x + (r + 2.77) * cos(a), y + (r + 2.77) * sin(a), 1.54)
            scene.collection.objects.link(obj)
