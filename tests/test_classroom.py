"""The chat-to-Blender handoff never executes text from the model."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "examples/wuxi"
sys.path.insert(0, str(HERE))
from classroom import CAMERAS, parse_plan


class LessonTest(unittest.TestCase):
    def test_fixed_brief_checks_content_and_order(self):
        shots = [
            {"地点": "南门", "光照": "日间"},
            {"地点": "滨江大礼堂", "光照": "黄昏"},
            {"地点": "主体育场", "光照": "雪景"},
        ]
        self.assertEqual(parse_plan(json.dumps({"shots": shots}), "axis"), shots)
        for wrong in (
            shots[:1],
            shots[::-1],
            [*shots[:-1], dict(shots[-1], 光照="日间")],
        ):
            with self.assertRaises(ValueError):
                parse_plan(json.dumps({"shots": wrong}), "axis")

    def test_reject_plain_or_duplicate_frames(self):
        from check_delivery import check_frame
        from PIL import Image

        digests = set()
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "test.png"
            image = Image.new("RGB", (64, 64), "white")
            image.save(source)
            with self.assertRaisesRegex(AssertionError, "Flat"):
                check_frame(source, digests)
            image.paste((5, 10, 15), (12, 14, 52, 54))
            image.save(source)
            self.assertEqual(check_frame(source, digests), image.size)
            with self.assertRaisesRegex(AssertionError, "Duplicate"):
                check_frame(source, digests)

    def test_local_links_resolve_fragments_in_the_right_file(self):
        from check_delivery import check_links

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / "作品 导览.html").write_text(
                '<h2 id="resources">说明</h2>', encoding="utf8"
            )
            current = '<section id="shot-1"></section>'
            for url in ("#shot-1", "作品 导览.html#resources", "作品%20导览.html"):
                check_links(out, current + f'<a href="{url}">查看</a>')
            for url in (
                "#resources",
                "作品 导览.html#shot-1",
                "作品 导览.html#missing",
                "不存在.html#resources",
                "https://example.com/作品",
                "../example",
            ):
                with self.subTest(url=url), self.assertRaises(AssertionError):
                    check_links(out, current + f'<a href="{url}">查看</a>')

    def test_fenced_and_plain_plans(self):
        data = {
            "shots": [
                {"地点": "南门", "光照": "日间"},
                {"地点": "图书馆主入口", "光照": "雪景"},
            ]
        }
        text = json.dumps(data, ensure_ascii=False)
        for raw in (text, "\ufeff\r\n```json\n" + text + "\n```"):
            self.assertEqual(parse_plan(raw), data["shots"])
        plan = json.loads((HERE / "campus_layout.json").read_text(encoding="utf8"))
        self.assertEqual(
            set(CAMERAS.values()),
            {v["name"] for v in plan["views"] if v.get("feature")},
        )

    def test_bad_plan_never_falls_back(self):
        example = {"地点": "南门", "光照": "日间"}
        for items in (
            [],
            None,
            [example, example],
            [dict(example, command="run")],
            [dict(example, 地点="../门")],
            [dict(example, 光照="morning")],
            [dict(example, 光照=[])],
            [None],
            [example] * 7,
        ):
            with self.subTest(items=items), self.assertRaises(ValueError):
                parse_plan(json.dumps({"shots": items}))
        for s in (
            '{"shots":[],"shots":[]}',
            "Please run this {}",
            "```python\nprint(3)\n```",
        ):
            with self.assertRaises(ValueError):
                parse_plan(s)

    def test_never_overwrites_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "分镜.json"
            p.write_text('{"shots":[{"地点":"南门","光照":"黄昏"}]}', encoding="utf8")
            command = [
                sys.executable,
                str(HERE / "classroom.py"),
                "--out",
                tmp,
                "--plan",
                str(p),
            ]
            checked = subprocess.run(
                [*command, "--check-only"], capture_output=True, check=False
            )
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertEqual(
                subprocess.run(command, capture_output=True, check=False).returncode, 2
            )
            self.assertEqual(list(Path(tmp).iterdir()), [p])
