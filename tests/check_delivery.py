"""Check the self-contained pages against their source files after a --web build."""

import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[1]


def feature_materials(path, feature):
    # GLB starts with a 12-byte header, then the length and type of the JSON chunk.
    with path.open("rb") as source:
        header = source.read(20)
        assert header[:4] == b"glTF" and header[16:] == b"JSON"
        doc = json.loads(source.read(int.from_bytes(header[12:16], "little")))
    node = next(
        n for n in doc["nodes"] if n.get("extras", {}).get("campus_id") == feature
    )
    return {
        doc["materials"][p["material"]]["name"]
        for p in doc["meshes"][node["mesh"]]["primitives"]
    }


def check_frame(source, digests):
    with Image.open(source) as image:
        pixels = image.convert("RGB")
        stats = ImageStat.Stat(pixels.convert("L"))
        assert stats.stddev[0] > 3 and stats.extrema[0][1] > 40, (
            f"Flat render: {source}"
        )
        key = hashlib.sha256(pixels.tobytes()).digest()
        assert key not in digests, f"Duplicate render: {source}"
        digests.add(key)
        return pixels.size


def check_links(out, page):
    """Check offline files and anchors, including links to another local page."""
    root = out.resolve()
    for target in re.findall(r'\s(?:href|src)="([^"]+)"', page):
        url = urlsplit(target)
        assert not url.scheme and not url.netloc, target
        relative = unquote(url.path)
        if relative:
            path = (root / relative).resolve()
            assert path.is_relative_to(root) and path.is_file(), target
        if url.fragment:
            html = path.read_text(encoding="utf8") if relative else page
            assert unquote(url.fragment) in re.findall(r'\sid="([^"]+)"', html), target


def lesson(out, size, digests):
    sys.path.insert(0, str(ROOT / "examples/wuxi"))
    from classroom import CAMERAS, WEATHER, parse_plan

    items = parse_plan((out / "proofs/lesson.json").read_text(encoding="utf8"))
    page = (out / "00_课堂演示.html").read_text(encoding="utf8")
    sources = re.findall(r'<img src="([^"]+)"', page)
    assert len(items) == len(sources)
    for i, (item, source) in enumerate(zip(items, sources, strict=True), 1):
        view = CAMERAS[item["地点"]]
        preset = WEATHER[item["光照"]]
        expected = (
            f"renders/detail_{view}.png"
            if preset == "day"
            else f"renders/lesson/{i:02}/campus_{preset}.png"
        )
        assert source == expected, (i, source)
        # Day shots intentionally reuse a verified detail. Extra weather shots must
        # differ from all base images as well as from each other.
        if preset != "day":
            assert check_frame(out / source, digests) == size, source
    check_links(out, page)
    print("LESSON_OK:", len(items), "shots")


def check(out, plan):
    renders = out / "renders"
    previews = renders / "previews"
    filenames = ["campus_" + k for k in ("morning", "sunset", "snow", "rain_night")]
    views = plan.get("views", [])
    filenames.extend("detail_" + view["name"] for view in views)
    sizes, digests = set(), set()
    for stem in filenames:
        sizes.add(check_frame(renders / f"{stem}.png", digests))
    assert len(sizes) == 1 and len(digests) == len(filenames), (
        "Duplicate views or different dimensions"
    )
    gallery = {v["name"] for v in views if v.get("feature")}
    for page in ("index.html", "lite.html"):
        html = (out / page).read_text(encoding="utf8")

        def embedded(key, html=html):
            marker = f'id="{key}">'
            start = html.index(marker) + len(marker)
            return html[start : html.index("</script>", start)]

        assets = json.loads(embedded("data"))
        assert assets["layout"] == plan and set(assets["gallery"]) == gallery, page
        for name, encoded in assets["gallery"].items():
            assert (
                base64.b64decode(encoded) == (previews / f"{name}.jpg").read_bytes()
            ), name
        for name in ("cover.jpg", "map.jpg"):
            assert (
                base64.b64encode((previews / name).read_bytes()).decode("ascii") in html
            ), name
        assert (
            base64.b64decode(embedded("lite-model"))
            == (out / "models/massing.glb").read_bytes()
        ), page
        if page == "index.html":
            assert (
                gzip.decompress(base64.b64decode(embedded("model")))
                == (out / "models/campus.glb").read_bytes()
            )
        else:
            assert not embedded("model") and "maps" not in assets
        assert not re.search(r'<(?:script|img) [^>]*src="https?:', html), (
            "Network asset"
        )
    if plan.get("portfolio") == "wuxi":
        for name in ("campus.glb", "campus_draco.glb", "massing.glb"):
            materials = feature_materials(out / "models" / name, "LIB")
            assert "Gate_Monument" in feature_materials(
                out / "models" / name, "SOUTH_GATE"
            ), name
            assert "Library_Doors" in materials, name
            if name != "massing.glb":
                assert "Library_Lake_Doors" in materials, name
                for key, part in {
                    "GYM": "Arena_Louver",
                    "CONN_GYM": "Gallery_Fascia",
                    "WEST_GATE": "West_Lintel",
                    "MEI_FOOD": "Mei_Entry",
                    "MEI_3": "Mei_Glass",
                    "STAND": "Stand_Blue",
                    "TRACK_E": "Main_White",
                    "TRACK_W": "Taoyuan_Mown",
                    "INNOVATION": "Survey_Stone",
                    "TRAINING": "Survey_Stone",
                }.items():
                    assert part in feature_materials(out / "models" / name, key), (
                        name,
                        key,
                        part,
                    )
                assert "West_Plaque" in feature_materials(
                    out / "models" / name, "WEST_GATE"
                ), name
                assert {
                    "Mei_Vestibule",
                    "Mei_Portal_Glass",
                    "Mei_Door_Band",
                } <= feature_materials(out / "models" / name, "MEI_FOOD"), name
            assert "Gate_Officer" in feature_materials(
                out / "models" / name, "SOUTH_GATE"
            ), name
        page = (out / "00_作品导览.html").read_text(encoding="utf8")
        assert set(re.findall(r'href="renders/detail_(\w+)\.png"', page)) == {
            v["name"] for v in views
        }, "Portfolio view mismatch"
        check_links(out, page)
    if (out / "proofs/lesson.json").exists() or (out / "00_课堂演示.html").exists():
        lesson(out, next(iter(sizes)), digests.copy())
    print(
        f"DELIVERY_OK: {len(digests)} renders {sizes.pop()}, 2 viewers, {len(gallery)} closeups each"
    )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Do not run delivery checks under -O/PYTHONOPTIMIZE")
    source = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else ROOT / "examples/wuxi/campus_layout.json"
    )
    check(Path(sys.argv[1]), json.loads(source.read_text(encoding="utf-8-sig")))
