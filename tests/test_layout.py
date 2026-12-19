"""Offline geometry checks. No Blender, network or reference images required."""

import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import ImageFont
from shapely import LineString, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/blender-campus-3d/scripts"))
from layout import (
    blocks,
    boundary,
    footprint,
    load_layout,
    map_frame,
    outlines,
    world_to_px,
)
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

    def test_connected_lake_is_excavated_as_one_piece(self):
        from layout import basins

        levels = basins(self.data["waters"])
        self.assertEqual(len(levels), 1)
        waterline, outline = levels[0]
        self.assertEqual(waterline, -1.36)
        plan = unary_union(
            [
                Polygon(lake["points_xy"])
                for lake in self.data["waters"]
                if "surface_z" in lake
            ]
        )
        self.assertTrue(Polygon(outline).equals(plan))
        self.data["waters"][1]["open_edges"] = [9]
        with self.assertRaises(ValueError):
            basins(self.data["waters"])

    def test_quay_levels_and_connected_water(self):
        from layout import quay_profile

        # The lower walk and stairs are visible below the large lake arch.
        terrace = next(p for p in self.data["plazas"] if p.get("style") == "terrace")
        upper, angles = quay_profile(terrace)
        apron = Polygon(terrace["outline_xy"])
        self.assertTrue(Polygon(upper).is_valid)
        self.assertTrue(apron.covers(Polygon(upper)))
        lake = self.data["waters"][0]
        depth = terrace["quay"]["drop"]
        self.assertLess(lake["surface_z"], -depth)
        self.assertTrue(1.0 <= depth <= 1.5)
        self.assertEqual(angles, (-118, 36))
        rim = apron.difference(Polygon(upper))
        self.assertTrue(Polygon(lake["points_xy"]).covers(rim))
        self.assertGreater(rim.area, 1300)
        planting = terrace["quay"]["planted_edge"]
        k, bank = planting["start"], planting["bank_xy"]
        garden = Polygon(terrace["outline_xy"][k : k + len(bank)] + bank[::-1])
        self.assertTrue(garden.is_valid and Polygon(lake["points_xy"]).contains(garden))
        self.assertAlmostEqual(apron.intersection(garden).area, 0)
        self.assertGreater(garden.distance(Polygon(lake["points_xy"]).boundary), 3)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "levels.json"
            for obj, key, value in (
                (lake, "surface_z", -0.75),
                (lake, "surface_z", float("-inf")),
                (self.data["waters"][1], "surface_z", -1.84),
                (planting, "start", 20),
                (planting, "bank_xy", bank[::-1]),
                (terrace["quay"], "trees_deg", [-40]),
                (terrace["quay"], "trees_deg", [-72, -71]),
                (terrace["quay"], "pole_pairs", [[-66, -60, 0.42]]),
                (terrace["quay"], "pole_pairs", [[-66, -65, 0.48]]),
                (terrace["quay"], "pole_pairs", [[-68, -66, 0.42]]),
                (terrace["quay"], "rings_deg", [-56, -55.8]),
                (terrace["quay"], "rings_deg", [44]),
                (terrace["quay"], "drop", 1.86),
                (terrace["quay"], "edge", [23, 58]),
                (terrace["quay"], "flights", [[-60, -29], [-39, 3]]),
            ):
                with self.subTest(key=key, value=value):
                    old = obj[key]
                    obj[key] = value
                    path.write_text(json.dumps(self.data), encoding="utf8")
                    with self.assertRaises(ValueError):
                        load_layout(path)
                    obj[key] = old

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
                crossing = deck.intersection(waters).length
                self.assertGreater(crossing, road["width"])
                if road["name"] == "知行步道":
                    # On the east shore, the path on land must not turn
                    # into another twenty metres of elevated deck.
                    self.assertLess(deck.length - crossing, 5.0)
                    self.assertGreater(deck.length - crossing, 1.5)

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
        self.assertEqual(len(solids), len(self.data["buildings"]))
        self.assertFalse(
            {
                "MEI_FOOD",
                "INNOVATION",
                "TRAINING",
                "GYM",
                "STAND",
                "NORTH_FIELD",
                "TAO_GYM",
                "CONN_GYM",
                "CONN_MIN",
                "CONN_LIB",
                "CONN_XUE",
            }
            - solids.keys()
        )
        for key, geom in solids.items():
            self.assertTrue(geom.is_valid and site.contains(geom), key)
        for a, b in itertools.combinations(solids, 2):
            if not (a.startswith("CONN_") or b.startswith("CONN_")):
                self.assertLess(solids[a].intersection(solids[b]).area, 0.001, (a, b))
        linked = {
            "CONN_LIB": {"LIB", "LIB_ANNEX"},
            "CONN_MIN": {"MINXUE"},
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

    def test_shore_joins_and_crossings(self):
        # A declared open edge has exactly one matching bank. No overlap,
        # double embankment, or uncovered path laid down the middle of a lake.
        lakes = [Polygon(w["points_xy"]) for w in self.data["waters"]]
        joins = []
        for lake in self.data["waters"]:
            pts = lake["points_xy"]
            for i in lake.get("open_edges", []):
                joins.append(frozenset((tuple(pts[i]), tuple(pts[(i + 1) % len(pts)]))))
        self.assertEqual(len(joins), 4)
        self.assertTrue(all(joins.count(j) == 2 for j in joins))
        for a, b in itertools.combinations(lakes, 2):
            self.assertLess(a.intersection(b).area, 0.01)
        water = unary_union(lakes)
        for road in self.data["roads"]:
            if road.get("kind") != "walk":
                continue
            points = road["points_xy"]
            for j, pair in enumerate(itertools.pairwise(points)):
                if [j, j + 1] not in road.get("bridges", []):
                    self.assertLess(
                        water.intersection(LineString(pair)).length, 0.01, road["name"]
                    )

    def test_roof_geometry(self):
        for feature in self.data["buildings"]:
            rings = list(footprint(feature))
            if feature["id"] == "TRAINING":
                self.assertEqual(len(rings[0]), 5)
                self.assertAlmostEqual(
                    Polygon(rings[0]).area, 37.5 * 26.5 - 5.6 * 16.3 / 2
                )
            for x, y, w, d, level in feature.get("roof_bands", []):
                roof = unary_union(
                    [
                        Polygon(r)
                        for r, s in zip(rings, blocks(feature))
                        if s[4] == level
                    ]
                )
                self.assertTrue(
                    roof.covers(box(x - w / 2, y - d / 2, x + w / 2, y + d / 2)),
                    feature["id"],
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
        # Visible stone spans ~950 by 116px; the glyphs are ~72px tall.
        self.assertAlmostEqual(
            (gate.get("stone_top", gate["height"]) - 0.66) / width,
            116 / 950,
            delta=0.006,
        )
        self.assertAlmostEqual(gate["sign_height"] / width, 72 / 950, delta=0.006)
        self.assertLess(gate["sign_mount"][-1], width * 0.81)
        self.assertLess(gate["sign_mount"][1], -gate["stone_wh"][1] / 2)
        self.assertLess(abs(axis["xy"][1] - axis["size_wh"][1] / 2 - (y + 4)), 0.6)

    def test_auditorium_from_two_elevations(self):
        hall = next(b for b in self.data["buildings"] if b["id"] == "HALL")
        w, d = hall["size_wh"]
        # Both the oblique photograph and the plan show a second gable
        # perpendicular to the street elevation. A single ridge is not enough.
        self.assertIn("cross_gable", hall)
        roof = hall["cross_gable"]
        self.assertAlmostEqual(roof["terrace_width"] / w, 64 / 94, delta=0.04)
        self.assertAlmostEqual(roof["cap_width"] / w, 31 / 94, delta=0.04)
        self.assertAlmostEqual(
            (roof["ridge_z"] - roof["eave_z"]) / w, 320 / 1890, delta=0.012
        )
        self.assertLess(roof["ridge_z"] + 3, hall["height"])
        self.assertLess(abs(hall["sign_mount"][1] + d / 2), 0.4)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for field, bad in [
                ("cap_width", w),
                ("ridge_z", hall["height"]),
                ("eave_z", 0),
            ]:
                old = roof[field]
                roof[field] = bad
                path.write_text(json.dumps(self.data), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "cross gable"):
                    load_layout(path)
                roof[field] = old

    def test_west_lintel_and_sign_limits(self):
        gate = next(b for b in self.data["buildings"] if b["id"] == "WEST_GATE")
        _, _, width, _ = gate["parts"][0]
        x, _, wing, _ = gate["parts"][2]
        # Ratio on the same horizontal line: independent of unknown focal length.
        self.assertAlmostEqual(
            width / (2 * x - wing), (810 - 397) / (1056 - 147), delta=0.012
        )
        self.assertAlmostEqual(gate["end_rise"] / 56, 22 / 1150, delta=0.005)
        south = next(b for b in self.data["buildings"] if b["id"] == "SOUTH_GATE")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for b, field, bad in [
                (gate, "end_rise", -1),
                (gate, "sign_height", 4),
                (south, "stone_top", 2.85),
                (south, "sign_height", 3),
                (south, "stone_top", True),
                (gate, "stone_top", 3),
            ]:
                old = b.get(field)
                b[field] = bad
                path.write_text(json.dumps(self.data), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_layout(path)
                if old is None:
                    del b[field]
                else:
                    b[field] = old

    def test_north_campus_walks(self):
        # Follow the paved strips around (not through) the two green islands.
        from shapely import Point

        streets = {r["name"]: LineString(r["points_xy"]) for r in self.data["roads"]}
        west = streets["笃学楼东侧步道"]
        east = streets["敏学楼南侧步道"]
        self.assertTrue(west.intersects(streets["知行步道"]))
        self.assertTrue(east.intersects(streets["知行步道"]))
        link = streets["敏学楼东侧接道"]
        self.assertTrue(east.intersects(link))
        self.assertTrue(link.intersects(streets["明湖支路"]))
        apron = Polygon(
            next(
                p["outline_xy"]
                for p in self.data["plazas"]
                if p["name"] == "笃学楼东南前坪"
            )
        )
        self.assertTrue(apron.is_valid and apron.contains(Point(116, 82.8)))
        self.assertTrue(apron.disjoint(Point(131, 81)))
        self.assertTrue(
            apron.intersects(west) and apron.intersects(streets["知行步道"])
        )
        self.assertTrue(apron.disjoint(Polygon(self.data["waters"][0]["points_xy"])))
        for path, anchors, island in (
            (west, [(118, 104), (132, 109), (144, 100)], (126, 101)),
            (east, [(175, 57), (204, 62), (207, 84)], (182, 53)),
        ):
            for xy in anchors:
                self.assertLess(path.distance(Point(xy)), 3.2)
            self.assertGreater(path.distance(Point(island)), 4.5)

    def test_walk_return_has_no_seam_or_double_surface(self):
        import runpy
        from types import SimpleNamespace
        from unittest.mock import patch

        from shapely import Point

        with patch.dict(
            sys.modules, bpy=SimpleNamespace(), mathutils=SimpleNamespace(Vector=None)
        ):
            mesh_type = runpy.run_path(
                str(ROOT / "skills/blender-campus-3d/scripts/geometry.py")
            )["Mesh"]
        path = next(r for r in self.data["roads"] if r["name"] == "笃学楼东侧步道")
        pts = path["points_xy"]
        self.assertEqual(pts[-1], pts[1])
        for sign in (-1, 1):
            mesh = mesh_type()
            mesh.returning_walk(
                [(x * sign, y) for x, y in pts], path["width"], 0.184, "stone", 0
            )
            top = [
                Polygon([mesh.verts[i][:2] for i in f])
                for f in mesh.faces
                if all(mesh.verts[i][2] > 0 for i in f)
            ]
            self.assertTrue(all(p.is_valid and p.exterior.is_ccw for p in top))
            union = unary_union(top)
            self.assertEqual(union.geom_type, "Polygon")
            self.assertEqual(len(union.interiors), 1)
            self.assertAlmostEqual(union.area, sum(p.area for p in top))
            self.assertTrue(
                union.contains(Point(sign * 116.1123, 92.6249).buffer(0.05))
            )
            self.assertFalse(union.covers(Point(sign * 126, 101)))

    def test_library_north_walk_and_teaching_access(self):
        by_id = {b["id"]: b for b in self.data["buildings"]}
        roads = {r["name"]: r for r in self.data["roads"]}
        apron = Polygon(
            next(
                p["outline_xy"]
                for p in self.data["plazas"]
                if p["name"] == "图书馆平台"
            )
        )
        lake = Polygon(self.data["waters"][0]["points_xy"]).difference(apron)
        # This is paving in the shadow behind the arch, not a large bay.
        self.assertTrue(
            apron.covers(
                LineString([(-15, 56.25), (-21.21, 60.45), (-32.5, 68.1)]).buffer(1.25)
            )
        )
        self.assertFalse(lake.intersects(LineString([(-85, 72), (-56, 81)])))
        route = roads["图书馆至勤学楼"]
        path = LineString(route["points_xy"])
        path_surface = path.buffer(route["width"] / 2, cap_style="flat")
        self.assertNotIn("bridges", route)
        self.assertGreaterEqual(route["width"], 3)
        self.assertTrue(path_surface.disjoint(lake))
        self.assertTrue(apron.contains(path.interpolate(0)))
        self.assertTrue(path.intersects(LineString(roads["知行步道"]["points_xy"])))
        wing = Polygon(list(outlines(by_id["QINXUE"]))[2])
        self.assertLess(path_surface.distance(wing), 2.5)
        self.assertLess(path.distance(LineString([(9, 118.77), (9.6, 118.77)])), 3.5)
        # Each of the two small two-storey wings joins its main block via the gallery.
        parts = [Polygon(p) for p in outlines(by_id["CONN_XUE"])]
        gallery = unary_union(parts)
        self.assertEqual(gallery.geom_type, "Polygon")
        for key in ("QINXUE", "DUXUE"):
            wings = [Polygon(p) for p in outlines(by_id[key])]
            self.assertTrue(wings[-1].intersects(gallery), key)
            self.assertTrue(any(w.intersects(gallery) for w in wings[:-1]), key)

    def test_southeast_roofs_courts_and_unbroken_wings(self):
        # Original pixel landmarks in refs/sat.png; the reference image itself
        # isn't needed to catch a future swap of the dining hall and new towers.
        features = {v["id"]: v for v in self.data["buildings"]}
        scale = self.data["scale_anchor"]
        ref = {
            "MEI_1": (1467, 1732),
            "MEI_2": (1633, 1736),
            "MEI_3": (1706, 1612),
            "MEI_FOOD": (1734, 1520),
            "TRAINING": (1798, 1339),
            "INNOVATION": (1775, 1417),
            "EAST_GATE": (1914, 1286),
        }
        for key, (x, y) in ref.items():
            u, v = world_to_px(
                *features[key]["xy"], scale["origin_px"], scale["meters_per_px"]
            )
            self.assertAlmostEqual(x, u, delta=5, msg=key)
            self.assertAlmostEqual(y, v, delta=5, msg=key)
        self.assertEqual(features["MEI_FOOD"]["floors"], 3)
        self.assertNotIn("科技中心", {b["name"] for b in features.values()})
        geometry = {
            key: unary_union([Polygon(p) for p in outlines(features[key])])
            for key in [*ref, "SCI", "SCI_EDU"]
        }
        for key, body in geometry.items():
            self.assertEqual(body.geom_type, "Polygon", key)
        for key in ("SCI", "MEI_3"):
            self.assertEqual(len(geometry[key].interiors), 1, key)
            self.assertGreater(Polygon(geometry[key].interiors[0]).area, 400)
        self.assertLess(geometry["SCI"].distance(geometry["SCI_EDU"]), 0.001)
        self.assertGreater(geometry["MEI_FOOD"].distance(geometry["MEI_3"]), 5)
        self.assertEqual(features["TRACK_E"]["lanes"], 8)
        self.assertNotIn("lanes", features["TRACK_W"])
        self.assertEqual(len(outlines(features["TRACK_W"])), 2)
        self.assertEqual(features["BADMINTON"]["grid"], [4, 3])
        self.assertEqual(features["GYM"]["template"], "arena")
        self.assertEqual(len(outlines(features["GYM"])), 2)

    def test_school_map_entrances(self):
        by_id = {b["id"]: b for b in self.data["buildings"]}
        views = {v["name"]: v.get("feature") for v in self.data["views"]}
        for key, cameras in {
            "SOUTH_GATE": ["South", "SouthGuard", "SouthGuardEast"],
            "WEST_GATE": ["WestGate"],
            "EAST_GATE": ["EastGate"],
            "LIB": ["LibraryNorth"],
            "QINXUE": ["Qinxue"],
        }.items():
            self.assertIn(key, by_id)
            for camera in cameras:
                self.assertEqual(views.get(camera), key, camera)
        roads = {r["name"]: r for r in self.data["roads"]}
        parts = [Polygon(p) for p in outlines(by_id["WEST_GATE"])]
        self.assertEqual(len(parts), 3)
        for part, name in zip(parts[1:], ("西门北路", "西门南路"), strict=True):
            axis = LineString([parts[0].centroid, part.centroid])
            lane = LineString(roads[name]["points_xy"])
            self.assertTrue(axis.crosses(lane), name)
            self.assertTrue(
                lane.intersects(LineString(roads["新韵北路接驳段"]["points_xy"]))
            )
        east = Polygon(next(iter(outlines(by_id["EAST_GATE"]))))
        self.assertLess(east.distance(LineString(roads["东门大道"]["points_xy"])), 9)
        landing = Polygon(
            outlines(
                next(p for p in self.data["plazas"] if p["name"] == "东门入口铺装")
            )[0]
        )
        river = Polygon(
            next(w for w in self.data["waters"] if w["name"] == "东侧河道")["points_xy"]
        )
        outside = LineString(roads["锡东大道西侧接驳段"]["points_xy"])
        for key in ("东门大道", "东入口南侧路"):
            road = roads[key]
            line = LineString(road["points_xy"])
            self.assertLess(line.distance(outside), 0.01)
            paved = line.buffer(road["width"] / 2 + 1.5, cap_style="flat")
            self.assertTrue(paved.disjoint(east), key)
            self.assertGreater(paved.intersection(river).area, 75)
            self.assertTrue(landing.covers(paved.intersection(river)), key)

    def test_library_access_from_land(self):
        # The west approach and the two library volumes share the same paved forecourt.
        # Nothing goes from the library to the opposite bank across the open water.
        lake = Polygon(self.data["waters"][0]["points_xy"])
        terrace = next(pl for pl in self.data["plazas"] if pl.get("style") == "terrace")
        apron = Polygon(outlines(terrace)[0])
        self.assertTrue(apron.is_valid)
        # The old test confused the large shadow behind the arch with open water.
        # Check the narrow crescent by the annex and the NE lake separately.
        water = lake.difference(apron)
        for segment in ([(-28, 78), (-26, 86)], [(24, 82), (14, 64)]):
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

    def test_wuxi_evidence_notes_cover_searchable_places(self):
        for b in self.data["buildings"]:
            with self.subTest(place=b["id"]):
                self.assertTrue(b.get("basis", "").strip())
        lib = next(b for b in self.data["buildings"] if b["id"] == "LIB")
        self.assertIn("室内连通待核", lib["basis"])

    def test_scale_anchor(self):
        items = {b["id"]: b for b in self.data["buildings"]}
        ref = self.data["scale_anchor"]
        x, y = world_to_px(*items["LIB"]["xy"], ref["origin_px"], ref["meters_per_px"])
        self.assertAlmostEqual(x, 978, delta=1)
        self.assertAlmostEqual(y, 912, delta=1)
        self.assertTrue(175 < items["TRACK_E"]["size_wh"][1] < 181)


if __name__ == "__main__":
    unittest.main()
