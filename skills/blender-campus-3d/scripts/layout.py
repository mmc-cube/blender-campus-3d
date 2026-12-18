"""Metric plan shared by the Blender build, reference overlay and printed map."""

import itertools
import json
import math
import os
from pathlib import Path

from facades import PROFILES


def require(condition, message):
    if not condition:
        raise ValueError(message)


def point(p):
    return (
        isinstance(p, list)
        and len(p) == 2
        and all(isinstance(v, (float, int)) and math.isfinite(v) for v in p)
    )


def finite(value):
    return isinstance(value, (float, int)) and math.isfinite(value)


def positive(value):
    return finite(value) and value > 0


def chinese_font(preferred=None, *, inscription=False):
    """Blender and Pillow share the same fallback fonts; never drop a sign silently."""
    brush = ("C:/Windows/Fonts/STXINGKA.TTF", "C:/Windows/Fonts/simkai.ttf")
    for path in (
        preferred,
        os.getenv("CAMPUS_FONT"),
        *(brush if inscription else ()),
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        *brush,
    ):
        if path and Path(path).is_file():
            return str(Path(path).resolve())
    raise FileNotFoundError(
        "Set CAMPUS_FONT to a Chinese .ttf/.ttc/.otf file, e.g. Noto Sans CJK."
    )


