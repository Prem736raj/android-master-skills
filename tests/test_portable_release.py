"""Exercise actual copied/archive installs from unrelated working directories."""
from pathlib import Path
import json
import hashlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_release


class PortableReleaseTests(unittest.TestCase):
    def run_helper(self, skill, name, args, cwd):
        return subprocess.run([sys.executable, "-X", "utf8", str(skill / "scripts" / name), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")

    def exercise_install(self, skill, base):
        package_release.validate_tree(skill)
        self.assertEqual((skill / "LICENSE.txt").read_bytes(), (ROOT / "APACHE-2.0-LICENSE.txt").read_bytes())
        self.assertTrue((skill / "NOTICE.md").is_file())
        export = self.run_helper(skill, "export_skill_reach.py", [], base)
        self.assertEqual(export.returncode, 0, export.stderr)
        records = [json.loads(line) for line in export.stdout.splitlines()]
        expected = json.loads((skill / "assets/routing-evals.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual(len(records), len(expected))
        self.assertTrue(any(row["expected_skill"] is None for row in records))
        section = self.run_helper(skill, "read_section.py", ["01", "--section", "Render, Inspect"], base)
        self.assertEqual(section.returncode, 0, section.stderr)
        self.assertIn("Render, Inspect, Refine", section.stdout)
        self.assertNotIn("Composable API & Slot Design", section.stdout)
        guide = (skill / "references/03-compose-performance-r8-anr.md").read_text(encoding="utf-8")
        example = next(line.strip() for line in guide.splitlines()
                       if line.strip().startswith("python ") and "r8_report_guard.py" in line)
        report = base / "empty report.pb"
        report.write_bytes(b"")
        values = {"<skill>": skill, "<report.pb>": report, "<new-directory>": base / "output",
                  "<android-project>": base}
        args = shlex.split(example)[1:]
        for key, value in values.items():
            args = [item.replace(key, str(value)) for item in args]
        r8 = subprocess.run([sys.executable, *args], cwd=base, capture_output=True, text=True)
        self.assertEqual(r8.returncode, 2)
        self.assertIn("NO_DATA", r8.stderr)
        bootstrap = base / "bootstrap"
        for name in ("gradlew", "gradlew.bat", "gradle/wrapper/gradle-wrapper.jar"):
            p = bootstrap / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"trusted test wrapper; never executed")
        cases = json.loads((skill / "assets/evals/cases.json").read_text(encoding="utf-8"))["cases"]
        for case in cases:
            target = base / case["id"]
            prepared = self.run_helper(skill, "prepare_app_eval.py", [case["id"], str(target), "--bootstrap", str(bootstrap)], base)
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            self.assertTrue((target / "app/src/main/kotlin/dev/androidmaster/eval/EvalScreen.kt").is_file())
            doctor = self.run_helper(skill, "android_doctor.py", [str(target), "--json"], base)
            self.assertEqual(doctor.returncode, 0, doctor.stderr)
            report = json.loads(doctor.stdout)
            self.assertEqual(report["androidCandidates"][0]["project"], ":app")
            self.assertFalse(report["wrapper"]["missing"])
            evidence = json.loads((target / "evaluation-evidence.json").read_text(encoding="utf-8"))
            self.assertTrue(all(item["status"] == "not_run" for item in evidence["dimensions"].values()))
        receipt = subprocess.run([sys.executable, str(skill / "assets/evals/check_receipt.py"), "--help"], cwd=base, capture_output=True, text=True)
        self.assertEqual(receipt.returncode, 0, receipt.stderr)

    def test_documented_folder_copy_is_self_contained(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            skill = base / "agent/skills/android-master"
            shutil.copytree(ROOT / "skills/android-master", skill, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            self.exercise_install(skill, base)

    def test_both_release_archives_preserve_sources_and_standalone_behavior(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            report = package_release.build(ROOT, base / "release")
            repeat = package_release.build(ROOT, base / "repeat")
            for kind, source in (("plugin", ROOT), ("standalone", ROOT / "skills/android-master")):
                archive = base / "release" / report["artifacts"][kind]["file"]
                self.assertEqual(archive.read_bytes(), (base / "repeat" / repeat["artifacts"][kind]["file"]).read_bytes())
                self.assertEqual(package_release.digest(archive.read_bytes()), report["artifacts"][kind]["sha256"])
                with zipfile.ZipFile(archive) as package:
                    expected = {"android-master/" + p.relative_to(source).as_posix(): p.read_bytes() for p in package_release.files(source)}
                    self.assertEqual(set(package.namelist()), set(expected))
                    for name, contents in expected.items():
                        self.assertEqual(package.read(name), contents, name)
                    package.extractall(base / kind)
            self.exercise_install(base / "standalone/android-master", base)

    def test_release_rejects_existing_output_and_preserves_content(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            sentinel = output / "user-content.txt"
            sentinel.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError, "must not exist"):
                package_release.build(ROOT, output)
            self.assertEqual(sentinel.read_bytes(), b"keep")

    def test_missing_or_parent_reference_is_not_a_portable_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "sibling.md").write_text("exists outside install", encoding="utf-8")
            skill = base / "skill"
            skill.mkdir()
            for link in ("missing.md", "../sibling.md"):
                (skill / "SKILL.md").write_text(f"[resource]({link})", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Missing or external"):
                    package_release.validate_tree(skill)

    def test_worktree_pointer_and_caches_are_not_packaged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").write_text("gitdir: private host path", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__/cache.pyc").write_bytes(b"cache")
            for private in ("local.properties", "google-services.json", "key.properties", ".env", "upload.JKS", "notes.apk"):
                (root / private).write_bytes(b"local only")
            (root / "SKILL.md").write_text("skill", encoding="utf-8")
            self.assertEqual([p.name for p in package_release.files(root)], ["SKILL.md"])

    def test_published_historical_controls_match_retained_logs(self):
        report_path = ROOT / "evals/results/fixture-controls-2026-12-02.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        for item in report["logs"]:
            path = report_path.parent / item["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["publishedSha256"])
        for condition in ("seed", "fixed"):
            log = report_path.parent / f"logs/eval-r8-release-{condition}-smoke.txt"
            self.assertEqual(json.loads(log.read_text(encoding="utf-8")), report["minifiedReleaseSmoke"][condition])
