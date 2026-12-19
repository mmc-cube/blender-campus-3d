"""Print-ready legend, scale, north arrow and collision-aware Chinese labels."""

import json
from pathlib import Path

from layout import world_to_px
from PIL import Image, ImageDraw
from verify_layout_overlay import label_center, load_cn_font

PALETTE = {"land": "#86412a", "teach": "#104867", "dorm": "#664865", "sport": "#205844"}


def overlaps(a, b, gap=5):
    return (
        a[0] < b[2] + gap
        and b[0] < a[2] + gap
        and a[1] < b[3] + gap
        and b[1] < a[3] + gap
    )


def label_positions(data, frame, font, reserved=()):
    boxes = list(reserved)
    for b in sorted(data["buildings"], key=lambda v: v.get("tier") != "hero"):
        if not b.get("label", not b["id"].startswith("CONN_")):
            continue
        text = b.get("short_name") or b.get("name") or b["id"]
        x, y = world_to_px(*label_center(b), frame["origin_px"], frame["meters_per_px"])
        w, h = font.getlength(text) / 2 + 10, font.size / 2 + 7
        for row in (0, -1, 1, -2, 2, -3, 3, -4, 4):
            cy = y + (2 * h + 7) * row
            rect = [x - w, cy - h, x + w, cy + h]
            if (
                rect[0] < 0
                or rect[1] < 0
                or rect[2] > frame["width"]
                or rect[3] > frame["height"]
            ):
                continue
            if not any(overlaps(rect, other) for other in boxes):
                boxes.append(rect)
                yield text, rect, (x, y), PALETTE.get(b.get("cat"), PALETTE["teach"])
                break
        else:
            raise ValueError(
                f"No space for {text}; increase map resolution or set label=false"
            )


def labeled_map(data, out):
    out = Path(out)
    frame = json.loads((out / "map_projection.json").read_text(encoding="utf-8"))
    im = Image.open(out / "2d_map.png").convert("RGB")
    w, h = im.size
    if [w, h] != [frame["width"], frame["height"]]:
        raise ValueError("Projection and map dimensions differ")
    d = ImageDraw.Draw(im)
    fg, muted, gold = "#f5f6f1", "#a4c3ce", "#f4c773"
    title, label, small = (load_cn_font(px) for px in (67, 20, 24))
    d.text((74, 68), data["project_name"], fill=fg, font=title)
    d.text((78, 175), "校园导览   /   CAMPUS MAP", font=load_cn_font(30), fill=gold)
    d.text((78, 240), data.get("address", ""), font=small, fill=muted)
    for i, (key, name) in enumerate(
        zip(PALETTE, ("公共地标", "教学科研", "生活服务", "体育运动"))
    ):
        x, y = 78 + i % 2 * 194, 345 + i // 2 * 65
        d.rounded_rectangle(
            (x, y, x + 34, y + 34), radius=8, fill=PALETTE[key], outline=fg, width=2
        )
        d.text((x + 51, y + 16), name, font=small, fill=fg, anchor="lm")
    d.text((78, 497), "示意模型  ·  非测绘图", font=label, fill=muted)
    x, y = w - 168, 155
    d.text((x, y - 45), "N", font=load_cn_font(33), fill=fg, anchor="mm")
    d.polygon([(x, y), (x - 31, y + 93), (x, y + 70)], fill=fg)
    d.polygon([(x, y), (x + 31, y + 93), (x, y + 70)], fill=gold)
    length = 100 / frame["meters_per_px"]
    d.line((x - length, y + 168, x, y + 168), fill=fg, width=5)
    for u, text in ((x - length, "0"), (x, "100 m")):
        d.line((u, y + 153, u, y + 170), fill=fg, width=4)
        d.text((u, y + 133), text, fill=fg, font=label, anchor="mm")
    for text, rect, (u, v), color in label_positions(data, frame, label):
        cy = (rect[1] + rect[3]) / 2
        if abs(v - cy) > 2:
            d.line((u, v, u, cy), fill=color, width=3)
            d.ellipse((u - 4, v - 4, u + 4, v + 4), fill=fg, outline=color, width=2)
        d.rounded_rectangle(rect, radius=8, fill=color, outline=fg, width=2)
        d.text((u, cy - 1), text, font=label, fill="white", anchor="mm")
    for lake in data.get("waters", []):
        if lake.get("label"):
            p = world_to_px(*lake["label"], frame["origin_px"], frame["meters_per_px"])
            d.text(p, lake["name"], fill=fg, font=load_cn_font(32), anchor="mm")
    im.save(out / "2d_map_labeled.png")


def sheet(paths, output, captions):
    w, h = 1120, 710
    columns = 4 if len(paths) >= 16 else 3 if len(paths) >= 9 else 2
    rows = (len(paths) + columns - 1) // columns
    board = Image.new("RGB", ((w + 6) * columns + 6, (h + 6) * rows + 6), "#142b3a")
    d = ImageDraw.Draw(board)
    font = load_cn_font(27)
    for i, (path, caption) in enumerate(zip(paths, captions)):
        x, y = i % columns * (w + 6) + 6, i // columns * (h + 6) + 6
        image = Image.open(path).convert("RGB")
        image.thumbnail((w, h - 58), Image.Resampling.LANCZOS)
        board.paste(
            image, (x + (w - image.width) // 2, y + (h - 58 - image.height) // 2)
        )
        d.text((x + 18, y + h - 32), caption, font=font, fill="#f0f4f5", anchor="lm")
    board.save(output)
