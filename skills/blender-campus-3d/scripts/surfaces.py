"""Metre-scaled, packed finish maps and procedural PBR shaders for Master.blend. No network lookups."""

from pathlib import Path

import bpy
from geometry import linear

ASSETS = Path(__file__).resolve().parents[1] / "assets"

# Grayscale CC0 scans (neutral value ~0.46 in linear space).
# Format: name -> (image_name, tile_metres, hex_tint_or_None, bump_distance, rough_min, rough_max, profile)
# When hex_tint is None, the material's existing Principled BSDF Base Color is preserved.
# Profiles:
#   "grass"     : dual-scale organic meadow/turf modulation + AO
#   "paver"     : running-bond stone paver joints + per-slab variation + AO
#   "tile"      : square concrete sidewalk tile grid + AO
#   "asphalt"   : high-contrast aggregate + macro wear/tire-track roughness + AO
#   "terracotta": satin rainscreen ceramic tile joints + kiln variation + AO
#   "panel"     : subtle large-format architectural cladding joints + AO
#   "smooth"    : soft architectural paint/stone micro-grain (low contrast) + AO
#   "survey"    : ultra-clean pale museum-maquette schematic matte + gentle AO
#   "roof"      : waterproof membrane seams + parapet AO
#   "wood"      : elongated wood-grain micro-bump + satin roughness
#   "plain"     : scan + roughness variation + subtle AO
FINISHES = {
    # Lawns & sports turf (tightened blade scale for crisp eye-level detail)
    "Lawn": ("grass_ground", 3.4, "6d8748", 0.048, 0.82, 0.96, "grass"),
    "Lawn_Axis": ("grass_ground", 2.8, "517230", 0.044, 0.80, 0.94, "grass"),
    "South_Verge": ("grass_ground", 2.2, "446728", 0.038, 0.80, 0.94, "grass"),
    "Library_Verge": ("grass_ground", 1.8, "5d6a31", 0.026, 0.80, 0.94, "grass"),
    "Hedge": ("grass_ground", 1.1, "4e6924", 0.056, 0.72, 0.88, "grass"),
    "Boxwood_Trim": ("grass_ground", 1.1, "4b6622", 0.054, 0.72, 0.88, "grass"),
    "Main_Grass": ("grass_ground", 4.5, "758545", 0.042, 0.80, 0.94, "grass"),
    "Taoyuan_Turf": ("grass_ground", 4.5, "42764e", 0.040, 0.80, 0.94, "grass"),
    "Taoyuan_Mown": ("grass_ground", 4.5, "528659", 0.040, 0.80, 0.94, "grass"),
    "North_Turf": ("grass_ground", 4.5, "356549", 0.036, 0.80, 0.94, "grass"),
    "North_Turf_Light": ("grass_ground", 4.5, "427452", 0.036, 0.80, 0.94, "grass"),
    "Turf": ("grass_ground", 4.0, "448657", 0.044, 0.80, 0.94, "grass"),
    "Turf_Light": ("grass_ground", 4.0, "5a9960", 0.044, 0.80, 0.94, "grass"),
    # Paving, plazas, sidewalks, steps & curbs
    "Sidewalk": ("concrete_pavement_02", 2.4, "b8b6af", 0.012, 0.62, 0.84, "tile"),
    "Pave_Trim": ("concrete_pavement_02", 2.8, "8e8c87", 0.010, 0.58, 0.78, "paver"),
    "Hall_Setts": ("concrete_pavement_02", 3.0, "c0b2a0", 0.008, 0.54, 0.74, "paver"),
    "Plaza_Stone": ("concrete_pavement_02", 3.4, "d2cfc6", 0.011, 0.54, 0.76, "paver"),
    "Embankment": ("granite_tile_03", 3.2, "c8c2b6", 0.010, 0.58, 0.78, "panel"),
    "Granite": ("granite_tile_03", 4.2, "e6ccb8", 0.008, 0.48, 0.68, "paver"),
    "Gate_Tiles": ("concrete_pavement_02", 3.6, "d2c6b2", 0.008, 0.54, 0.74, "paver"),
    "Entry_Steps": ("granite_tile_03", 3.0, "c2c0b9", 0.005, 0.48, 0.68, "paver"),
    "Entry_Stone": ("granite_tile_03", 3.6, "85827b", 0.006, 0.50, 0.70, "panel"),
    "Quay_Granite": ("granite_tile_03", 3.4, "bebfbc", 0.005, 0.48, 0.68, "paver"),
    "Quay_Riser": ("granite_tile_03", 3.4, "797e84", 0.005, 0.54, 0.74, "panel"),
    "Quay_Joint": ("concrete_pavement_02", 2.0, "8d857b", 0.006, 0.72, 0.88, "plain"),
    "Edging": ("granite_tile_03", 2.6, "e2dac8", 0.006, 0.56, 0.74, "plain"),
    "Bridge": ("granite_tile_03", 3.2, "d9d1c0", 0.005, 0.54, 0.74, "panel"),
    # Roads & markings
    "Road_Asphalt": ("clean_asphalt", 3.2, "4d5054", 0.022, 0.56, 0.88, "asphalt"),
    "Gate_Setts": ("clean_asphalt", 3.4, "47494c", 0.015, 0.54, 0.82, "asphalt"),
    "Road_Marking": ("clean_asphalt", 2.4, "efe6c8", 0.006, 0.60, 0.82, "plain"),
    # General teaching, dorm, gate & landmark facades
    "Limestone": ("grey_plaster", 4.6, "e7e1d6", 0.004, 0.62, 0.80, "panel"),
    "South_Limestone": ("grey_plaster", 4.4, "e1dfd8", 0.0035, 0.58, 0.76, "panel"),
    "Porcelain": ("grey_plaster", 4.8, "f2f0e9", 0.0028, 0.56, 0.74, "panel"),
    "Lake_Pier": ("grey_plaster", 4.2, "686a75", 0.0035, 0.56, 0.74, "panel"),
    "Lake_Clay": ("grey_plaster", 5.0, "c57044", 0.0028, 0.44, 0.60, "terracotta"),
    "Terracotta": ("grey_plaster", 5.5, "b85f38", 0.0028, 0.44, 0.60, "terracotta"),
    "Copper_Tile": ("grey_plaster", 5.2, "b05c38", 0.0010, 0.40, 0.54, "terracotta"),
    "Copper_Shade": ("grey_plaster", 5.2, None, 0.0012, 0.42, 0.56, "terracotta"),
    "Entry_Cladding": ("grey_plaster", 5.0, None, 0.0012, 0.42, 0.56, "terracotta"),
    "Library_Drum": ("grey_plaster", 5.2, None, 0.0012, 0.42, 0.56, "terracotta"),
    "Library_Drum_Light": ("grey_plaster", 5.2, None, 0.0012, 0.42, 0.56, "terracotta"),
    "Library_Upstand": ("grey_plaster", 4.8, None, 0.0018, 0.54, 0.70, "smooth"),
    "Library_Screen": ("grey_plaster", 5.0, None, 0.0014, 0.44, 0.58, "terracotta"),
    "Library_Screen_Return": ("grey_plaster", 5.0, None, 0.0014, 0.44, 0.58, "terracotta"),
    "Library_Screen_Ribs": ("grey_plaster", 5.0, None, 0.0014, 0.44, 0.58, "terracotta"),
    "Library_Screen_Ribs_Deep": ("grey_plaster", 5.0, None, 0.0014, 0.44, 0.58, "terracotta"),
    "Library_Bay": ("grey_plaster", 4.6, None, 0.0016, 0.48, 0.64, "smooth"),
    "Library_Terrace": ("concrete_pavement_02", 3.2, None, 0.006, 0.56, 0.74, "paver"),
    "Library_Roof": ("grey_plaster", 5.5, None, 0.006, 0.46, 0.64, "roof"),
    "Gallery_Fascia": ("grey_plaster", 4.5, "e5e4df", 0.0025, 0.56, 0.74, "smooth"),
    # Smoothed architectural stone/stucco/precast per Round 12 landmark alignment
    "Arena_Fascia": ("grey_plaster", 4.8, "e7e5dc", 0.0022, 0.54, 0.70, "panel"),
    "Arena_Upper_Band": ("grey_plaster", 4.8, None, 0.0020, 0.50, 0.68, "panel"),
    "Hall_Soffit": ("grey_plaster", 4.6, None, 0.0016, 0.44, 0.62, "smooth"),
    "West_Clerestory": ("grey_plaster", 4.2, None, 0.0018, 0.56, 0.72, "smooth"),
    "Arena_Blade": ("grey_plaster", 4.5, "f2efe6", 0.0018, 0.52, 0.68, "smooth"),
    "Arena_Louver": ("grey_plaster", 4.5, None, 0.0015, 0.42, 0.58, "terracotta"),
    "Arena_Roof": ("grey_plaster", 5.5, "b2b4ae", 0.005, 0.48, 0.66, "roof"),
    "Mei_Pier": ("grey_plaster", 4.8, "96979c", 0.0024, 0.58, 0.74, "smooth"),
    "Mei_Ivory": ("grey_plaster", 5.0, "efe9dc", 0.0018, 0.56, 0.72, "smooth"),
    "Mei_Roof": ("grey_plaster", 5.5, "aeaea9", 0.004, 0.52, 0.70, "roof"),
    "Mei_Clay": ("grey_plaster", 4.8, None, 0.0020, 0.44, 0.58, "terracotta"),
    "West_Granite": ("granite_tile_03", 3.4, "b8bbbe", 0.0026, 0.50, 0.66, "panel"),
    "West_Lintel": ("granite_tile_03", 3.8, "aab1ba", 0.0026, 0.50, 0.66, "panel"),
    "Stand_Precast": ("grey_plaster", 4.2, "d0ccbf", 0.0036, 0.58, 0.76, "panel"),
    "Stand_Roof": ("grey_plaster", 6.0, "dadacf", 0.003, 0.44, 0.62, "roof"),
    # Clean schematic East Zone survey style (no fabricated detail, soft museum matte)
    "Survey_Stone": ("grey_plaster", 6.5, "dbd8cf", 0.0012, 0.68, 0.80, "survey"),
    "Survey_Edge": ("grey_plaster", 6.5, "f3f0e7", 0.0010, 0.64, 0.76, "survey"),
    "Survey_Section": ("grey_plaster", 6.0, "a0a29e", 0.0015, 0.70, 0.82, "survey"),
    # Roof membranes
    "Roof_Metal": ("grey_plaster", 5.8, "a8aca9", 0.006, 0.46, 0.64, "roof"),
    "Roof_Zinc": ("grey_plaster", 5.2, "8e9694", 0.006, 0.44, 0.62, "roof"),
    "Annex_Roof": ("grey_plaster", 4.4, "b0a290", 0.004, 0.56, 0.74, "roof"),
    # Natural, sport & micro-prop finishes
    "Garden_Stone": ("grey_plaster", 1.2, "d4bd98", 0.018, 0.70, 0.88, "plain"),
    "Hall_Boulder_Text": ("grey_plaster", 0.9, "9e201c", 0.004, 0.36, 0.54, "smooth"),
    "Bark": ("grey_plaster", 0.85, "4d4034", 0.032, 0.82, 0.95, "plain"),
    "Bark_Limewash": ("grey_plaster", 0.9, "d6d5cb", 0.018, 0.80, 0.92, "smooth"),
    "Planter_Mulch": ("grass_ground", 1.4, "42362a", 0.034, 0.86, 0.97, "plain"),
    "Quay_Soil": ("grass_ground", 1.4, "46392c", 0.034, 0.86, 0.97, "plain"),
    "Teak": ("grey_plaster", 1.1, "845032", 0.008, 0.44, 0.64, "wood"),
    "Basalt": ("granite_tile_03", 2.4, "333231", 0.006, 0.36, 0.56, "plain"),
    "Track": ("grey_plaster", 2.2, "bb5942", 0.014, 0.70, 0.86, "plain"),
    "Main_Track": ("grey_plaster", 2.2, "ad503e", 0.010, 0.68, 0.84, "plain"),
    "Taoyuan_Track": ("grey_plaster", 2.2, "8b4036", 0.010, 0.68, 0.84, "plain"),
}

