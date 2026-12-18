"""Offline geometry checks. No Blender, network or reference images required."""

import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import ImageFont
from shapely import LineString, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/blender-campus-3d/scripts"))
from layout import boundary, load_layout, map_frame, outlines, world_to_px
from map_labels import label_positions, overlaps


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.data = load_layout(ROOT / "examples/wuxi/campus_layout.json")

    def test_rotation_and_axis_direction(self):
        (poly,) = outlines({"xy": [7, 3], "size_wh": [8, 2], "rotation_deg": 90})
        self.assertAlmostEqual(poly[0][0], 8)
        self.assertAlmostEqual(poly[0][1], -1)
        self.assertEqual(world_to_px(12, 9, [100, 80], 0.5), (124, 62))
        self.assertEqual(world_to_px(-12, -9, [100, 80], 0.5), (76, 98))

    def test_non_square_map_frame(self):
        for w, h in [(2000, 500), (400, 1200)]:
            f = map_frame((-10, 30, -120, 60), w, h, 1.03)
            for x, y in [(-10, -120), (30, 60), (10, -30)]:
                a, b = world_to_px(x, y, f["origin_px"], f["meters_per_px"])
                self.assertTrue(0 < a < w and 0 < b < h)
            self.assertAlmostEqual(a, w / 2)
            self.assertAlmostEqual(b, h / 2)

    def test_rejects_invalid_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for key, value in (
                ("id", "HALL"),
                ("size_wh", [0, 12]),
                ("height", -3),
                ("floors", 2.4),
                ("xy", [float("nan"), 0]),
                ("template", "fake"),
                ("entrance_angle_deg", None),
                ("entry_inscription", ["missing second label"]),
            ):
                with self.subTest(key=key):
                    obj = self.data["buildings"][0]
                    old = obj[key]
                    obj[key] = value
                    path.write_text(json.dumps(self.data), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_layout(path)
                    obj[key] = old

    def test_detail_camera_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "camera.json"
            view = self.data["views"][0]
            orthographic = {
                "name": "Overview",
                "azimuth": 30,
                "elevation": 40,
                "span": 142,
                "target": [0, 0, 0],
            }
            for patch in (
                {"lens_mm": 0},
                {"eye": view["target"]},
                {"eye": [2, 0]},
                {"target": None},
                {"feature": "unknown"},
                {"name": "Campus"},
                {"name": "Map"},
                {"name": "cover"},
                {"name": "HALL"},
                {"level": 0},
                {"lighting": "bad"},
                {"focus_material": ""},
            ):
                with self.subTest(patch=patch):
                    self.data["views"] = [dict(view, **patch)]
                    path.write_text(json.dumps(self.data), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_layout(path)
            self.data["views"] = [orthographic, view]
            path.write_text(json.dumps(self.data), encoding="utf-8")
            self.assertEqual(load_layout(path)["views"], [orthographic, view])

    def test_waterfront_and_road_indices(self):
        lake = self.data["waters"][0]
        roads = self.data["roads"]
        walk = next(r for r in roads if "bridges" in r)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for obj, key, value in (
                (lake, "shoreline", [[1, len(lake["points_xy"])]]),
                (lake, "pergola", {"xy": [0, 0], "radius": 4, "angles": [50, 40]}),
                (lake, "islands", [{"xy": [0], "size_wh": [1, 4], "style": "shelter"}]),
                (walk, "bridges", [[4, 6]]),
                (roads[0], "crossings", [[0, 100000]]),
                (roads[0], "crossings", [[-1, 5]]),
            ):
                with self.subTest(key=key):
                    old = obj[key]
                    obj[key] = value
                    path.write_text(json.dumps(self.data), encoding="utf8")
                    with self.assertRaises(ValueError):
                        load_layout(path)
                    obj[key] = old

    def test_island_and_bridge_locations(self):
        waters = unary_union([Polygon(w["points_xy"]) for w in self.data["waters"]])
        for water in self.data["waters"]:
            for island in water.get("islands", []):
                self.assertTrue(
                    Polygon(water["points_xy"]).contains(Polygon(outlines(island)[0]))
                )
        for road in self.data["roads"]:
            for a, b in road.get("bridges", []):
                deck = LineString(road["points_xy"][a : b + 1])
                self.assertGreater(deck.intersection(waters).length, road["width"])

    def test_zero_scale_and_empty_road(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for obj, key, value in [
                (self.data["scale_anchor"], "meters_per_px", 0),
                (self.data["roads"][0], "points_xy", [[1, 2], [1, 2]]),
            ]:
                old = obj[key]
                obj[key] = value
                path.write_text(json.dumps(self.data), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_layout(path)
                obj[key] = old

    def test_wuxi_setbacks_and_crossings(self):
        site = Polygon(boundary(self.data))
        self.assertTrue(site.is_valid)
        buildings = {b["id"]: b for b in self.data["buildings"]}
        solids = {
            k: unary_union([Polygon(ring) for ring in outlines(b)])
            for k, b in buildings.items()
        }
        self.assertEqual(len(solids), 60)
        for key, geom in solids.items():
            self.assertTrue(geom.is_valid and site.contains(geom), key)
        for a, b in itertools.combinations(solids, 2):
            if not (a.startswith("CONN_") or b.startswith("CONN_")):
                self.assertLess(solids[a].intersection(solids[b]).area, 0.001, (a, b))
        linked = {
            "CONN_LIB": {"LIB", "LIB_ANNEX"},
            "CONN_XUE": {"DUXUE", "QINXUE"},
            "CONN_GYM": {"GYM", "STAND"},
        }
        for conn, ends in linked.items():
            self.assertEqual(
                {
                    k
                    for k, g in solids.items()
                    if k != conn and solids[conn].intersects(g)
                },
                ends,
            )
        # The tapered library is narrower at the base than its roof outline.
        lib = buildings["LIB"]
        from shapely import Point

        plinth = Point(lib["xy"]).buffer(lib["size_wh"][0] * 0.4)
        self.assertTrue(plinth.intersects(solids["CONN_LIB"]))
        crossings = set()
        for road in self.data["roads"]:
            path = LineString(road["points_xy"]).buffer(road["width"] / 2)
            self.assertTrue(site.contains(path), road["name"])
            for key, geom in solids.items():
                if path.intersects(geom):
                    crossings.add(key)
                    self.assertGreaterEqual(
                        buildings[key].get("ground_z", 0) - 0.25, 3, (road["name"], key)
                    )
        self.assertEqual(crossings, {"CONN_XUE", "CONN_GYM"})
        for water in self.data["waters"]:
            poly = Polygon(water["points_xy"])
            self.assertTrue(poly.is_valid and site.contains(poly))
            self.assertLessEqual(
                {k for k, g in solids.items() if poly.intersects(g)},
                {"LIB", "LIB_ANNEX", "CONN_LIB"},
            )

    def test_south_entry_has_two_lanes_and_a_clear_axis(self):
        # The white boxes on the school map sit OUTSIDE the inbound/outbound lanes.
        gate = next(b for b in self.data["buildings"] if b["id"] == "SOUTH_GATE")
        axis = next(p for p in self.data["plazas"] if p.get("style") == "lawn")
        approach = next(p for p in self.data["plazas"] if p["name"] == "南门广场")
        x, y = gate["xy"]
        self.assertAlmostEqual(x, axis["xy"][0], delta=1)
        parts = sorted(
            (Polygon(poly) for poly in outlines(gate)), key=lambda p: p.centroid.x
        )
        self.assertEqual(
            len(parts), 3, "Missing the structures flanking the vehicle lanes"
        )
        apron = Polygon(outlines(approach)[0])
        self.assertTrue(apron.is_valid and Polygon(boundary(self.data)).covers(apron))
        for part in parts:
            self.assertTrue(apron.covers(part), part)
        for i, name in enumerate(["中轴西路", "中轴东路"]):
            road = next(r for r in self.data["roads"] if r["name"] == name)
            lane = LineString(road["points_xy"]).buffer(
                road["width"] / 2, cap_style="flat"
            )
            street = next(
                (r for r in self.data["roads"] if r["name"] == "锡山大道北侧接驳段"),
                None,
            )
            self.assertIsNotNone(street, "Both approach roads end at bare terrain")
            mesh = LineString(street["points_xy"]).buffer(
                street["width"] / 2, cap_style="flat"
            )
            self.assertGreater(lane.intersection(mesh).area, 8)
            self.assertEqual(len(street["crossings"]), 2)
            self.assertTrue(
                Polygon(boundary(self.data)).covers(
                    LineString(road["points_xy"]).buffer(
                        road["width"] / 2 + 1.5, cap_style="flat"
                    )
                )
            )
            self.assertGreater(lane.distance(unary_union(parts)), 1)
            self.assertTrue(
                lane.intersects(
                    LineString([(p.centroid.x, y) for p in parts[i : i + 2]])
                )
            )
        self.assertTrue(
            apron.covers(
                LineString([(x, -443), (x, -411)]).buffer(18, cap_style="flat")
            )
        )
        # Approx. 42 image pixels on the calibrated ortho, NOT the width of the railings.
        width = gate["stone_wh"][0]
        self.assertAlmostEqual(
            width, 42 * self.data["scale_anchor"]["meters_per_px"], delta=1.2
        )
        self.assertLess(gate["sign_mount"][-1], width * 0.81)
        self.assertLess(gate["sign_mount"][1], -gate["stone_wh"][1] / 2)
        self.assertLess(abs(axis["xy"][1] - axis["size_wh"][1] / 2 - (y + 4)), 0.6)

    def test_library_access_from_land(self):
        # The west approach and the two library volumes share the same paved forecourt.
        # Nothing goes from the library to the opposite bank across the open water.
        lake = Polygon(self.data["waters"][0]["points_xy"])
        terrace = next(pl for pl in self.data["plazas"] if pl.get("style") == "terrace")
        apron = Polygon(outlines(terrace)[0])
        self.assertTrue(apron.is_valid)
        # The inlet to the north-west and the former crossing north-east of the
        # library are open water; a widened plaza must not quietly bridge either.
        water = lake.difference(apron)
        for segment in ([(-85, 72), (-56, 81)], [(24, 82), (14, 64)]):
            self.assertTrue(water.covers(LineString(segment).buffer(1.5)))
        for road in self.data["roads"]:
            line = LineString(road["points_xy"])
            self.assertLess(line.intersection(water).length, 0.01, road["name"])
            for a, b in road.get("bridges", []):
                self.assertFalse(
                    LineString(road["points_xy"][a : b + 1]).intersects(apron),
                    road["name"],
                )
        by_id = {b["id"]: b for b in self.data["buildings"]}
        for key in ("LIB", "LIB_ANNEX", "CONN_LIB"):
            self.assertTrue(apron.covers(Polygon(outlines(by_id[key])[0])), key)
        self.assertTrue(
            apron.covers(LineString([(-112, 49), (-80, 38), (-66, 33)]).buffer(4))
        )
        self.assertTrue(
            any(
                v.get("feature") == "LIB" and v["eye"][0] < -80
                for v in self.data["views"]
            )
        )

    def test_label_layout(self):
        frame = map_frame((-516, 492, -472, 482), 2400, 1900, 1.12)
        labels = list(
            label_positions(self.data, frame, ImageFont.load_default(size=20))
        )
        self.assertIn("图书馆", [row[0] for row in labels])
        for left, right in itertools.combinations(labels, 2):
            self.assertFalse(overlaps(left[1], right[1]), (left[0], right[0]))

    def test_scale_anchor(self):
        items = {b["id"]: b for b in self.data["buildings"]}
        ref = self.data["scale_anchor"]
        x, y = world_to_px(*items["LIB"]["xy"], ref["origin_px"], ref["meters_per_px"])
        self.assertAlmostEqual(x, 978, delta=1)
        self.assertAlmostEqual(y, 912, delta=1)
        self.assertTrue(175 < items["TRACK_E"]["size_wh"][1] < 181)


if __name__ == "__main__":
    unittest.main()
