"""Metric plan shared by the Blender build, reference overlay and printed map."""

import itertools
import json
import math
import os
from pathlib import Path

from facades import PROFILES

GALLERY_DECK = 0.43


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
    return type(value) in (float, int) and math.isfinite(value)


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
    for zone in data.get("planting_zones", []):
        ring = zone.get("outline_xy") if isinstance(zone, dict) else None
        require(
            isinstance(ring, list)
            and len(ring) >= 3
            and all(map(point, ring))
            and finite(zone.get("scale"))
            and (zone["scale"] == 0 or 0.5 <= zone["scale"] <= 1),
            "Invalid planting zone",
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
                "arena",
                "survey",
                "meiyuan",
                "gallery",
                "stand",
                "courts",
            },
            f"Unknown template: {key}",
        )
        if b.get("template") == "meiyuan":
            require(
                key in {"MEI_1", "MEI_2", "MEI_3", "MEI_FOOD"} and "floors" in b,
                f"Invalid Meiyuan block: {key}",
            )
        if "cross_gable" in b:
            roof = b["cross_gable"]
            w, d = b["size_wh"]
            require(
                b.get("template") == "auditorium"
                and d >= w >= 44
                and "sign_mount" in b
                and isinstance(roof, dict)
                and all(
                    positive(roof.get(field))
                    for field in ("cap_width", "terrace_width", "eave_z", "ridge_z")
                )
                and 4 < roof["cap_width"] < roof["terrace_width"] / 1.6 < w / 1.6
                and 11 < roof["eave_z"] < roof["ridge_z"] < b["height"] - 3,
                f"Invalid cross gable: {key}",
            )
        if "end_rise" in b:
            require(
                b.get("gate_style") == "west"
                and positive(b["end_rise"])
                and b["height"] - b["end_rise"] > 9
                and 0.3 < b["end_rise"] < 2,
                f"Invalid gate crown: {key}",
            )
        if "gate_style" in b:
            require(
                b.get("template") == "gate"
                and b["gate_style"] in ("west", "east")
                and "stone_wh" not in b
                and (
                    b["gate_style"] == "east"
                    or (
                        b["size_wh"] == [56, 6]
                        and b["height"] > 9
                        and b.get("parts")
                        in (
                            [[0, 0, 18, 6], [-24, 0, 8, 6], [24, 0, 8, 6]],
                            [[0, 0, 19.1, 6], [-24.5, 0, 7, 6], [24.5, 0, 7, 6]],
                        )
                    )
                ),
                f"Invalid side entrance: {key}",
            )
        if b.get("template") == "arena":
            require(
                len(b.get("parts", [])) == 2 and b["height"] > 12,
                f"Invalid twin halls: {key}",
            )
        if "southwest_cut" in b:
            cut = b["southwest_cut"]
            require(
                b.get("template") == "survey"
                and point(cut)
                and all(0 < c < dim for c, dim in zip(cut, next(blocks(b))[2:4])),
                f"Invalid corner cut: {key}",
            )
        for band in b.get("roof_bands", []):
            require(
                isinstance(band, list)
                and len(band) == 5
                and point(band[:2])
                and all(map(positive, band[2:]))
                and type(band[4]) is int
                and band[4] in {row[4] for row in blocks(b)},
                f"Invalid roof band: {key}",
            )
        if "landing" in b:
            loc = b["landing"]
            w, d = b["size_wh"]
            require(
                b.get("template") == "stand"
                and isinstance(loc, list)
                and len(loc) == 3
                and all(map(finite, loc))
                and abs(loc[0]) + 2.5 < d / 2
                and 0 < loc[1] < 3.2 < w * 0.32
                and GALLERY_DECK < loc[2] < 0.83 * b["height"] - 2.75,
                f"Invalid stand landing: {key}",
            )
        if "straight" in b:
            require(
                b.get("template") == "track" and b["straight"] == "west",
                f"Invalid straight: {key}",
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
        if "stone_top" in b:
            require("stone_wh" in b, f"Monument without stone: {key}")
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
        if "sign_height" in b:
            require(
                positive(b["sign_height"])
                and "sign_mount" in b
                and ("stone_wh" in b or b.get("gate_style") == "west"),
                f"Invalid lettering height: {key}",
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
            if b.get("gate_style") == "west" and "sign_height" in b:
                upper = b["height"] - b.get("end_rise", 0)
                half = b["sign_height"] / 2
                require(
                    upper - 3.47 < mount[2] - half
                    and mount[2] + half < upper - 0.34
                    and abs(mount[0]) + mount[4] / 2 < b["parts"][0][2] / 2,
                    f"Lettering outside lintel: {key}",
                )
        if b.get("template") == "courts":
            require(
                len(b["grid"]) == 2
                and all(isinstance(n, int) and n > 0 for n in b["grid"]),
                f"Invalid grid: {key}",
            )
            for gap in b.get("row_gaps", []):
                require(
                    point(gap)
                    and all(
                        type(c) is int and 0 <= c < n for c, n in zip(gap, b["grid"])
                    ),
                    f"Invalid court cell: {key}",
                )
        if "lanes" in b:
            require(
                b.get("template") == "track"
                and b.get("straight") is None
                and b["lanes"] == 8,
                f"Only the eight-lane main track is calibrated: {key}",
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
            top = b.get("stone_top", b["height"])
            half = b.get("sign_height", 0) / 2
            require(
                positive(top) and 0.9 < top <= b["height"],
                f"Invalid monument height: {key}",
            )
            require(
                abs(x) + span / 2 < width / 2
                and y < -depth / 2
                and (0.66 if half else 0) < z - half
                and z + half < top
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
    validate_levels(data)
    return data


def quay_profile(plaza):
    """Split the measured plan at the head of a curved flight, not its toe."""
    ring = plaza.get("outline_xy", [])
    quay = plaza["quay"]
    msg = f"Invalid quay: {plaza['name']}"
    require(isinstance(quay, dict) and plaza.get("style") == "terrace", msg)
    edge = quay.get("edge")
    require(
        point(edge)
        and all(type(i) is int for i in edge)
        and 0 <= edge[0] < edge[1] < len(ring),
        msg,
    )
    x, y = plaza["xy"]
    w, d = plaza["size_wh"]
    start, end = edge
    angles = []
    for u, v in ring[start : end + 1]:
        a, b = (u - x) / w, (v - y) / d
        require(abs(math.hypot(a, b) - 0.5) < 0.001, msg)
        angle = round(math.degrees(math.atan2(b, a)))
        require(not angles or angle < angles[-1], msg)
        angles.append(angle)
    first, last = angles[-1], angles[0]
    previous = first
    flights = quay.get("flights")
    require(isinstance(flights, list) and flights, msg)
    for f in flights:
        require(
            point(f)
            and all(type(v) is int for v in f)
            and previous < f[0] < f[1] < last,
            msg,
        )
        previous = f[1]
    if "planted_edge" in quay:
        edge = quay["planted_edge"]
        require(isinstance(edge, dict), msg)
        index, bank = edge.get("start"), edge.get("bank_xy")
        require(
            type(index) is int
            and index >= 0
            and isinstance(bank, list)
            and len(bank) >= 2
            and index + len(bank) - 1 <= start
            and all(map(point, bank)),
            msg,
        )
        # Matching sections must extend outwards, never fold back over
        # one another into the building's terrace (clockwise in plan).
        for i, (a, b) in enumerate(itertools.pairwise(bank), index):
            quad = [ring[i], a, b, ring[i + 1]]
            for j, p in enumerate(quad):
                u, v = quad[j - 2], quad[j - 1]
                cross = (v[0] - u[0]) * (p[1] - v[1]) - (v[1] - u[1]) * (p[0] - v[0])
                require(cross < -0.001, msg)
    # Tree centres belong to the raised beds, never the flights or the lower walk.
    trees = quay.get("trees_deg", [])
    require(isinstance(trees, list) and all(map(finite, trees)), msg)
    previous = first - 2
    for angle in trees:
        require(
            first + 3 <= angle <= last - 3
            and angle - previous >= 5
            and all(angle <= a - 3 or angle >= b + 3 for a, b in flights),
            msg,
        )
        previous = angle
    # Twin fixtures sit on the soil shelf, never on the stair nosings.
    pairs = quay.get("pole_pairs", [])
    require(isinstance(pairs, list), msg)
    previous = first - 1
    for pair in pairs:
        require(
            isinstance(pair, list) and len(pair) == 3 and all(map(finite, pair)), msg
        )
        left, right, k = pair
        require(
            first + 0.4 <= left < right <= last - 0.4
            and left - previous >= 1
            and right - left >= 1
            and 0.416 <= k <= 0.456
            and all(right <= a - 0.4 or left >= b + 0.4 for a, b in flights)
            and all(abs(t - a) >= 1 for t in trees for a in (left, right)),
            msg,
        )
        previous = right
    rings = quay.get("rings_deg", [])
    require(isinstance(rings, list) and all(map(finite, rings)), msg)
    previous = first - 1
    for angle in rings:
        require(first + 1 <= angle <= last - 1 and angle - previous >= 2, msg)
        previous = angle
    inner = ellipse(x, y, w * 0.412, d * 0.412, last - first, last, first - last)
    return ring[: start + 1] + inner + ring[end:], (first, last)


def basins(lakes):
    """Walk the unshared edges of each connected, recessed body of water.

    Avoid coplanar cutter walls at shared edges. Winding can differ between
    survey polygons. Open edges must occur twice and meet at the same datum.
    """
    edges = {}
    joins = {}
    for lake in lakes:
        if "surface_z" not in lake:
            continue
        z = lake["surface_z"]
        require(finite(z) and -2 < z < 0, f"Invalid lake level: {lake['name']}")
        neighbors = edges.setdefault(z, {})
        ring = list(map(tuple, lake["points_xy"]))
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            if i in lake.get("open_edges", []):
                key = (z, min(a, b), max(a, b))
                joins[key] = joins.get(key, 0) + 1
            else:
                neighbors.setdefault(a, []).append(b)
                neighbors.setdefault(b, []).append(a)
    require(
        all(n == 2 for n in joins.values()),
        "Unpaired shore or unequal joined water levels",
    )
    rings = []
    for z, neighbors in edges.items():
        require(
            all(len(next_pts) == 2 for next_pts in neighbors.values()),
            "Invalid basin boundary",
        )
        while neighbors:
            start = next(iter(neighbors))
            ring = [start]
            prev = None
            while True:
                a, b = neighbors.pop(ring[-1])
                current = b if prev == a else a
                if current == start:
                    break
                prev = ring[-1]
                ring.append(current)
            require(len(ring) >= 3, "Degenerate basin")
            rings.append((z, ring))
    return rings


def validate_levels(data):
    lakes = data.get("waters", [])
    basins(lakes)
    levels = {lake["name"]: lake["surface_z"] for lake in lakes if "surface_z" in lake}
    for plaza in data.get("plazas", []):
        if "quay" not in plaza:
            continue
        quay_profile(plaza)
        quay = plaza["quay"]
        lake = quay.get("lake")
        drop = quay.get("drop")
        require(
            isinstance(lake, str)
            and lake in levels
            and positive(drop)
            and drop < -levels[lake]
            and not plaza.get("ground_z"),
            f"Invalid quay levels: {plaza['name']}",
        )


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
    if "pickets" in feature:
        require(
            group == "roads"
            and feature.get("bridges")
            and type(feature["pickets"]) is bool,
            f"Invalid bridge rail: {label}",
        )
    if "open_edges" in feature:
        edges = feature["open_edges"]
        require(
            group == "waters"
            and isinstance(edges, list)
            and all(type(i) is int and 0 <= i < len(pts) for i in edges)
            and len(set(edges)) == len(edges),
            f"Invalid joined shore: {label}",
        )
    if "terraced_edge" in feature:
        span = feature["terraced_edge"]
        require(
            group == "roads"
            and feature.get("kind") == "walk"
            and point(span)
            and all(type(i) is int for i in span)
            and 0 <= span[0] < span[1] < len(pts),
            f"Invalid terraced bank: {label}",
        )
    if "approach" in feature:
        require(
            group == "roads" and positive(feature["approach"]),
            f"Invalid gate apron: {label}",
        )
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
        rx, ry = (v / 2 for v in item["size_wh"])
        yield stadium(rx, ry)
        if item.get("straight") == "west":
            yield [
                (x * rx, y * ry)
                for x, y in ((-1, -0.98), (-0.76, -0.98), (-0.76, 0.98), (-1, 0.98))
            ]
    elif kind == "arc":
        r = item["size_wh"][0] / 2
        yield ellipse(0, 0, r, r, 32, 0, 85) + ellipse(
            0, 0, r * 0.72, r * 0.72, 32, 85, -85
        )
        if "stair_drum" in item:
            x, y, radius = item["stair_drum"]
            yield ellipse(x, y, radius, radius)
    else:
        for i, (x, y, w, d, _, _) in enumerate(blocks(item)):
            west, south = x - w / 2, y - d / 2
            corner = [(west, south)]
            if i == 0 and "southwest_cut" in item:
                dx, dy = item["southwest_cut"]
                corner = [(west, south + dy), (west + dx, south)]
            yield [
                *corner,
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