GLASS_NAMES = {
    "Glass_Azure",
    "Glass_Clear",
    "Glass_Smoke",
    "Glass_Arena",
    "Glass_Casement",
    "Glass_Library",
    "Glass_Lake",
    "Glass_Entry",
    "Balcony_Glass",
    "Library_Cap",
    "Library_Lake_Doors",
    "Mei_Glass",
    "Mei_Portal_Glass",
    "West_Glass",
    "Hall_Glazing",
    "Stand_VIP_Glass",
}

SATIN_METAL_NAMES = {
    "Library_Fascia",
    "Aluminium",
    "Stainless",
    "Arena_Frame",
    "Mei_Aluminium",
    "Gate_Aluminium",
    "Library_Frame",
    "Library_Stay",
    "Library_Roof_Rail",
    "Bridge_Rail_White",
    "Street_Furniture",
    "Stand_Steel",
    "Stand_Rail",
    "Quay_Fitting",
}

SOLAR_NAMES = {"Photovoltaic", "Arena_Array", "Roof_Band"}
RIPRAP_NAMES = {"Riprap", "Riprap_Wet", "Shale", "Shingle"}


def packed_image(name):
    filename = name + ".jpg"
    img = bpy.data.images.get(filename)
    if img is None:
        img = bpy.data.images.load(str(ASSETS / filename))
        img.pack()
    return img


