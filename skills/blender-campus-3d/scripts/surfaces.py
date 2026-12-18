"""Metre-scaled, packed finish maps for the Blender master. No network lookups."""

from pathlib import Path

import bpy
from geometry import linear

ASSETS = Path(__file__).resolve().parents[1] / "assets"
# grayscale CC0 scans, neutral value ~0.46 in linear space
FINISHES = {
    "Lawn": ("grass_ground", 12, "779050", 0.072),
    "Lawn_Axis": ("grass_ground", 6, "8d963d", 0.064),
    "Sidewalk": ("concrete_pavement_02", 2.5, "b5b4ad", 0.016),
    "Pave_Trim": ("concrete_pavement_02", 3, "858584", 0.013),
    "Plaza_Stone": ("concrete_pavement_02", 3.6, "d1cec4", 0.016),
    "Road_Asphalt": ("clean_asphalt", 4, "56585b", 0.023),
    "Embankment": ("grey_plaster", 3, "c6bfb2", 0.014),
    "Granite": ("granite_tile_03", 5, "e8cdb9", 0.011),
    "Gate_Monument": ("grey_plaster", 2.1, "f3d0b7", 0.041),
    "Gate_Setts": ("concrete_pavement_02", 4, "83806d", 0.014),
    "Gate_Tiles": ("concrete_pavement_02", 4, "d1c5b0", 0.009),
    "Entry_Steps": ("granite_tile_03", 3.2, "bfbdb6", 0.005),
    "Entry_Stone": ("grey_plaster", 4.2, "918e86", 0.006),
    "Limestone": ("grey_plaster", 5, "e1dfd8", 0.009),
    "Roof_Metal": ("grey_plaster", 6, "adb0ae", 0.016),
    "Roof_Zinc": ("grey_plaster", 5, "939995", 0.016),
    "Garden_Stone": ("grey_plaster", 1, "ebd3ac", 0.055),
    "Copper_Tile": ("grey_plaster", 5, "c17648", 0.004),
    "Terracotta": ("grey_plaster", 7, "c97445", 0.006),
    "Bark": ("grey_plaster", 0.88, "514437", 0.036),
    "Hedge": ("grass_ground", 1.2, "60782b", 0.068),
    "Track": ("grey_plaster", 2, "bb5942", 0.019),
    "Turf": ("grass_ground", 8, "448657", 0.06),
    "Turf_Light": ("grass_ground", 8, "5a9960", 0.06),
}


def packed_image(name):
    filename = name + ".jpg"
    img = bpy.data.images.get(filename)
    if img is None:
        img = bpy.data.images.load(str(ASSETS / filename))
        img.pack()
    return img


def apply_finishes():
    for name, (image_name, metres, tint, height) in FINISHES.items():
        mat = bpy.data.materials.get(name)
        if not mat or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        coord = nt.nodes.new("ShaderNodeTexCoord")
        scale = nt.nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.inputs["Scale"].default_value = 1 / metres
        nt.links.new(coord.outputs["Object"], scale.inputs[0])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = packed_image(image_name)
        tex.projection = "BOX"
        nt.links.new(scale.outputs[0], tex.inputs["Vector"])
        color = nt.nodes.new("ShaderNodeMixRGB")
        color.blend_type = "MULTIPLY"
        color.inputs[0].default_value = 1
        color.inputs[1].default_value = (*(v * 2.15 for v in linear(tint)), 1)
        nt.links.new(tex.outputs["Color"], color.inputs[2])
        result = color.outputs[0]
        if image_name == "grass_ground":
            # Modulate repeated patches at a much coarser scale.
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 0.21
            noise.inputs["Detail"].default_value = 5
            nt.links.new(coord.outputs["Object"], noise.inputs[0])
            macro = nt.nodes.new("ShaderNodeMixRGB")
            macro.blend_type = "OVERLAY"
            macro.inputs[0].default_value = 0.92
            nt.links.new(result, macro.inputs[1])
            variation = noise.outputs["Fac"]
            if mat.name == "Lawn_Axis":
                patch = nt.nodes.new("ShaderNodeValToRGB")
                a, b = patch.color_ramp.elements
                a.position, b.position = 0.33, 0.69
                a.color, b.color = (0.16, 0.29, 0.12, 1), (0.88, 0.65, 0.41, 1)
                nt.links.new(variation, patch.inputs[0])
                variation = patch.outputs[0]
            nt.links.new(variation, macro.inputs[2])
            result = macro.outputs[0]
        nt.links.new(result, bsdf.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.48
        bump.inputs["Distance"].default_value = height
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def daylight(scene):
    """Use the packed cloud panorama for the sky and glazing; a separate sun casts shadows."""
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = packed_image("sky")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    spin = nt.nodes.new("ShaderNodeVectorRotate")
    spin.rotation_type = "Z_AXIS"
    spin.inputs["Angle"].default_value = 0.68
    nt.links.new(tex.outputs["Generated"], spin.inputs[0])
    nt.links.new(spin.outputs[0], env.inputs[0])
    bg = nt.nodes.new("ShaderNodeBackground")
    path = nt.nodes.new("ShaderNodeLightPath")
    gain = nt.nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY_ADD"
    gain.inputs[1].default_value = 2.6
    gain.inputs[2].default_value = 1.53
    nt.links.new(path.outputs["Is Camera Ray"], gain.inputs[0])
    nt.links.new(gain.outputs[0], bg.inputs["Strength"])
    blue = nt.nodes.new("ShaderNodeHueSaturation")
    blue.inputs["Saturation"].default_value = 1.48
    nt.links.new(env.outputs["Color"], blue.inputs["Color"])
    nt.links.new(blue.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
