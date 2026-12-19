"""The same plan is used for massing, detailed construction and export."""

import hashlib
from pathlib import Path

import bpy
import landmarks
import landscape
import library
import meiyuan
import site_details
import south_gate
import sports
import west_gate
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
    "meiyuan": meiyuan.model,
    "survey": site_details.survey,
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
    by_id = {b["id"]: b for b in data["buildings"]}
    for b in data["buildings"]:
        m = Mesh()
        cat = b.get("cat", "teach")
        group = {"land": 1, "dorm": 3, "sport": 4}.get(cat, 2)
        if b.get("tier") == "hero":
            group = 1
        col = cols[group]
        if "stone_wh" in b:
            south_gate.model(m, b, detail)
        elif b.get("gate_style") == "west":
            west_gate.model(m, b, detail)
        elif b.get("gate_style") == "east":
            site_details.survey(m, b)
        elif "cross_gable" in b:
            from auditorium import cross_gable

            cross_gable(m, b, detail)
        elif b.get("template") == "arena":
            bridge = by_id.get("CONN_GYM") if b["id"] == "GYM" else None
            site_details.arena(m, b, massing=not detail, bridge=bridge)
        elif b.get("template") == "gallery":
            stand = by_id.get("STAND") if b["id"] == "CONN_GYM" else None
            site_details.gallery(m, b, stand=stand)
        elif detail:
            BUILDERS[b.get("template", "slab")](m, b)
        elif b.get("template") == "stand" and "landing" in b:
            sports.stand(m, b, massing=True)
        elif "entrance_angle_deg" in b:
            library.library(m, b, massing=True)
        elif b.get("id") == "LIB_ANNEX" and b.get("template") == "round":
            radius = b["size_wh"][0] / 2
            m.cylinder(
                0,
                0,
                0,
                radius,
                b["height"],
                material("Massing_land", "ffcf8d"),
                48,
                radius - b["roof_inset"],
            )
        elif b.get("template") == "archway":
            library.archway(m, b)
        else:
            color = {"land": "ffcf8d", "sport": "b8cecd", "dorm": "e4d6c8"}.get(
                cat, "efeee8"
            )
            heights = [t[-1] for t in blocks(b)]
            if "stair_drum" in b or b.get("straight") == "west":
                heights.append(heights[0])
            for ring, height in zip(footprint(b), heights, strict=True):
                m.prism(ring, 0, height, material("Massing_" + cat, color))
        if detail and b.get("roof_bands"):
            site_details.roof_bands(m, b)
        obj = m.link(
            b["id"], col, (*b["xy"], b.get("ground_z", 0)), b.get("rotation_deg", 0)
        )
        obj["campus_id"] = b["id"]
        obj["display_name"] = b.get("name", b["id"])
        obj["category"] = cat
        if b.get("basis"):
            obj["evidence_note"] = b["basis"]
        if detail and b.get("entry_inscription"):
            entry_signs(obj, b, col)
        if detail and b.get("sign"):
            finish = (
                material("Sign_Plum", "9454b8", 0.37, 0.16)
                if b["id"] == "MEI_FOOD"
                else None
            )
            if b["id"] == "ACTIVITY":
                finish = material("Sign_Activity", "925724", 0.38, 0.46)
            if b["id"] == "GYM":
                finish = material("Sign_Gym", "c08a3d", 0.29, 0.52)
            landmarks.add_inscription(obj, b, col, finish=finish)
            if b.get("gate_style") == "west":
                west_gate.plaque(obj, b, col)
    if detail:
        sites = landscape.tree_sites(data)
        scales = [landscape.tree_scale(data, p[:2]) for p in sites]
        landscape.plant(sites, 42, cols[5], scales=scales)
        grove(sites, 42, cols[5], shrubs, scales=scales)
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
