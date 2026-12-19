"""Check the photographed dining entrance in building-local coordinates."""

import json
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/blender-campus-3d/scripts"


class MeiFacade(unittest.TestCase):
    def test_dining_entrance(self):
        light = MagicMock()
        light.node_tree.nodes = [MagicMock(type="BSDF_PRINCIPLED")]

        def material(name, *args):
            return light if name == "Mei_Soffit_Light" else name

        with (
            patch.dict(sys.modules, geometry=SimpleNamespace(material=material)),
            patch.object(sys, "path", [str(SCRIPTS), *sys.path]),
        ):
            model = runpy.run_path(str(SCRIPTS / "meiyuan.py"))["model"]
        plan = json.loads((ROOT / "examples/wuxi/campus_layout.json").read_bytes())
        hall = next(b for b in plan["buildings"] if b["id"] == "MEI_FOOD")
        mesh = Mock()
        model(mesh, hall)
        front = -hall["size_wh"][0] / 2
        # Facing the entrance, u = -y. Each sidelight has two glazed panes.
        panes = []
        for call in mesh.face.call_args_list:
            points, mat = call.args
            if mat == "Mei_Glass" and all(
                x < front and 2.18 < abs(y) < 6.7 and z <= 4.1 for x, y, z in points
            ):
                panes.append(round(-sum(y for x, y, z in points) / len(points), 3))
        self.assertEqual(sorted(panes), [-4.945, -4.455, -3.365, -2.875, 2.875, 3.365])

        def boxes_at(u, height):
            return [
                mat
                for call in mesh.box.call_args_list
                for x, y, z, w, d, h, mat in [call.args]
                if x - w / 2 < front and abs(y + u) < d / 2 and z <= height < z + h
            ]

        for u in (-4.70, -3.12, 3.12):
            self.assertIn("Mei_Pier", boxes_at(u, 0.2))
        for u in (3.8, 4.7, 6.6):
            self.assertEqual(boxes_at(u, 1.8), ["Mei_Pier"])
        self.assertEqual(boxes_at(-0.6, 1.8), [])
        self.assertEqual(boxes_at(0.6, 1.8), ["Mei_Portal_Glass"])


if __name__ == "__main__":
    unittest.main()
