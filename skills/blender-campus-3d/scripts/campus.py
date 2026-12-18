"""The same plan is used for massing, detailed construction and export."""

import hashlib
from pathlib import Path

import bpy
import landmarks
import landscape
import library
import south_gate
import sports
from building_templates import add_wings
from geometry import Mesh, material
from grove import grove
from layout import blocks, boundary, footprint
from library_entry import entry_signs

GROUPS = (
    "01_Terrain_Roads",
    "02_Hero_Landmarks",
    "03_Teaching_Zones",
    "04_Dorms_Living",
    "05_Sports_Grounds",
    "06_Foliage_Props",
)
BUILDERS = {
    "library": library.library,
    "archway": library.archway,
    "arc": landmarks.curved,
    "round": landmarks.curved,
    "auditorium": landmarks.auditorium,
    "gate": landmarks.gate,
    "track": sports.track,
    "stand": sports.stand,
    "courts": sports.courts,
    "slab": add_wings,
}


def build(data, detail, *, layout_path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["campus_outline"] = boundary(data)
    scene["project_name"] = data["project_name"]
    cols = [bpy.data.collections.new(name) for name in GROUPS]
    for col in cols:
        scene.collection.children.link(col)
    terrain = landscape.base(data, cols[0])
    if layout_path is not None:
        # The base is present in both exports. Normalize BOM and CRLF on both sides.
        text = Path(layout_path).read_text(encoding="utf-8-sig")
        terrain["layout_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    shrubs = landscape.pave(data, cols[0], detail)
    for b in data["buildings"]:
        m = Mesh()
        cat = b.get("cat", "teach")
        group = {"land": 1, "dorm": 3, "sport": 4}.get(cat, 2)
        if b.get("tier") == "hero":
            group = 1
        col = cols[group]
        if "stone_wh" in b:
            south_gate.model(m, b, detail)
        elif detail:
            BUILDERS[b.get("template", "slab")](m, b)
        elif "entrance_angle_deg" in b:
            library.library(m, b, massing=True)
        elif b.get("template") == "archway":
            library.archway(m, b)
        else:
            color = {"land": "ffcf8d", "sport": "b8cecd", "dorm": "e4d6c8"}.get(
                cat, "efeee8"
            )
            heights = [t[-1] for t in blocks(b)]
            if "stair_drum" in b:
                heights.append(heights[0])
            for ring, height in zip(footprint(b), heights, strict=True):
                m.prism(ring, 0, height, material("Massing_" + cat, color))
        obj = m.link(
            b["id"], col, (*b["xy"], b.get("ground_z", 0)), b.get("rotation_deg", 0)
        )
        obj["campus_id"] = b["id"]
        obj["display_name"] = b.get("name", b["id"])
        obj["category"] = cat
        if detail and b.get("entry_inscription"):
            entry_signs(obj, b, col)
        if detail and b.get("sign"):
            landmarks.add_inscription(obj, b, col)
    if detail:
        sites = landscape.tree_sites(data)
        landscape.plant(sites, 42, cols[5])
        grove(sites, 42, cols[5], shrubs)
        scene["tree_count"] = len(sites)
    stage = Mesh()
    stage.box(
        0,
        0,
        min(-12, data["bounds_m"].get("z_min", 0) - 12),
        30000,
        30000,
        0.25,
        material("Studio", "aac0c9", 0.91),
    )
    obj = stage.link("Studio_Backdrop")
    obj["backdrop"] = True
    obj.hide_select = True
    bpy.context.view_layer.update()
    return scene
