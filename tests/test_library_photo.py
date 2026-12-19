"""Projection checks against two independent lake photographs, not a height survey."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/blender-campus-3d/scripts"))


class LibraryPhotoTest(unittest.TestCase):
    def setUp(self):
        plan = json.loads((ROOT / "examples/wuxi/campus_layout.json").read_bytes())
        self.lib = next(b for b in plan["buildings"] if b["id"] == "LIB")

    def test_overall_proportions_at_ground_and_crown(self):
        # Based on ~76.6 m eave diameter. Filenames, crops and assumptions in
        # examples/wuxi/实景校核.md. Keep broad tolerances for the uncalibrated lens.
        diameter = self.lib["size_wh"][0]
        h = self.lib["height"]
        self.assertTrue(0.72 < h / diameter < 0.84, "Crown flattened into last floor")
        from library_section import Section

        s = Section(diameter / 2, h)
        self.assertTrue(8.3 < s.band(0) < 9.6)
        self.assertTrue(4.6 < s.band(1) - s.band(0) < 5.3)
        self.assertTrue(27 < s.band(4) < 30.5)
        # Pole/whole height projects to 134/838 and 107/703 on A and C.
        for ratio in (134 / 838, 107 / 703):
            self.assertAlmostEqual((h - s.apex) / h, ratio, delta=0.02)
        self.assertGreater(s.apex - s.collar, 6)
        self.assertLess(s.apex - s.collar, 10)

    def test_oblique_eave_changes_direction(self):
        from library_section import Section

        s = Section(self.lib["size_wh"][0] / 2, self.lib["height"])
        # Opposite lake cameras: left edge higher in A, right higher in C.
        for eye, sign in [(-58, 1), (14, -1)]:
            left, right = [s.eave(math.radians(eye + offset)) for offset in (-76, 76)]
            self.assertGreater((left - right) * sign, 4.5)
        self.assertLess(abs(s.eave(math.radians(-21)) - s.band(4)), 1)
        self.assertGreater(s.eave(math.radians(160)), s.band(5) + 5)
        self.assertLess(s.eave(math.radians(-21)), s.band(5) - 3)
        self.assertLessEqual(s.wall(s.eave(math.radians(160))), s.radius - 0.8)
        # Cone-tapered eave stays flush with the flared shell: smaller on the low
        # lake side than the 38.29 m high side, yet always outside the top fascia.
        for deg in (-24, 60, 156):
            rad = math.radians(deg)
            self.assertGreater(s.eave_radius(rad), s.wall(s.eave(rad)) + 0.86)
        self.assertLess(s.eave_radius(math.radians(-24)), s.radius - 1.0)
        self.assertAlmostEqual(s.eave_radius(math.radians(156)), s.radius, places=3)


if __name__ == "__main__":
    unittest.main()
