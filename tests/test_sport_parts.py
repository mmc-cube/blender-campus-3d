"""Exercise sports geometry without loading Blender or leaving import stubs behind."""

import json
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/blender-campus-3d/scripts"


class Mesh:
    def __init__(self):
        self.boxes = []
        self.lines = []
        self.beams = []
        self.tops = []

    def box(self, x, y, z, w, d, h, mat):
        self.prism(
            [
                (x + i * w / 2, y + j * d / 2)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ],
            z,
            h,
            mat,
        )
        self.boxes.append((x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, mat))

    def line(self, points, width, z, mat, closed=False):
        self.lines.append((points, width, z, mat, closed))

    def beam(self, *args):
        self.beams.append(args)

    def prism(self, points, z, h, mat):
        self.tops.append((points, z + h, mat))

    def loft(self, bottom, top, mat):
        self.tops.append(([(x, y) for x, y, _ in top], top[0][2], mat))


class SportParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stub = SimpleNamespace(material=lambda name, *args: name, offset_path=None)
        with (
            patch.dict(sys.modules, geometry=stub),
            patch.object(sys, "path", [str(SCRIPTS), *sys.path]),
        ):
            for name in ("layout", "facades"):
                sys.modules.pop(name, None)
            cls.site = runpy.run_path(str(SCRIPTS / "site_details.py"))
            cls.parts = runpy.run_path(str(SCRIPTS / "sports.py"))
        plan = json.loads(
            (ROOT / "examples/wuxi/campus_layout.json").read_text(encoding="utf8")
        )
        cls.blocks = {b["id"]: b for b in plan["buildings"]}
        cls.stand = cls.blocks["STAND"]
        cls.mesh = Mesh()
        cls.parts["stand"](cls.mesh, cls.stand)

    def test_bridge_clearance(self):
        x, y = self.stand["xy"]
        west = -self.stand["size_wh"][0] / 2
        mid = -26.4 - y
        for a, b, c, d, z, t, _ in self.mesh.boxes:
            if (
                b > west
                and a < west + 3
                and d > mid - 2.5 + 1e-8
                and c < mid + 2.5 - 1e-8
            ):
                self.assertTrue(t <= 5.12 or z >= 7.87)
        self.assertTrue(
            any(
                a <= 328.45 - x + 1e-8 and b >= west + 3 and c <= mid <= d and t == 5.12
                for a, b, c, d, z, t, _ in self.mesh.boxes
            )
        )

    def test_gallery_seats_only_its_centre_in_the_stand(self):
        bridge = self.blocks["CONN_GYM"]
        deck = Mesh()
        self.site["gallery"](deck, bridge, stand=self.stand)
        sx, sy = self.stand["xy"]
        bx, by = bridge["xy"]
        wall = sx - self.stand["size_wh"][0] / 2
        seat = bridge["ground_z"]
        intrusions = [
            (a + bx, b + bx, c + by, d + by, lo + seat, hi + seat)
            for a, b, c, d, lo, hi, _ in deck.boxes
            if b + bx > wall + 1e-6
        ]
        self.assertEqual(len(intrusions), 1)
        for actual, expected in zip(
            intrusions[0], (wall, 328.45, -28.90, -23.90, 4.69, 5.12)
        ):
            self.assertAlmostEqual(actual, expected)
        bearings = [
            hi
            for a, b, c, d, _, hi, _ in self.mesh.boxes
            if sx + a <= wall + 0.01
            and sx + b >= 328.45 - 1e-6
            and c + sy < by < d + sy
            and hi < 6
        ]
        self.assertEqual(len(bearings), 1)
        self.assertAlmostEqual(bearings[0], seat)
        with self.assertRaisesRegex(ValueError, "stand recess"):
            self.site["gallery"](
                Mesh(), dict(bridge, xy=[bx, by + 0.5]), stand=self.stand
            )

    def test_aisles(self):
        w, depth = self.stand["size_wh"]
        for j in range(-4, 5):
            for sign in (-1, 1):
                y = j * depth / 9 + sign * (depth / 18 - 0.36)
                stairs = sorted(
                    (
                        (b, a, t)
                        for a, b, c, d, z, t, m in self.mesh.boxes
                        if c < y < d and m == "Stand_Precast" and a >= -0.09 * w - 1e-8
                    ),
                    reverse=True,
                )
                edge, level = w / 2, 0
                for front, back, top in stairs:
                    self.assertAlmostEqual(front, edge)
                    self.assertTrue(0 < top - level <= 0.22, top - level)
                    edge, level = back, top
                self.assertAlmostEqual(edge, -0.09 * w)

    def test_front_plinth_and_upper_fascia(self):
        top = []
        for a, b, c, d, z, t, mat in self.mesh.boxes:
            if mat == "Stand_Blue" and t - z < 0.11:
                top.append(t)
        # Low side view: the exposed plinth is about half a seating band.
        # Compare vertical components only, not the absolute size in two photos.
        self.assertAlmostEqual(
            min(top) / (max(top) + 0.34 - min(top)), 0.55, delta=0.065
        )
        rows = [
            (z, t)
            for a, b, c, d, z, t, mat in self.mesh.boxes
            if mat == "Stand_Recess" and c < 0 < d
        ]
        self.assertEqual(len(rows), 1)
        lo, hi = rows[0]
        self.assertGreater((self.stand["height"] * 0.62 - hi) / (hi - lo), 0.30)

    def test_seat_support(self):
        supports = {}
        count = 0
        for a, b, c, d, z, t, mat in self.mesh.boxes:
            if mat in ("Stand_Blue", "Stand_Centre") or (
                mat == "Stand_Steel" and z < 8
            ):
                self.assertTrue(
                    any(
                        left < b and right > a and low < d and high > c
                        for left, right, low, high in supports.get(round(z, 6), [])
                    )
                )
                if mat != "Stand_Steel" and b - a > 0.4:
                    count += 1
            supports.setdefault(round(t, 6), []).append((a, b, c, d))
        self.assertEqual(count, 9 * 12 * 17)

    def test_rim_mounts(self):
        rims = []
        for b in self.blocks.values():
            if b.get("sport") == "basket":
                mesh = Mesh()
                self.parts["courts"](mesh, b)
                rims.extend(
                    (mesh, p)
                    for p, _, z, _, closed in mesh.lines
                    if closed and z == 3.275
                )
        self.assertEqual(len(rims), 46)
        for mesh, rim in rims:
            x, y = rim[0][0] - 0.226, rim[0][1]
            # Find the actual board, including the interior rows of multi-court grids.
            board = min(
                (c + d) / 2
                for a, b, c, d, z, t, _ in mesh.boxes
                if z == 3.125 and a < x < b and abs((c + d) / 2 - y) < 0.4
            )
            sign = 1 if board > y else -1
            self.assertTrue(
                any(
                    a < x < b
                    and c < y + sign * 0.226 < d
                    and c < board - sign * 0.05 < d
                    and z < 3.275 < t
                    and m == "Court_Fence"
                    for a, b, c, d, z, t, m in mesh.boxes
                )
            )

    def test_lane_numbers(self):
        for key in ("TRACK_E", "TRACK_W"):
            block = self.blocks[key]
            mesh = Mesh()
            self.parts["track"](mesh, block)
            rx, ry = (v / 2 for v in block["size_wh"])
            inner = 0.765 * rx + 0.35
            pitch = (rx - 0.16 - inner) / 8
            lanes = set()
            for points, width, z, mat, _ in mesh.lines:
                if mat != "Main_White" or not all(
                    rx - ry < y < rx - ry + 3 for x, y in points
                ):
                    continue
                for x, y in points:
                    lane = (-x - inner) / pitch
                    self.assertLess(
                        abs(lane % 1 - 0.5) * pitch + width / 2, pitch / 2 - 0.043
                    )
                    lanes.add(int(lane))
            self.assertEqual(lanes, set(range(8)) if key == "TRACK_E" else set())

    def test_gym_bridge_seat(self):
        gym, bridge = self.blocks["GYM"], self.blocks["CONN_GYM"]
        deck = Mesh()
        self.site["gallery"](deck, bridge)
        left, _, low, high, _, top, _ = deck.boxes[0]
        left += bridge["xy"][0] - gym["xy"][0]
        dy = bridge["xy"][1] - gym["xy"][1]
        seat = bridge["ground_z"]
        north = gym["parts"][0]
        joint = north[1] - north[3] / 2 + 6.8
        for massing in (False, True):
            mesh = Mesh()
            self.site["arena"](mesh, gym, massing, bridge=bridge)
            for y, inset in (
                (low + dy - 0.01, 0.21),
                (low + dy + 0.01, 0.21),
                (joint - 0.01, 0.21),
                (joint + 0.01, 0),
                (high + dy - 0.01, 0),
                (high + dy + 0.01, 0),
            ):
                inside = low + dy < y < high + dy
                east = north[0] + north[2] / 2 - inset
                for z, edge in [(seat + top, left if inside else east), (seat, east)]:
                    if z == seat and not inside:
                        continue
                    ends = []
                    for ring, t, mat in mesh.tops:
                        if mat != "Arena_Fascia" or abs(t - z) > 1e-8:
                            continue
                        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                            if y1 < y < y2:  # east edge of an upward-facing slab
                                ends.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
                    self.assertEqual(len(ends), 1)
                    self.assertAlmostEqual(ends[0], edge)

    def test_goal_feet(self):
        mesh = Mesh()
        self.parts["track"](mesh, self.blocks["TRACK_E"])
        grass = next(box for box in mesh.boxes if box[-1] == "Main_Grass")
        posts = [
            box for box in mesh.boxes if box[-1] == "Main_White" and box[4] == 0.25
        ]
        self.assertEqual(len(posts), 4)
        for a, b, c, d, lo, hi, _ in posts:
            self.assertTrue(grass[0] <= a < b <= grass[1])
            self.assertGreaterEqual(c, grass[2] - 1e-8)
            self.assertLessEqual(d, grass[3] + 1e-8)
            self.assertAlmostEqual(max(abs(c), abs(d)), grass[3])
            self.assertAlmostEqual(lo, grass[5])
            self.assertAlmostEqual(hi - lo, 2.44)
        feet = [
            (a, b, w) for a, b, w, mat in mesh.beams if mat == "Goal_Net" and w > 0.05
        ]
        self.assertEqual(len(feet), 2)
        for a, b, width in feet:
            for foot in (a, b):
                self.assertAlmostEqual(foot[2] - width / 2, mesh.tops[0][1])
                self.assertTrue(
                    any(
                        end == foot and start[2] == 0.28 and mat == "Main_White"
                        for start, end, _, mat in mesh.beams
                    )
                )
                self.assertTrue(
                    any(
                        start == foot and end[2] == 2.67
                        for start, end, _, _ in mesh.beams
                    )
                )

    def test_court_paint_clearance(self):
        for key in ("BALL_N", "BALL_W", "TENNIS"):
            mesh = Mesh()
            self.parts["courts"](mesh, self.blocks[key])
            layers = [t for _, t, _ in mesh.tops if 0.2 < t < 0.25]
            self.assertGreaterEqual(len(set(layers)), 1 if key == "TENNIS" else 2)
            lines = [z for _, _, z, mat, _ in mesh.lines if mat == "Court_Lines"]
            self.assertTrue(lines)
            self.assertGreaterEqual(min(lines) - max(layers), 0.001 - 1e-8)
            self.assertLessEqual(max(lines) - min(layers), 0.002 + 1e-8)
            for points, width, _, mat, closed in mesh.lines:
                if mat != "Court_Lines" or not closed or len(points) != 4:
                    continue
                (x0, y0), _, (x1, y1), _ = points
                self.assertTrue(
                    any(
                        a <= x0 - width / 2 + 1e-8
                        and b >= x1 + width / 2 - 1e-8
                        and c <= y0 - width / 2 + 1e-8
                        and d >= y1 + width / 2 - 1e-8
                        and t == min(layers)
                        for a, b, c, d, _, t, _ in mesh.boxes
                    )
                )