def load_layout(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    bounds = data["bounds_m"]
    for axis in "xy":
        require(
            positive(bounds[axis + "_max"] - bounds[axis + "_min"]),
            f"Invalid bounds: {axis}",
        )
    anchor = data.get("scale_anchor")
    if anchor:
        require(
            point(anchor["origin_px"]) and positive(anchor["meters_per_px"]),
            "Invalid scale_anchor",
        )
    if "boundary_xy" in data:
        require(
            len(data["boundary_xy"]) >= 3 and all(map(point, data["boundary_xy"])),
            "Invalid boundary_xy",
        )
    for group, minimum in (("roads", 2), ("waters", 3)):
        for feature in data.get(group, []):
            pts = feature["points_xy"]
            require(
                len(pts) >= minimum
                and all(map(point, pts))
                and all(a != b for a, b in itertools.pairwise(pts))
                and positive(feature.get("width", 10)),
                f"Invalid {group}: {feature['name']}",
            )
            validate_detail(feature, group, pts)
    ids = set()
    for b in data.get("buildings", []) + data.get("plazas", []):
        name = b.get("id") or b.get("name")
        if "outline_xy" in b:
            ring = b["outline_xy"]
            require(
                "id" not in b
                and isinstance(ring, list)
                and len(ring) >= 3
                and all(map(point, ring))
                and all(a != c for a, c in zip(ring, ring[1:] + ring[:1])),
                f"Invalid plaza boundary: {name}",
            )
        require(
            point(b["xy"])
            and point(b["size_wh"])
            and min(b["size_wh"]) > 0
            and math.isfinite(b.get("rotation_deg", 0))
            and math.isfinite(b.get("ground_z", 0)),
            f"Invalid footprint: {name}",
        )
    for b in data["buildings"]:
        key = b["id"]
        require(key and key not in ids, f"Empty or duplicate id: {key}")
        ids.add(key)
        require(
            positive(b.get("height", 18))
            and isinstance(b.get("floors", 1), int)
            and b.get("floors", 1) > 0,
            f"Invalid height/floors: {key}",
        )
        require(
            b.get("template", "slab")
            in {
                "slab",
                "library",
                "round",
                "arc",
                "auditorium",
                "archway",
                "gate",
                "track",
                "stand",
                "courts",
            },
            f"Unknown template: {key}",
        )
        if "roof_inset" in b:
            require(
                b.get("template") == "round"
                and finite(b["roof_inset"])
                and 0 <= b["roof_inset"] < b["size_wh"][0] / 2 - 0.26,
                f"Invalid roof inset: {key}",
            )
        if "entry_inscription" in b:
            labels = b["entry_inscription"]
            require(
                "entrance_angle_deg" in b
                and isinstance(labels, list)
                and len(labels) == 2
                and all(isinstance(s, str) and s for s in labels),
                f"Invalid entry inscription: {key}",
            )
        if "entrance_angle_deg" in b:
            require(
                b.get("template") == "library" and finite(b["entrance_angle_deg"]),
                f"Invalid entrance direction: {key}",
            )
        if "facade" in b:
            require(
                b.get("template", "slab") == "slab"
                and isinstance(b["facade"], str)
                and b["facade"] in PROFILES,
                f"Unknown facade: {key}",
            )
        if "stair_drum" in b:
            drum = b["stair_drum"]
            require(
                b.get("template") == "arc"
                and isinstance(drum, list)
                and len(drum) == 3
                and point(drum[:2])
                and positive(drum[2]),
                f"Invalid stair drum: {key}",
            )
        if "stone_wh" in b:
            stone = b["stone_wh"]
            require(
                b.get("template") == "gate"
                and point(stone)
                and min(stone) > 0
                and isinstance(b.get("parts"), list)
                and len(b["parts"]) == 3
                and all(
                    isinstance(part, list) and len(part) == 4 for part in b["parts"]
                )
                and b.get("height", 0) > 2.9
                and "sign_mount" in b,
                f"Invalid paired gate: {key}",
            )
        if "sign_mount" in b:
            mount = b["sign_mount"]
            require(
                b.get("sign")
                and isinstance(mount, list)
                and len(mount) == 5
                and all(map(finite, mount))
                and positive(mount[-1]),
                f"Invalid sign: {key}",
            )
        if b.get("template") == "courts":
            require(
                len(b["grid"]) == 2
                and all(isinstance(n, int) and n > 0 for n in b["grid"]),
                f"Invalid grid: {key}",
            )
        if b.get("template") == "track":
            require(
                b["size_wh"][1] > b["size_wh"][0],
                f"Track long axis must be local Y: {key}",
            )
        for part in b.get("parts", []):
            require(
                len(part) in (4, 5)
                and point(part[:2])
                and all(map(positive, part[2:]))
                and (len(part) == 4 or isinstance(part[4], int)),
                f"Invalid part: {key}",
            )
        if "stone_wh" in b:
            width, depth = b["stone_wh"]
            x, y, z, _, span = b["sign_mount"]
            require(
                abs(x) + span / 2 < width / 2
                and y < -depth / 2
                and 0 < z < b["height"]
                and width < b["parts"][0][2]
                and depth < b["parts"][0][3],
                f"Bad gate sign or stone: {key}",
            )
    # Blender object IDs are case-sensitive (Hall vs HALL); Windows JPEG names are not.
    view_names = {
        "campus",
        "cam_phase5_preset",
        "orthomapcam",
        "map",
        "cover",
    }
    for view in data.get("views", []):
        name = view["name"]
        require(
            isinstance(name, str)
            and name.replace("_", "").isalnum()
            and name not in ids
            and name.casefold() not in view_names
            and len(name.encode()) <= 63,
            f"Invalid or duplicate camera name: {name}",
        )
        view_names.add(name.casefold())
        require(
            view.get("lighting", "morning")
            in ("morning", "autumn", "twilight", "west"),
            f"Unknown lighting: {name}",
        )
        if "focus_material" in view:
            require(
                view.get("feature") in ids
                and isinstance(view["focus_material"], str)
                and view["focus_material"],
                f"Invalid camera focus: {name}",
            )
        if "feature" in view:
            require(view["feature"] in ids, f"Unknown feature for camera: {name}")
        for key in ("eye", "target") if "eye" in view else ("target",):
            vec = view.get(key)
            require(
                isinstance(vec, list) and len(vec) == 3 and all(map(finite, vec)),
                f"Invalid {name}.{key}",
            )
        if "eye" in view:
            require(
                view["eye"][:2] != view["target"][:2]
                and positive(view.get("lens_mm"))
                and isinstance(view.get("level", True), bool),
                f"Invalid perspective camera: {name}",
            )
        else:
            require(
                positive(view.get("span"))
                and finite(view.get("azimuth"))
                and finite(view.get("elevation")),
                f"Invalid orthographic camera: {name}",
            )
    return data


def validate_detail(feature, group, pts):
    """Reject bad indices and dimensions before invoking Blender."""
    label = feature["name"]
    for key in ("bridges", "crossings", "shoreline"):
        for pair in feature.get(key, []):
            msg = f"Invalid {key}: {label}"
            require(point(pair), msg)
            a, b = pair
            require(type(a) is int and 0 <= a < len(pts) - 1, msg)
            if key == "crossings":
                require(
                    group == "roads"
                    and feature.get("kind") != "walk"
                    and 2.7 <= b <= math.dist(pts[a], pts[a + 1]) - 2.7,
                    msg,
                )
            else:
                require(type(b) is int and a < b < len(pts), msg)
                if key == "bridges":
                    require(
                        group == "roads"
                        and feature.get("kind") == "walk"
                        and b == a + 1,
                        msg,
                    )
                else:
                    require(group == "waters", msg)
    if "pergola" in feature:
        spec = feature["pergola"]
        require(
            isinstance(spec, dict)
            and point(spec.get("xy"))
            and positive(spec.get("radius"))
            and spec["radius"] > 2.18
            and point(spec.get("angles"))
            and 0 < spec["angles"][1] - spec["angles"][0] < 360,
            f"Invalid pergola: {label}",
        )
    for item in feature.get("islands", []):
        require(
            point(item.get("xy"))
            and point(item.get("size_wh"))
            and min(item["size_wh"]) > 0
            and finite(item.get("rotation_deg", 0))
            and item.get("style") in ("shelter", "copse"),
            f"Invalid island: {label}",
        )


def boundary(data):
    r = data["bounds_m"]
    return data.get(
        "boundary_xy",
        [
            (r["x_min"], r["y_min"]),
            (r["x_max"], r["y_min"]),
            (r["x_max"], r["y_max"]),
            (r["x_min"], r["y_max"]),
        ],
    )


def local_to_world(p, item):
    a = math.radians(item.get("rotation_deg", 0))
    c, s = math.cos(a), math.sin(a)
    x, y = item["xy"]
    return x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c


def ellipse(x, y, rx, ry, steps=48, start=0, sweep=360):
    return [
        (x + rx * math.cos(a), y + ry * math.sin(a))
        for a in (
            math.radians(start + sweep * i / steps)
            for i in range(steps + int(sweep != 360))
        )
    ]


def stadium(rx, ry, inset=0):
    r, offset = rx - inset, ry - rx
    return ellipse(0, offset, r, r, 36, 0, 180) + ellipse(
        0, -offset, r, r, 36, 180, 180
    )


def blocks(b):
    """Local center, dimensions, number of floors and height of each wing."""
    height = b.get("height", 18)
    floors = b.get("floors", max(1, round(height / 4)))
    for part in b.get("parts") or [[0, 0, *b["size_wh"]]]:
        n = part[4] if len(part) > 4 else floors
        yield *part[:4], n, height * n / floors


def footprint(item):
    """One local polygon per wing. Keep courtyards open in every representation."""
    kind = item.get("template")
    if item.get("shape") == "ellipse" or kind in ("library", "round"):
        yield ellipse(0, 0, *(v / 2 for v in item["size_wh"]))
    elif kind == "track":
        yield stadium(*(v / 2 for v in item["size_wh"]))
    elif kind == "arc":
        r = item["size_wh"][0] / 2
        yield ellipse(0, 0, r, r, 32, 0, 85) + ellipse(
            0, 0, r * 0.72, r * 0.72, 32, 85, -85
        )
        if "stair_drum" in item:
            x, y, radius = item["stair_drum"]
            yield ellipse(x, y, radius, radius)
    else:
        for x, y, w, d, _, _ in blocks(item):
            yield [
                (x - w / 2, y - d / 2),
                (x + w / 2, y - d / 2),
                (x + w / 2, y + d / 2),
                (x - w / 2, y + d / 2),
            ]


def outlines(item):
    if "outline_xy" in item:
        return [item["outline_xy"]]
    return [[local_to_world(p, item) for p in poly] for poly in footprint(item)]


def map_frame(bounds, width, height, margin):
    xmin, xmax, ymin, ymax = bounds[:4]
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    mpp = margin * max((xmax - xmin) / width, (ymax - ymin) / height)
    return {
        "center": [cx, cy],
        "origin_px": [width / 2 - cx / mpp, height / 2 + cy / mpp],
        "meters_per_px": mpp,
        "width": width,
        "height": height,
    }


def world_to_px(x, y, origin_px, mpp):
    return origin_px[0] + x / mpp, origin_px[1] - y / mpp
