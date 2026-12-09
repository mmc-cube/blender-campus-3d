"""
Phase 1 Gate: Overlay campus_layout.json buildings, connectors (CONN_*), roads,
and plazas onto the 2D reference map with crisp Chinese labels BEFORE any 3D modeling.

Usage:
  python verify_layout_overlay.py --layout campus_layout.json --map refs/campus_sat_z18.png --out build/verify_layout_phase1.png
"""
import argparse
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont


CAT_COLORS = {
    "land":  (255, 210, 90, 175),
    "teach": (70, 230, 210, 150),
    "dorm":  (255, 145, 110, 150),
    "sport": (130, 235, 110, 150),
}
CONN_COLOR = (255, 60, 120, 210)
PLAZA_COLOR = (195, 110, 255, 130)
ROAD_COLOR = (90, 160, 255, 145)


def load_cn_font(size):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def world_to_px(x, y, origin_px, mpp):
    ox, oy = origin_px
    return (ox + x / mpp, oy - y / mpp)


def rect_corners(cx, cy, w, h, rot_deg):
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hh = w * 0.5, h * 0.5
    pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in pts]


def draw_centered_text(dr, x, y, text, font, fill=(255, 255, 255, 255)):
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x - tw * 0.5 + 1, y - th * 0.5 + 1), text, font=font, fill=(0, 0, 0, 230))
    dr.text((x - tw * 0.5, y - th * 0.5), text, font=font, fill=fill)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layout", required=True)
    p.add_argument("--map", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    data = json.load(open(args.layout, "r", encoding="utf-8"))
    anchor = data["scale_anchor"]
    origin_px = anchor["origin_px"]
    mpp = float(anchor["meters_per_px"])

    base = Image.open(args.map).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    font_b = load_cn_font(15)
    font_p = load_cn_font(17)

    # 1. Draw plazas first (translucent violet + bright outline)
    for pl in data.get("plazas", []):
        cx, cy = pl["xy"]
        w, h = pl["size_wh"]
        corners_px = [world_to_px(x, y, origin_px, mpp) for x, y in rect_corners(cx, cy, w, h, 0.0)]
        dr.polygon(corners_px, fill=PLAZA_COLOR, outline=(245, 200, 255, 255), width=2)

    # 2. Draw roads
    for r in data.get("roads", []):
        pts = [world_to_px(x, y, origin_px, mpp) for x, y in r["points_xy"]]
        w_px = max(2, int(round(r.get("width", 10.0) / mpp)))
        if len(pts) >= 2:
            dr.line(pts, fill=ROAD_COLOR, width=w_px)

    # 3. Draw buildings & highlight CONN_* corridors distinctly
    for b in data.get("buildings", []):
        cx, cy = b["xy"]
        w, h = b["size_wh"]
        rot = b.get("rotation_deg", 0.0)
        corners_px = [world_to_px(x, y, origin_px, mpp) for x, y in rect_corners(cx, cy, w, h, rot)]
        is_conn = b["id"].startswith("CONN_")
        fill = CONN_COLOR if is_conn else CAT_COLORS.get(b.get("cat", "teach"), (200, 200, 200, 150))
        outline = (255, 255, 0, 255) if is_conn else (255, 255, 255, 240)
        dr.polygon(corners_px, fill=fill, outline=outline, width=2 if is_conn else 1)
        if not is_conn:
            ux, uy = world_to_px(cx, cy, origin_px, mpp)
            draw_centered_text(dr, ux, uy, b.get("short_name") or b["id"], font_b)

    # 4. Draw plaza labels on top
    for pl in data.get("plazas", []):
        ux, uy = world_to_px(*pl["xy"], origin_px, mpp)
        draw_centered_text(dr, ux, uy, pl.get("short_name") or pl["name"], font_p, fill=(255, 235, 255, 255))

    out_im = Image.alpha_composite(base, overlay).convert("RGB")
    out_im.save(args.out)
    print(f"LAYOUT_OVERLAY_DONE: {args.out} ({len(data.get('buildings', []))} buildings, {len(data.get('roads', []))} roads, {len(data.get('plazas', []))} plazas)")


if __name__ == "__main__":
    main()
