"""Two photographic lighting studies for additional landscape cameras."""

from math import cos, pi, sin

import bpy
from geometry import linear
from surfaces import packed_image


def autumn(proxies=False):
    if proxies:
        # EEVEE uses the small meshes, not the Cycles canopy collection.
        for original, color in (
            ("53864a", "a33b13"),
            ("659640", "d99a22"),
            ("85a545", "dd6236"),
            ("b8bc52", "ffd764"),
        ):
            mat = bpy.data.materials.get("Leaf_" + original)
            if mat:
                bsdf = next(
                    n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
                )
                bsdf.inputs["Base Color"].default_value = (*linear(color), 1)
        return
    # Each prototype has four leaf tones, from shaded to sunlit. Keep some evergreens.
    for i, colors in enumerate(
        [
            ["592419", "a33b13", "d25a18", "ed9e22"],
            ["594116", "a9671b", "d99a22", "ffd764"],
            None,
            ["4a211c", "8d2920", "bc3320", "dd6236"],
            ["792c11", "a84912", "c47a28", "e79230"],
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
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Base Color"].default_value = (*linear(color), 1)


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
        if not mat.node_tree or not mat.name.startswith(
            ("Glass_", "Lamp", "Sign_", "Library_Fascia")
        ):
            continue
        if mat.name == "Glass_Smoke":
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        color = (1, 0.59, 0.225, 1) if mat.name != "Glass_Clear" else (1, 0.81, 0.58, 1)
        bsdf.inputs["Emission Color"].default_value = color
        strength = bsdf.inputs["Emission Strength"]
        if not mat.name.startswith("Glass_"):
            strength.default_value = 0.58 if mat.name == "Library_Fascia" else 8.2
            continue
        # Window groups light up independently instead of making every floor a solid ring.
        pos = nodes.new("ShaderNodeNewGeometry")
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (0.24, 0.24, 1 / 4.575)
        quant = nodes.new("ShaderNodeVectorMath")
        quant.operation = "FLOOR"
        random = nodes.new("ShaderNodeTexWhiteNoise")
        random.noise_dimensions = "3D"
        power = nodes.new("ShaderNodeMapRange")
        power.inputs["From Min"].default_value = 0.29
        power.inputs["From Max"].default_value = 0.81
        power.inputs["To Min"].default_value = 0.034
        power.inputs["To Max"].default_value = 1.56
        links.new(pos.outputs["Position"], scale.inputs[0])
        links.new(scale.outputs[0], quant.inputs[0])
        links.new(quant.outputs[0], random.inputs["Vector"])
        links.new(random.outputs["Value"], power.inputs[0])
        # A recessed upper strip is brighter than the sill and the spandrel.
        axes = nodes.new("ShaderNodeSeparateXYZ")
        fraction = nodes.new("ShaderNodeMath")
        fraction.operation = "FRACT"
        shade = nodes.new("ShaderNodeMapRange")
        shade.inputs["From Min"].default_value = 0.33
        shade.inputs["From Max"].default_value = 0.82
        shade.inputs["To Min"].default_value = 0.37
        shade.inputs["To Max"].default_value = 1.32
        mix = nodes.new("ShaderNodeMath")
        mix.operation = "MULTIPLY"
        links.new(scale.outputs[0], axes.inputs[0])
        links.new(axes.outputs[2], fraction.inputs[0])
        links.new(fraction.outputs[0], shade.inputs[0])
        links.new(shade.outputs[0], mix.inputs[0])
        links.new(power.outputs[0], mix.inputs[1])
        links.new(mix.outputs[0], strength)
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
