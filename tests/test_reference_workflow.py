import copy
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from reference_workflow import CHECKS, VIEWS, Workflow


def png(color: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes((0, color, 0, 0))))
        + chunk(b"IEND", b"")
    )


class ReferenceWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "project with spaces"
        (self.root / "characters").mkdir(parents=True)
        (self.root / "characters" / "hero.txt").write_text("Silver hair, green eyes, navy jacket.", encoding="utf-8")
        self.workflow = Workflow(self.root, "hero")
        self.workflow.start()

    def generate_set(self):
        for index, view in enumerate(VIEWS):
            self.workflow.request(view)
            source = self.root / f"{view}-download.wrong-extension"
            source.write_bytes(png(index))
            self.workflow.ingest(view, source)

    def report(self, passed=True):
        status = self.workflow.status()
        return {
            "attempt": status["attempt"],
            "brief_sha256": status["brief_sha256"],
            "image_sha256": {view: image["sha256"] for view, image in status["images"].items()},
            "checks": {name: {"passed": passed, "reason": "Specific visual observation."} for name in CHECKS},
        }

    def decide(self, report):
        path = self.root / "review-input.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        return self.workflow.decide(path)

    def test_generate_runs_antigravity_and_ingests_single_image(self):
        def fake_agy(command, **kwargs):
            task = command[2]
            target = task.split("save the original image file as ")[1].split(" with its true")[0]
            Path(target + ".png").write_bytes(png(7))
            kwargs["stdout"].write("Antigravity generated one image.\n")
            return subprocess.CompletedProcess(command, 0)

        with patch("reference_workflow.shutil.which", return_value="agy"), \
                patch("reference_workflow.subprocess.run", side_effect=fake_agy) as run:
            result = self.workflow.generate("front")
        self.assertEqual(run.call_args.args[0][:2], ["agy", "-p"])
        self.assertEqual(run.call_args.kwargs["cwd"], self.root)
        self.assertIsNotNone(run.call_args.kwargs["stdout"])
        self.assertEqual(
            Path(result["generation_log"]).read_text(encoding="utf-8"),
            "Antigravity generated one image.\n",
        )
        self.assertIn("front", result["images"])
        with patch("reference_workflow.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "agy"):
                self.workflow.generate("left")
        self.assertNotIn("left", self.workflow.status()["requested"])

    def test_antigravity_failure_is_logged_and_does_not_retry_reserved_request(self):
        def fake_agy(command, **kwargs):
            kwargs["stdout"].write("authentication failed\n")
            return subprocess.CompletedProcess(command, 7)

        with patch("reference_workflow.shutil.which", return_value="agy"), \
                patch("reference_workflow.subprocess.run", side_effect=fake_agy):
            with self.assertRaisesRegex(ValueError, "exit code 7.*antigravity-attempt-1-front.log"):
                self.workflow.generate("front")
        status = self.workflow.status()
        self.assertEqual(status["requested"], ["front"])
        log_path = self.workflow.folder.parent / "logs" / "antigravity-attempt-1-front.log"
        self.assertIn("authentication failed", log_path.read_text(encoding="utf-8"))

    def test_approval_preserves_images_and_blocks_reset(self):
        self.generate_set()
        result = self.decide(self.report())
        self.assertEqual(result["phase"], "approved")
        for index, view in enumerate(VIEWS):
            path = Path(result["image_paths"][view])
            self.assertEqual(path.suffix, ".png")
            self.assertEqual(path.read_bytes(), png(index))
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.workflow.start()

    def test_one_regeneration_round_then_block(self):
        self.generate_set()
        self.assertEqual(self.decide(self.report(False))["phase"], "retry_available")
        self.workflow.retry()
        request = self.workflow.request("front")
        self.assertIn("Specific visual observation.", Path(request["prompt_file"]).read_text())
        source = self.root / "front-retry.png"
        source.write_bytes(png(0))
        self.workflow.ingest("front", source)
        for index, view in enumerate(VIEWS[1:], 1):
            self.workflow.request(view)
            source.write_bytes(png(index))
            self.workflow.ingest(view, source)
        self.assertEqual(self.decide(self.report(False))["phase"], "blocked")
        for action in (self.workflow.retry, lambda: self.workflow.request("front"), self.workflow.start):
            with self.assertRaises(ValueError):
                action()

    def test_front_before_sides_and_single_submission(self):
        with self.assertRaisesRegex(ValueError, "front image"):
            self.workflow.request("left")
        self.workflow.request("front")
        with self.assertRaisesRegex(ValueError, "already reserved"):
            self.workflow.request("front")
        with self.assertRaisesRegex(ValueError, "only after"):
            self.workflow.retry()

    def test_side_request_attaches_current_front(self):
        self.workflow.request("front")
        source = self.root / "front.png"
        source.write_bytes(png(1))
        self.workflow.ingest("front", source)
        request = self.workflow.request("left")
        self.assertEqual(len(request["attach"]), 1)
        self.assertEqual(Path(request["attach"][0]).read_bytes(), png(1))
        self.assertIn("ONLY the left view", Path(request["prompt_file"]).read_text())

    def test_download_errors_do_not_become_success(self):
        self.workflow.request("front")
        source = self.root / "download.png"
        source.write_text("<html>sign in to continue</html>", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not a recognized"):
            self.workflow.ingest("front", source)
        source.write_bytes(png(1))
        self.workflow.ingest("front", source)
        self.workflow.request("left")
        with self.assertRaisesRegex(ValueError, "same download"):
            self.workflow.ingest("left", source)

    def test_incomplete_images_cannot_be_reviewed(self):
        with self.assertRaisesRegex(ValueError, "All three"):
            self.workflow.decide(self.root / "absent-report.json")

    def test_malformed_stale_or_partial_reviews_cannot_approve(self):
        self.generate_set()
        valid = self.report()
        mutations = [
            {"attempt": 2},
            {"image_sha256": {}},
            {"brief_sha256": "incorrect"},
            {"checks": {}},
        ]
        bad_boolean = copy.deepcopy(valid)
        bad_boolean["checks"]["matches_brief"]["passed"] = "true"
        bad_reason = copy.deepcopy(valid)
        bad_reason["checks"]["matches_brief"]["reason"] = ""
        reports = [dict(valid, **mutation) for mutation in mutations] + [bad_boolean, bad_reason, []]
        for report in reports:
            with self.subTest(report=report), self.assertRaises(ValueError):
                self.decide(report)
            self.assertEqual(self.workflow.status()["phase"], "ready_for_review")
        self.assertFalse((self.workflow.folder / "approved").exists())

    def test_changed_files_invalidate_approval(self):
        self.generate_set()
        result = self.decide(self.report())
        Path(result["image_paths"]["front"]).write_bytes(png(99))
        with self.assertRaisesRegex(ValueError, "Approved front changed"):
            self.workflow.status()

    def test_changed_brief_and_staged_images_block_review(self):
        self.generate_set()
        report = self.report()
        status = self.workflow.status()
        Path(status["image_paths"]["front"]).write_bytes(png(99))
        with self.assertRaisesRegex(ValueError, "changed after ingestion"):
            self.decide(report)
        self.workflow.brief.write_text("A different character.", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "brief changed"):
            self.workflow.status()

    def test_character_path_traversal_is_rejected(self):
        for name in ("../hero", "hero/name", "hero\\name", "hero;command"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Workflow(self.root, name)

    def test_lock_blocks_second_coordinator(self):
        with self.workflow.lock():
            with self.assertRaisesRegex(ValueError, "locked"):
                with self.workflow.lock():
                    self.fail("Second coordinator acquired the lock.")
        self.assertFalse((self.workflow.folder / ".lock").exists())

    def test_launcher_uses_existing_claude_with_sonnet_without_requiring_browser(self):
        with patch("reference_workflow.shutil.which", return_value="claude") as lookup:
            with patch("reference_workflow.subprocess.run") as run:
                self.workflow.run()
        lookup.assert_called_once_with("claude")
        self.assertEqual(run.call_args.args[0][:3], ["claude", "--model", "sonnet"])
        self.assertIn("only if browser Gemini fallback is needed", run.call_args.args[0][3])
        self.assertEqual(run.call_args.kwargs["cwd"], self.root)
        with patch("reference_workflow.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "Claude Code is missing"):
                self.workflow.run()


if __name__ == "__main__":
    unittest.main()
