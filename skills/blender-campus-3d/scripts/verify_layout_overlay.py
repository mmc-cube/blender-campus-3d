"""Draw the same metric footprints used for modeling. --map requires a calibrated scale_anchor."""

import argparse
from pathlib import Path

from layout import boundary, chinese_font, load_layout, map_frame, outlines, world_to_px
from PIL import Image, ImageDraw, ImageFont

COLORS = {"land": "#ffb849", "teach": "#2acfc4", "dorm": "#f88964", "sport": "#abe75e"}


def load_cn_font(size, font_path=None):
    return ImageFont.truetype(chinese_font(font_path), size)


def label_center(b):
    if b.get("template") == "arc":
        return [p + d * 0.30 for p, d in zip(b["xy"], b["size_wh"])]
    return b["xy"]


def overlay(data, map_path=None):
    if map_path:
        anchor = data["scale_anchor"]
        base = Image.open(map_path).convert("RGBA")
    else:
        r = data["bounds_m"]
        anchor = map_frame(
            [r["x_min"], r["x_max"], r["y_min"], r["y_max"]], 2000, 2000, 1.07
        )
        base = Image.new("RGBA", (2000, 2000), "#142736")
    mpp = anchor["meters_per_px"]

    def px(p):
        return world_to_px(*p, anchor["origin_px"], mpp)

    layer = Image.new("RGBA", base.size)
    dr = ImageDraw.Draw(layer)
    dr.polygon(
        list(map(px, boundary(data))),
        fill=None if map_path else "#284c47",
        outline="#ffdc73",
        width=4,
    )
    for water in data.get("waters", []):
        dr.polygon(
            list(map(px, water["points_xy"])),
            fill="#269edc80",
            outline="#abebff",
            width=2,
        )
    for pl in data.get("plazas", []):
        for poly in outlines(pl):
            dr.polygon(
                list(map(px, poly)), fill="#ab7ce577", outline="#f2d2ff", width=2
            )
    for road in data.get("roads", []):
        dr.line(
            list(map(px, road["points_xy"])),
            fill="#7bbdffe0" if road.get("kind") != "walk" else "#cee3ffc0",
            width=max(2, round(road.get("width", 10) / mpp)),
            joint="curve",
        )
    for b in data["buildings"]:
        color = (
            "#ff3578"
            if b["id"].startswith("CONN_")
            else COLORS.get(b.get("cat"), "#eaeaea")
        )
        for poly in outlines(b):
            dr.polygon(list(map(px, poly)), fill=color + "75", outline=color, width=3)
    out = Image.alpha_composite(base, layer).convert("RGB")
    dr = ImageDraw.Draw(out)
    font = load_cn_font(18)
    for item in data.get("plazas", []) + data["buildings"]:
        if not item.get("label", not item.get("id", "").startswith("CONN_")):
            continue
        name = item.get("short_name") or item.get("name") or item["id"]
        x, y = px(label_center(item))
        if "id" not in item:
            y += 0.34 * item["size_wh"][1] / mpp
        dr.text(
            (x, y),
            name,
            font=font,
            anchor="mm",
            stroke_width=2,
            stroke_fill="#0c2036",
            fill="white" if "id" in item else "#ffdbff",
        )
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layout", required=True)
    p.add_argument("--map")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    overlay(load_layout(args.layout), args.map).save(args.out)
    print(f"LAYOUT_OVERLAY_DONE: {args.out}")


if __name__ == "__main__":
    main()
