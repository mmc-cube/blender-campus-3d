"""
Phase 1 Gate: Overlay campus_layout.json building footprints onto the 2D reference map
to visually verify XY coordinates, scale, and orientation BEFORE any 3D modeling.

Usage:
  python verify_layout_overlay.py --layout campus_layout.json --map refs/campus_map_2d.png --out verify_layout.png
"""
import argparse
import json
import math
from PIL import Image, ImageDraw


CAT_COLORS = {
    "land":  (255, 210, 90, 180),
    "teach": (70, 230, 210, 160),
    "dorm":  (255, 145, 110, 160),
    "sport": (130, 235, 110, 160),
}


def world_to_px(x, y, origin_px, mpp):
    ox, oy = origin_px
    return (ox + x / mpp, oy - y / mpp)


def rect_corners(cx, cy, w, h, rot_deg):
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hh = w * 0.5, h * 0.5
    pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in pts]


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

    # Draw roads
    for r in data.get("roads", []):
        pts = [world_to_px(x, y, origin_px, mpp) for x, y in r["points_xy"]]
        w_px = max(2, int(round(r.get("width", 10.0) / mpp)))
        if len(pts) >= 2:
            dr.line(pts, fill=(90, 160, 255, 150), width=w_px)

    # Draw buildings
    for b in data.get("buildings", []):
        cx, cy = b["xy"]
        w, h = b["size_wh"]
        rot = b.get("rotation_deg", 0.0)
        corners_w = rect_corners(cx, cy, w, h, rot)
        corners_px = [world_to_px(x, y, origin_px, mpp) for x, y in corners_w]
        fill = CAT_COLORS.get(b.get("cat", "teach"), (200, 200, 200, 150))
        dr.polygon(corners_px, fill=fill, outline=(255, 255, 255, 240))
        ux, uy = world_to_px(cx, cy, origin_px, mpp)
        label = b.get("short_name") or b["id"]
        dr.text((ux - 14, uy - 6), label, fill=(10, 12, 18, 255))

    out_im = Image.alpha_composite(base, overlay).convert("RGB")
    out_im.save(args.out)
    print(f"LAYOUT_OVERLAY_DONE: {args.out} ({len(data.get('buildings', []))} buildings)")


if __name__ == "__main__":
    main()