def _bsdf(mat):
    if not mat or not mat.node_tree:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _set_input(node, name, value):
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _apply_ao(nt, color_sock, distance=0.9, min_val=0.64, strength=0.38):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = distance
    remap = nt.nodes.new("ShaderNodeMapRange")
    remap.clamp = True
    remap.inputs["From Min"].default_value = 0.0
    remap.inputs["From Max"].default_value = 1.0
    remap.inputs["To Min"].default_value = min_val
    remap.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], remap.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = strength
    nt.links.new(color_sock, mix.inputs[1])
    nt.links.new(remap.outputs["Result"], mix.inputs[2])
    return mix.outputs[0]


def _brick_grid(nt, vec_sock, width, height, mortar, offset=0.5, bias=0.0):
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = offset
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = width
    brick.inputs["Row Height"].default_value = height
    brick.inputs["Mortar Size"].default_value = mortar
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = bias
    brick.inputs["Color1"].default_value = (0.94, 0.94, 0.94, 1.0)
    brick.inputs["Color2"].default_value = (1.06, 1.06, 1.06, 1.0)
    brick.inputs["Mortar"].default_value = (0.58, 0.58, 0.58, 1.0)
    nt.links.new(vec_sock, brick.inputs["Vector"])
    return brick


def flecked_stone(mat, low, high, specular=0.5):
    # Object space keeps the grain continuous across the joint and the bevels.
    tree = mat.node_tree
    shader = _bsdf(mat)
    if shader is None or shader.inputs["Base Color"].is_linked:
        return
    _set_input(shader, "Specular IOR Level", specular)
    coords = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 21.0
    noise.inputs["Detail"].default_value = 2.0
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    for stop, pos, tint in zip(ramp.color_ramp.elements, (0.31, 0.69), (low, high)):
        stop.position = pos
        stop.color = (*linear(tint), 1)
    tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
    shaded = _apply_ao(tree, ramp.outputs["Color"], distance=0.6, min_val=0.72, strength=0.28)
    tree.links.new(shaded, shader.inputs["Base Color"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.002
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def _finish_textured(mat, image_name, metres, tint, height, r_lo, r_hi, profile):
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vec = coord.outputs["Object"]
    if profile == "wood":
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (0.28, 1.4, 1.0)
        nt.links.new(vec, mapping.inputs["Vector"])
        vec = mapping.outputs["Vector"]

    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / metres
    nt.links.new(vec, scale.inputs[0])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = packed_image(image_name)
    tex.projection = "BOX"
    tex.projection_blend = 0.15
    nt.links.new(scale.outputs[0], tex.inputs["Vector"])

    # Soften grayscale scan contrast on smooth/survey/terracotta finishes so plaster never looks muddy.
    scan_sock = tex.outputs["Color"]
    if profile in ("smooth", "survey", "terracotta", "panel"):
        soften = nt.nodes.new("ShaderNodeMixRGB")
        soften.inputs[0].default_value = (
            0.72 if profile == "survey" else 0.56 if profile == "smooth" else 0.42
        )
        soften.inputs[2].default_value = (0.46, 0.46, 0.46, 1.0)
        nt.links.new(scan_sock, soften.inputs[1])
        scan_sock = soften.outputs[0]

    base_rgb = linear(tint) if tint is not None else tuple(bsdf.inputs["Base Color"].default_value[:3])
    color = nt.nodes.new("ShaderNodeMixRGB")
    color.blend_type = "MULTIPLY"
    color.inputs[0].default_value = 1.0
    color.inputs[1].default_value = (*(v * 2.15 for v in base_rgb), 1.0)
    nt.links.new(scan_sock, color.inputs[2])
    result = color.outputs[0]
    bump_height = tex.outputs["Color"]
    bump_strength = 0.24 if profile == "survey" else 0.34 if profile == "smooth" else 0.46

    if profile == "grass":
        # Dual-octave organic lawn modulation so large grounds never look tiled or flat.
        macro_n = nt.nodes.new("ShaderNodeTexNoise")
        macro_n.inputs["Scale"].default_value = 0.055
        macro_n.inputs["Detail"].default_value = 4.0
        nt.links.new(coord.outputs["Object"], macro_n.inputs["Vector"])
        clump_n = nt.nodes.new("ShaderNodeTexNoise")
        clump_n.inputs["Scale"].default_value = 0.28
        clump_n.inputs["Detail"].default_value = 5.0
        nt.links.new(coord.outputs["Object"], clump_n.inputs["Vector"])
        blend_n = nt.nodes.new("ShaderNodeMixRGB")
        blend_n.inputs[0].default_value = 0.46
        nt.links.new(macro_n.outputs["Fac"], blend_n.inputs[1])
        nt.links.new(clump_n.outputs["Fac"], blend_n.inputs[2])
        patch = nt.nodes.new("ShaderNodeValToRGB")
        a, b = patch.color_ramp.elements
        if mat.name == "Lawn_Axis":
            a.position, b.position = 0.28, 0.74
            a.color, b.color = (0.28, 0.42, 0.22, 1.0), (0.64, 0.66, 0.42, 1.0)
        else:
            a.position, b.position = 0.28, 0.72
            a.color, b.color = (0.26, 0.38, 0.22, 1.0), (0.76, 0.68, 0.44, 1.0)
        nt.links.new(blend_n.outputs[0], patch.inputs[0])
        macro = nt.nodes.new("ShaderNodeMixRGB")
        macro.blend_type = "OVERLAY"
        macro.inputs[0].default_value = 0.62 if mat.name == "Lawn_Axis" else 0.74
        nt.links.new(result, macro.inputs[1])
        nt.links.new(patch.outputs[0], macro.inputs[2])
        result = macro.outputs[0]

    elif profile in ("paver", "tile", "terracotta", "panel", "roof"):
        # Architectural joint grids in world/object space (0 extra geometry!).
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
        # Use XY for horizontal slabs/roofs, and (X+Y, Z) for vertical elevations.
        abs_z = nt.nodes.new("ShaderNodeMath")
        abs_z.operation = "ABSOLUTE"
        nt.links.new(sep_n.outputs["Z"], abs_z.inputs[0])
        horiz = nt.nodes.new("ShaderNodeMath")
        horiz.operation = "GREATER_THAN"
        horiz.inputs[1].default_value = 0.55
        nt.links.new(abs_z.outputs[0], horiz.inputs[0])

        sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(coord.outputs["Object"], sep_p.inputs["Vector"])
        wall_u = nt.nodes.new("ShaderNodeMath")
        wall_u.operation = "ADD"
        nt.links.new(sep_p.outputs["X"], wall_u.inputs[0])
        nt.links.new(sep_p.outputs["Y"], wall_u.inputs[1])
        wall_vec = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(wall_u.outputs[0], wall_vec.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], wall_vec.inputs["Y"])
        grid_vec = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(horiz.outputs[0], grid_vec.inputs[0])
        nt.links.new(wall_vec.outputs["Vector"], grid_vec.inputs[1])
        nt.links.new(coord.outputs["Object"], grid_vec.inputs[2])

        specs = {
            "paver": (0.80, 0.40, 0.009, 0.5, 0.48, 0.34),
            "tile": (0.50, 0.50, 0.008, 0.0, 0.42, 0.30),
            "terracotta": (1.20, 0.52, 0.008, 0.5, 0.45, 0.28),
            "panel": (2.40, 1.20, 0.007, 0.0, 0.24, 0.16),
            "roof": (2.20, 4.50, 0.012, 0.0, 0.24, 0.18),
        }
        bw, bh, mortar, off, col_fac, bump_fac = specs[profile]
        brick = _brick_grid(nt, grid_vec.outputs[0], bw, bh, mortar, offset=off)

        tint_mix = nt.nodes.new("ShaderNodeMixRGB")
        tint_mix.blend_type = "MULTIPLY"
        tint_mix.inputs[0].default_value = col_fac
        nt.links.new(result, tint_mix.inputs[1])
        nt.links.new(brick.outputs["Color"], tint_mix.inputs[2])
        result = tint_mix.outputs[0]

        # Combine joint groove with texture bump (mortar=1 -> recessed groove).
        inv_m = nt.nodes.new("ShaderNodeMath")
        inv_m.operation = "SUBTRACT"
        inv_m.inputs[0].default_value = 1.0
        nt.links.new(brick.outputs["Fac"], inv_m.inputs[1])
        h_mix = nt.nodes.new("ShaderNodeMixRGB")
        h_mix.inputs[0].default_value = bump_fac
        nt.links.new(bump_height, h_mix.inputs[1])
        nt.links.new(inv_m.outputs[0], h_mix.inputs[2])
        bump_height = h_mix.outputs[0]

    elif profile == "asphalt":
        # Macro road wear / aggregate weathering noise.
        wear = nt.nodes.new("ShaderNodeTexNoise")
        wear.inputs["Scale"].default_value = 0.14
        wear.inputs["Detail"].default_value = 4.0
        nt.links.new(coord.outputs["Object"], wear.inputs["Vector"])
        wear_ramp = nt.nodes.new("ShaderNodeValToRGB")
        a, b = wear_ramp.color_ramp.elements
        a.position, b.position = 0.28, 0.72
        a.color, b.color = (0.76, 0.77, 0.79, 1.0), (1.14, 1.13, 1.11, 1.0)
        nt.links.new(wear.outputs["Fac"], wear_ramp.inputs[0])
        w_mix = nt.nodes.new("ShaderNodeMixRGB")
        w_mix.blend_type = "MULTIPLY"
        w_mix.inputs[0].default_value = 0.55
        nt.links.new(result, w_mix.inputs[1])
        nt.links.new(wear_ramp.outputs[0], w_mix.inputs[2])
        result = w_mix.outputs[0]

    ao_dist = 1.1 if profile in ("panel", "paver", "asphalt", "roof", "grass") else 0.75
    ao_min = 0.74 if profile == "survey" else 0.64
    ao_fac = 0.26 if profile == "survey" else 0.38
    result = _apply_ao(nt, result, distance=ao_dist, min_val=ao_min, strength=ao_fac)
    nt.links.new(result, bsdf.inputs["Base Color"])

    # Texture-driven roughness variation (breaks flat specular across stone/asphalt/wall).
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.22
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = r_lo
    r_map.inputs["To Max"].default_value = r_hi
    nt.links.new(tex.outputs["Color"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = height
    nt.links.new(bump_height, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _finish_glass(mat):
    """Dielectric coated architectural glazing with subtle per-room depth and pane ripple."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    name = mat.name.split(".")[0]
    smoke = name == "Glass_Smoke"
    balcony = name == "Balcony_Glass"
    skylight = name == "Library_Cap"
    base_rgb = tuple(bsdf.inputs["Base Color"].default_value[:3])

    _set_input(bsdf, "Metallic", 0.14 if skylight else 0.10 if not smoke else 0.08)
    _set_input(bsdf, "IOR", 1.52)
    _set_input(bsdf, "Specular IOR Level", 0.90)
    _set_input(bsdf, "Coat Weight", 0.88)
    _set_input(bsdf, "Coat Roughness", 0.015)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # World-space quantized room cells for subtle interior depth variation (no photo pasting).
    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (0.26, 0.26, 1.0 / 3.85)
    nt.links.new(geom.outputs["Position"], scale.inputs[0])
    quant = nt.nodes.new("ShaderNodeVectorMath")
    quant.operation = "FLOOR"
    nt.links.new(scale.outputs[0], quant.inputs[0])
    cell = nt.nodes.new("ShaderNodeTexWhiteNoise")
    cell.noise_dimensions = "3D"
    nt.links.new(quant.outputs[0], cell.inputs["Vector"])

    # Subtle vertical ceiling/blind band inside each storey.
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(scale.outputs[0], sep.inputs[0])
    frac = nt.nodes.new("ShaderNodeMath")
    frac.operation = "FRACT"
    nt.links.new(sep.outputs["Z"], frac.inputs[0])
    room_val = nt.nodes.new("ShaderNodeMixRGB")
    room_val.inputs[0].default_value = 0.30
    nt.links.new(cell.outputs["Value"], room_val.inputs[1])
    nt.links.new(frac.outputs[0], room_val.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    a, b = ramp.color_ramp.elements
    if smoke:
        a.position, b.position = 0.20, 0.85
        a.color = (*(v * 0.42 for v in base_rgb), 1.0)
        b.color = (*(v * 0.72 for v in base_rgb), 1.0)
    elif balcony:
        a.position, b.position = 0.15, 0.85
        a.color = (0.045, 0.085, 0.115, 1.0)
        b.color = (0.11, 0.19, 0.24, 1.0)
    elif skylight:
        a.position, b.position = 0.20, 0.85
        a.color = (0.14, 0.22, 0.30, 1.0)
        b.color = (0.34, 0.45, 0.56, 1.0)
    else:
        a.position, b.position = 0.18, 0.84
        a.color = (*(v * 0.38 for v in base_rgb), 1.0)
        b.color = (
            min(1.0, base_rgb[0] * 1.15 + 0.04),
            min(1.0, base_rgb[1] * 1.18 + 0.05),
            min(1.0, base_rgb[2] * 1.10 + 0.04),
            1.0,
        )
    nt.links.new(room_val.outputs[0], ramp.inputs[0])

    # Fresnel blends darker interior depth at steep angles with crisp sky tint at grazing angles.
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    glaze = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(lw.outputs["Facing"], glaze.inputs[0])
    nt.links.new(ramp.outputs["Color"], glaze.inputs[1])
    glaze.inputs[2].default_value = (
        min(1.0, base_rgb[0] * 1.25 + 0.08),
        min(1.0, base_rgb[1] * 1.32 + 0.10),
        min(1.0, base_rgb[2] * 1.38 + 0.14),
        1.0,
    )
    nt.links.new(glaze.outputs[0], bsdf.inputs["Base Color"])

    # Crisp glass roughness with tiny per-pane variation.
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["To Min"].default_value = 0.022 if not smoke else 0.035
    r_map.inputs["To Max"].default_value = 0.055 if not smoke else 0.072
    nt.links.new(cell.outputs["Value"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Gentle architectural tempered-glass pillowing so reflections ripple naturally across mullions.
    ripple = nt.nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 0.42
    ripple.inputs["Detail"].default_value = 2.0
    nt.links.new(geom.outputs["Position"], ripple.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.024
    bump.inputs["Distance"].default_value = 0.014
    nt.links.new(ripple.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _finish_solar(mat):
    """Photovoltaic silicon cell grid with subtle busbars and glossy glass coat."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    coord = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.38
    brick.inputs["Mortar Size"].default_value = 0.014
    brick.inputs["Mortar Smooth"].default_value = 0.08
    brick.inputs["Color1"].default_value = (0.022, 0.042, 0.078, 1.0)
    brick.inputs["Color2"].default_value = (0.032, 0.058, 0.105, 1.0)
    brick.inputs["Mortar"].default_value = (0.42, 0.46, 0.50, 1.0)
    nt.links.new(coord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Metallic", 0.28)
    _set_input(bsdf, "Roughness", 0.14)
    _set_input(bsdf, "Coat Weight", 0.72)
    _set_input(bsdf, "Coat Roughness", 0.03)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _finish_riprap(mat):
    """Fractured lakeshore rock with moss breakup and wet waterline darkening near z=-1.36 m."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    base_rgb = tuple(bsdf.inputs["Base Color"].default_value[:3])
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 1.8
    noise_macro.inputs["Detail"].default_value = 6.0
    noise_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_macro.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 11.0
    noise_fine.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    rock_ramp = nt.nodes.new("ShaderNodeValToRGB")
    a, b = rock_ramp.color_ramp.elements
    a.position, b.position = 0.25, 0.78
    a.color = (*(v * 0.62 for v in base_rgb), 1.0)
    b.color = (*(min(1.0, v * 1.28) for v in base_rgb), 1.0)
    nt.links.new(noise_macro.outputs["Fac"], rock_ramp.inputs[0])

    # Wet darkening and glossy sheen along Ming Lake's z = -1.36 m waterline.
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    wet = nt.nodes.new("ShaderNodeMapRange")
    wet.clamp = True
    wet.inputs["From Min"].default_value = -1.38
    wet.inputs["From Max"].default_value = -0.92
    wet.inputs["To Min"].default_value = 1.0
    wet.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], wet.inputs["Value"])

    dark_rock = nt.nodes.new("ShaderNodeMixRGB")
    dark_rock.blend_type = "MULTIPLY"
    dark_rock.inputs[2].default_value = (0.45, 0.46, 0.44, 1.0)
    nt.links.new(wet.outputs["Result"], dark_rock.inputs[0])
    nt.links.new(rock_ramp.outputs["Color"], dark_rock.inputs[1])

    shaded = _apply_ao(nt, dark_rock.outputs[0], distance=0.85, min_val=0.52, strength=0.48)
    nt.links.new(shaded, bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["To Min"].default_value = 0.84
    r_map.inputs["To Max"].default_value = 0.16
    nt.links.new(wet.outputs["Result"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    h_mix = nt.nodes.new("ShaderNodeMixRGB")
    h_mix.inputs[0].default_value = 0.45
    nt.links.new(noise_macro.outputs["Fac"], h_mix.inputs[1])
    nt.links.new(noise_fine.outputs["Fac"], h_mix.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.62
    bump.inputs["Distance"].default_value = 0.028
    nt.links.new(h_mix.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _finish_satin_metal(mat):
    """Subtle brushed architectural aluminium/steel sheen with crevice AO."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    base_rgb = tuple(bsdf.inputs["Base Color"].default_value[:3])
    base_rough = float(bsdf.inputs["Roughness"].default_value)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])

    tint = nt.nodes.new("ShaderNodeMixRGB")
    tint.inputs[1].default_value = (*(v * 0.94 for v in base_rgb), 1.0)
    tint.inputs[2].default_value = (*(min(1.0, v * 1.08) for v in base_rgb), 1.0)
    nt.links.new(noise.outputs["Fac"], tint.inputs[0])
    shaded = _apply_ao(nt, tint.outputs[0], distance=0.65, min_val=0.68, strength=0.32)
    nt.links.new(shaded, bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["To Min"].default_value = max(0.16, base_rough - 0.06)
    r_map.inputs["To Max"].default_value = min(0.55, base_rough + 0.08)
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])


def _finish_foliage(mat):
    """Backlit leaf translucency, waxy cuticle sheen and per-tree organic tone shift."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    if bsdf is None or bsdf.inputs["Base Color"].is_linked:
        return
    base_rgb = tuple(bsdf.inputs["Base Color"].default_value[:3])
    info = nt.nodes.new("ShaderNodeObjectInfo")
    hue_map = nt.nodes.new("ShaderNodeMapRange")
    hue_map.inputs["To Min"].default_value = 0.486
    hue_map.inputs["To Max"].default_value = 0.514
    nt.links.new(info.outputs["Random"], hue_map.inputs["Value"])
    val_map = nt.nodes.new("ShaderNodeMapRange")
    val_map.inputs["To Min"].default_value = 0.85
    val_map.inputs["To Max"].default_value = 1.15
    nt.links.new(info.outputs["Random"], val_map.inputs["Value"])

    # Named LeafTint so season.py:autumn() can cleanly swap seasonal base colors.
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "LeafTint"
    hsv.inputs["Color"].default_value = (*base_rgb, 1.0)
    nt.links.new(hue_map.outputs["Result"], hsv.inputs["Hue"])
    nt.links.new(val_map.outputs["Result"], hsv.inputs["Value"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    _set_input(bsdf, "Roughness", 0.48 if mat.name.startswith("Leaf_") else 0.56)
    _set_input(bsdf, "Subsurface Weight", 0.24)
    _set_input(bsdf, "Subsurface Scale", 0.045)
    _set_input(bsdf, "Specular IOR Level", 0.52)


def apply_finishes():
    for key, low, high, gloss in (
        ("Gate_Monument", "a58b81", "f7ddcb", 0.5),
        ("South_Polished_Base", "090709", "191517", 0.18),
    ):
        mat = bpy.data.materials.get(key)
        if mat and mat.node_tree:
            flecked_stone(mat, low, high, gloss)

    for mat in bpy.data.materials:
        if not mat or not mat.node_tree:
            continue
        base_name = mat.name.split(".")[0]
        if base_name in FINISHES:
            _finish_textured(mat, *FINISHES[base_name])
        elif base_name.startswith("Survey_Roof_"):
            _finish_textured(mat, "grey_plaster", 6.5, None, 0.0012, 0.64, 0.78, "survey")
        elif base_name in GLASS_NAMES:
            _finish_glass(mat)
        elif base_name in SOLAR_NAMES:
            _finish_solar(mat)
        elif base_name in RIPRAP_NAMES:
            _finish_riprap(mat)
        elif base_name in SATIN_METAL_NAMES:
            _finish_satin_metal(mat)
        elif base_name.startswith(("Leaf_", "Spray_", "Plant_", "Reed_", "West_Leaf")):
            _finish_foliage(mat)


def daylight(scene):
    """Natural Jiangnan sky panorama with subtle luminous horizon haze; separate sun casts shadows."""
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
    gain.inputs[1].default_value = 1.95
    gain.inputs[2].default_value = 1.48
    nt.links.new(path.outputs["Is Camera Ray"], gain.inputs[0])
    nt.links.new(gain.outputs[0], bg.inputs["Strength"])

    # Balanced airy cerulean saturation (replaces oversaturated 1.48x cyan sky).
    blue = nt.nodes.new("ShaderNodeHueSaturation")
    blue.inputs["Saturation"].default_value = 1.12
    nt.links.new(env.outputs["Color"], blue.inputs["Color"])

    # Gentle atmospheric horizon mist softens distant campus cutoffs in eye-level views.
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    haze_band = nt.nodes.new("ShaderNodeMapRange")
    haze_band.clamp = True
    haze_band.inputs["From Min"].default_value = -0.02
    haze_band.inputs["From Max"].default_value = 0.11
    haze_band.inputs["To Min"].default_value = 0.42
    haze_band.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], haze_band.inputs["Value"])

    cam_haze = nt.nodes.new("ShaderNodeMath")
    cam_haze.operation = "MULTIPLY"
    nt.links.new(haze_band.outputs["Result"], cam_haze.inputs[0])
    nt.links.new(path.outputs["Is Camera Ray"], cam_haze.inputs[1])

    sky_mix = nt.nodes.new("ShaderNodeMixRGB")
    sky_mix.inputs[2].default_value = (0.76, 0.84, 0.92, 1.0)
    nt.links.new(cam_haze.outputs[0], sky_mix.inputs[0])
    nt.links.new(blue.outputs["Color"], sky_mix.inputs[1])
    nt.links.new(sky_mix.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
