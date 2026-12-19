"""Offline launcher tests. No Tk display, chat service or Blender installation."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "examples/wuxi"
sys.path.insert(0, str(HERE))
import doubao

SHOTS = [
    {"地点": "南门", "光照": "日间"},
    {"地点": "滨江大礼堂", "光照": "黄昏"},
    {"地点": "主体育场", "光照": "雪景"},
]
PLAN = json.dumps({"shots": SHOTS}, ensure_ascii=False)
BLOCK = f"```json\r\n{PLAN}\r\n```"


class LauncherTest(unittest.TestCase):
    def test_plain_and_explained_fence(self):
        self.assertEqual(doubao.validate_reply(PLAN), (SHOTS, False))
        self.assertEqual(
            doubao.validate_reply("分镜如下：\n" + BLOCK + "\n结束。"), (SHOTS, True)
        )

    def test_invalid_never_reaches_build(self):
        with patch.object(doubao.subprocess, "run") as run:
            for raw in (
                "",
                PLAN + PLAN,
                PLAN + BLOCK,
                BLOCK + "{}",
                BLOCK * 2,
                "```python\nprint('bad')\n```",
                "```json\n" + PLAN * 2 + "\n```",
                PLAN.replace('"shots":', '"shots":[],"shots":'),
                PLAN.replace("雪景", "雨夜"),
                PLAN.replace('"南门"', '"南门","代码":"bad"'),
                "x" * 8192 + BLOCK,
                "[" * 2000,
            ):
                with self.subTest(raw=raw[:40]), self.assertRaises(ValueError):
                    doubao.rebuild(raw, None, None, False, self.fail)
            run.assert_not_called()

    @patch.object(doubao, "check_dependencies")
    @patch.object(doubao.subprocess, "run")
    def test_new_run_preserves_original_and_passes_only_validated_plan(self, run, deps):
        raw = "  说明 & echo 123\r\n" + BLOCK + "\r\n"

        def fake(command, **kwargs):
            self.assertFalse(kwargs.get("shell"))
            self.assertNotIn("echo", " ".join(command))
            out = Path(command[command.index("--out") + 1])
            plan = Path(command[command.index("--plan") + 1])
            self.assertEqual(
                json.loads(plan.read_text(encoding="utf8")), {"shots": SHOTS}
            )
            self.assertEqual((out.parent / "原回答.txt").read_bytes(), raw.encode())
            expected = [
                sys.executable,
                "-B",
                "-u",
                str(HERE / "classroom.py"),
                "--assignment",
                "axis",
                "--plan",
                str(out.parent / "shots.json"),
                "--blender",
                str(blender.resolve()),
                "--out",
                str(out),
            ]
            self.assertEqual(command, expected + flags)
            self.assertEqual(kwargs["cwd"], doubao.classroom.ROOT)
            self.assertEqual(list(out.iterdir()), [])
            (out / "00_课堂演示.html").touch()
            return subprocess.CompletedProcess(command, 0)

        run.side_effect = fake
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            blender = parent / "Blender 安装" / "blender.exe"
            blender.parent.mkdir()
            blender.touch()
            old = parent / "00_课堂演示.html"
            old.write_bytes(b"old")
            pages = []
            for final, exhibit, flags in (
                (False, False, []),
                (True, False, ["--final"]),
                (False, True, ["--exhibit"]),
            ):
                pages.append(
                    doubao.rebuild(
                        raw, blender, parent, final, lambda s: None, exhibit=exhibit
                    )
                )
            self.assertEqual(len(set(pages)), 3)
            self.assertTrue(all(p.is_file() for p in pages))
            self.assertEqual(old.read_bytes(), b"old")

    @patch.object(doubao, "check_dependencies")
    @patch.object(doubao.subprocess, "run")
    def test_failed_process_keeps_evidence(self, run, deps):
        run.return_value.returncode = 1
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            blender = parent / "blender.exe"
            blender.touch()
            with self.assertRaisesRegex(RuntimeError, "build.log"):
                doubao.rebuild(PLAN, blender, parent, False, lambda s: None)
            (log,) = parent.glob("中轴_*/build.log")
            self.assertEqual((log.parent / "原回答.txt").read_bytes(), PLAN.encode())
            self.assertIn("未完成", log.read_text(encoding="utf8"))

    def test_manual_save_keeps_invalid_input_exactly_and_never_reuses_path(self):
        raw = "\ufeff  还没写完 🍂\r\n" + BLOCK + "\n{}  "
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            first = doubao.save_draft(parent, raw)
            second = doubao.save_draft(parent, PLAN)
            self.assertNotEqual(first.parent, second.parent)
            self.assertEqual(first.read_bytes(), raw.encode())
            self.assertEqual(second.read_bytes(), PLAN.encode())

    @patch.object(doubao.subprocess, "run")
    def test_preflight_errors_are_logged_after_archiving_and_allow_retry(self, run):
        raw = "  第一稿\r\n" + BLOCK + "\r\n"
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            blender = parent / "blender.exe"
            with self.assertRaisesRegex(RuntimeError, "blender.exe"):
                doubao.rebuild(raw, blender, parent, False, self.fail)
            (first,) = parent.glob("中轴_*")
            self.assertIn(
                "blender.exe", (first / "build.log").read_text(encoding="utf8")
            )
            blender.touch()
            with (
                patch.object(
                    doubao, "version", side_effect=doubao.PackageNotFoundError
                ),
                self.assertRaises(RuntimeError) as error,
            ):
                doubao.rebuild(raw, blender, parent, False, self.fail)
            (second,) = set(parent.glob("中轴_*")) - {first}
            hint = f'"{sys.executable}" -m pip install "Pillow>=10.1"'
            self.assertIn(hint, str(error.exception))
            self.assertIn(hint, (second / "build.log").read_text(encoding="utf8"))
            for folder in first, second:
                self.assertEqual((folder / "原回答.txt").read_bytes(), raw.encode())
                self.assertEqual(
                    json.loads((folder / "shots.json").read_bytes()), {"shots": SHOTS}
                )
            run.assert_not_called()

    @patch.object(doubao, "check_dependencies")
    @patch.object(doubao.subprocess, "run")
    def test_collisions_never_truncate_or_launch(self, run, deps):
        for name in ("原回答.txt", "shots.json", "build.log", "成果"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                parent = Path(directory)
                blender = parent / "blender.exe"
                blender.touch()
                old = parent / name
                old.write_bytes(b"keep")
                with (
                    patch.object(tempfile, "mkdtemp", return_value=directory),
                    self.assertRaises(RuntimeError),
                ):
                    doubao.rebuild(PLAN, blender, parent, False, self.fail)
                self.assertEqual(old.read_bytes(), b"keep")
        run.assert_not_called()

    @patch.object(doubao.subprocess, "run")
    def test_original_write_error_does_not_claim_a_backup(self, run):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            with (
                patch.object(Path, "open", side_effect=OSError("磁盘已满")),
                self.assertRaisesRegex(RuntimeError, "原回答保存或核对失败"),
            ):
                doubao.rebuild(PLAN, parent / "blender.exe", parent, False, self.fail)
            self.assertFalse(list(parent.glob("*/build.log")))
            self.assertEqual(
                doubao.save_draft(parent, PLAN).read_bytes(), PLAN.encode()
            )
        run.assert_not_called()

    @patch.object(doubao, "check_dependencies")
    @patch.object(doubao.subprocess, "run")
    def test_wrong_saved_text_or_changed_plan_stops_before_launch(self, run, deps):
        for name in ("原回答.txt", "shots.json"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                parent = Path(directory)
                blender = parent / "blender.exe"
                blender.touch()

                def change_saved_file(_, parent=parent, name=name):
                    (saved,) = parent.glob(f"中轴_*/{name}")
                    saved.write_bytes(PLAN.encode() if name == "原回答.txt" else b"{}")

                with self.assertRaisesRegex(RuntimeError, "不一致"):
                    doubao.rebuild(BLOCK, blender, parent, False, change_saved_file)
        run.assert_not_called()

    @patch.object(doubao, "check_dependencies")
    @patch.object(doubao.subprocess, "run")
    def test_zero_exit_without_page_is_not_success(self, run, deps):
        run.return_value.returncode = 0
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            blender = parent / "blender.exe"
            blender.touch()
            with self.assertRaisesRegex(RuntimeError, "未完成"):
                doubao.rebuild(BLOCK, blender, parent, False, lambda _: None)

    @patch.object(doubao.subprocess, "run")
    def test_bad_options_never_launch(self, run):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            exe = parent / "other.exe"
            exe.touch()
            with self.assertRaises(ValueError):
                doubao.rebuild(PLAN, exe, parent, "--final", self.fail)
            for final, exhibit in ((True, True), (False, "--exhibit"), (False, 1)):
                with self.assertRaises(ValueError):
                    doubao.rebuild(PLAN, exe, parent, final, self.fail, exhibit=exhibit)
            self.assertFalse(list(parent.glob("中轴_*")))
            with self.assertRaisesRegex(RuntimeError, "blender.exe"):
                doubao.rebuild(PLAN, exe, parent, False, self.fail)
        run.assert_not_called()

    @patch.object(doubao.subprocess, "run")
    def test_unwritable_destination_does_not_claim_a_backup(self, run):
        with (
            patch.object(tempfile, "mkdtemp", side_effect=PermissionError),
            self.assertRaisesRegex(RuntimeError, "尚未保存"),
        ):
            doubao.rebuild(PLAN, None, HERE, False, self.fail)
        run.assert_not_called()
