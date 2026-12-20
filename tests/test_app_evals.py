"""Preparation regressions: never overwrite a project or claim tests have run."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/android-master/scripts"))
import prepare_app_eval
sys.path.insert(0, str(prepare_app_eval.EVALS))
import check_receipt


class ReceiptLayoutTests(unittest.TestCase):
    def test_uses_fresh_json_artifact_even_when_cli_prints_diagnostics(self):
        outputs = []

        def command(args):
            self.assertEqual(args[:3], ["android", "layout", "--device=test"])
            path = Path(args[3].removeprefix("--output="))
            self.assertFalse(path.exists())
            outputs.append(path)
            path.write_bytes(b'[{"active":true}]')
            return b"Starting layout service"

        for _ in range(2):
            self.assertEqual(check_receipt.read_layout(command, "android", "test"), [{"active": True}])
            self.assertFalse(outputs[-1].exists())
        self.assertNotEqual(outputs[0], outputs[1])

    def test_fails_closed_on_missing_malformed_oversized_or_nonlist_output(self):
        for payload, error in ((None, OSError), (b"", ValueError), (b"{}", RuntimeError),
                               (b" " * 1_000_001, RuntimeError)):
            def command(args):
                if payload is not None:
                    Path(args[3].removeprefix("--output=")).write_bytes(payload)
                return b"[]"

            with self.subTest(payload_size=len(payload or b"")), self.assertRaises(error):
                check_receipt.read_layout(command, "android", "test")


class AppEvaluationPreparationTests(unittest.TestCase):
    def bootstrap(self, root):
        source = root / "bootstrap"
        for name in prepare_app_eval.WRAPPER_FILES:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"trusted test wrapper")
        (source / "unrelated-secret.txt").write_text("not an input", encoding="utf-8")
        return source

    def test_prepares_each_case_without_importing_unrelated_project_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bootstrap = self.bootstrap(root)
            cases = json.loads((prepare_app_eval.EVALS / "cases.json").read_text(encoding="utf-8"))["cases"]
            for case in cases:
                target = prepare_app_eval.prepare(case["id"], root / case["id"], bootstrap)
                self.assertTrue((target / "app/src/main/kotlin/dev/androidmaster/eval/EvalScreen.kt").is_file())
                self.assertTrue((target / "app/src/androidTest/kotlin/dev/androidmaster/eval/AcceptanceTest.kt").is_file())
                self.assertFalse((target / "unrelated-secret.txt").exists())
                report = json.loads((target / "evaluation-evidence.json").read_text(encoding="utf-8"))
                self.assertEqual(set(report["dimensions"]), {"compilation", "behavior", "visual_review", "reference_loading"})
                self.assertTrue(all(item == {"status": "not_run", "evidence": []} for item in report["dimensions"].values()))
                self.assertTrue(report["seedSha256"])
                self.assertEqual(len(report["wrapperSha256"]), 3)
            self.assertTrue((root / "release-r8/app/src/main/assets/formatter.txt").is_file())

    def test_rejects_existing_destination_and_keeps_its_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bootstrap = self.bootstrap(root)
            target = root / "existing"
            target.mkdir()
            sentinel = target / "user-file.txt"
            sentinel.write_bytes(b"keep me")
            with self.assertRaisesRegex(ValueError, "must not exist"):
                prepare_app_eval.prepare("expense-screen", target, bootstrap)
            self.assertEqual(sentinel.read_bytes(), b"keep me")

    def test_invalid_case_and_missing_wrapper_make_no_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bootstrap = self.bootstrap(root)
            target = root / "new"
            with self.assertRaisesRegex(ValueError, "Unknown case"):
                prepare_app_eval.prepare("../outside", target, bootstrap)
            (bootstrap / "gradlew").unlink()
            with self.assertRaisesRegex(ValueError, "Missing trusted"):
                prepare_app_eval.prepare("release-r8", target, bootstrap)
            self.assertFalse(target.exists())

    def test_rejects_plugin_as_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "outside"):
                prepare_app_eval.prepare("expense-screen", ROOT / "do-not-create", self.bootstrap(Path(temp)))
        self.assertFalse((ROOT / "do-not-create").exists())
