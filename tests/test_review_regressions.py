"""Behavior regressions from the v1.5 review; fixtures never touch a user repo."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "android-master" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import android_audit as audit
import export_skill_reach as exporter
import r8_report_guard as guard
from google.protobuf import json_format
import keep_radius_pb2


def valid_r8():
    return {
        "build_info": {"live_class_count": 10, "live_field_count": 5, "live_method_count": 20},
        "type_reference_table": [{"id": 1, "java_descriptor": "Lexample/Foo;"}],
        "keep_constraints_table": [{"id": 1, "constraints": ["DONT_SHRINK"]}],
        "keep_rule_blast_radius_table": [{"id": 10, "constraints_id": 1,
            "source": "-keep class example.Foo", "blast_radius": {"class_blast_radius": [100]}}],
        "kept_class_info_table": [{"id": 100, "class_reference_id": 1, "kept_by": [10]}],
    }


class AuditContractRegressions(unittest.TestCase):
    def cli(self, root, *args):
        result = subprocess.run([sys.executable, str(SCRIPTS / "android_audit.py"), str(root), *args, "--json"], capture_output=True, text=True, encoding="utf-8")
        return result.returncode, json.loads(result.stdout)

    def git(self, root, *args, input=None):
        return subprocess.run(["git", "-C", str(root), *args], input=input, capture_output=True, check=True).stdout

    def init(self, root):
        for args in [("init", "-q"), ("config", "user.email", "test@example.invalid"), ("config", "user.name", "Test")]:
            self.git(root, *args)

    def test_unmerged_index_is_incomplete_in_diff_and_staged_modes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.init(root)
            source = root / "A.kt"
            source.write_text("val x = 1\n", encoding="utf-8")
            self.git(root, "add", ".")
            self.git(root, "commit", "-qm", "base")
            oid = self.git(root, "hash-object", "-w", "--stdin", input=b"val x = 2\n").decode().strip()
            self.git(root, "update-index", "--force-remove", "A.kt")
            index = "".join(f"100644 {oid} {stage}\tA.kt\n" for stage in (1, 2, 3)).encode()
            self.git(root, "update-index", "--index-info", input=index)
            source.write_text("<<<<<<< HEAD\nval x = 2\n=======\nval x = 3\n>>>>>>> branch\n", encoding="utf-8")
            for args in [("--diff", "--strict-diff"), ("--staged",)]:
                with self.subTest(args=args):
                    code, result = self.cli(root, *args)
                    self.assertEqual(code, 2)
                    self.assertEqual(result["meta"]["status"], "INCOMPLETE_ERROR")
                    self.assertGreater(result["meta"]["git_errors"], 0)

    def test_gitlink_is_explicitly_excluded_without_reading_a_blob(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.init(root)
            (root / "A.kt").write_text("val x = 1\n", encoding="utf-8")
            self.git(root, "add", ".")
            self.git(root, "commit", "-qm", "base")
            commit = self.git(root, "rev-parse", "HEAD").decode().strip()
            self.git(root, "update-index", "--add", "--cacheinfo", f"160000,{commit},dependency.kt")
            code, result = self.cli(root, "--staged")
            self.assertEqual(code, 0)
            self.assertEqual(result["meta"]["excluded_unsupported"], 1)
            self.assertEqual(result["meta"]["scanned"], 0)
            self.assertEqual(result["meta"]["status"], "NO_APPLICABLE_FILES")

    def test_java_unicode_hidden_in_comments_is_unresolved_not_clean(self):
        cases = [
            'class T { //\\u000a void f() { System.out.println("hidden"); }\n}',
            'class T { /* \\u002a/ void f() {} // */\n}',
            'class T { String s = "\\u0061"; }',
        ]
        for source in cases:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / "T.java").write_text(source, encoding="utf-8")
                code, result = self.cli(root)
                self.assertEqual(code, 2)
                self.assertEqual(result["meta"]["status"], "INCOMPLETE_ERROR")
                self.assertGreater(result["meta"]["unparsed_calls"], 0)

    def test_keystore_presence_does_not_fetch_staged_payload(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.init(root)
            (root / "release.jks").write_bytes(b"x" * (1024 * 1024))
            self.git(root, "add", ".")
            actual_run = subprocess.run

            def forbid_blob_read(args, *rest, **kwargs):
                self.assertNotIn("--batch", args, "Metadata-only keystores must not fetch contents")
                return actual_run(args, *rest, **kwargs)

            with patch.object(audit.subprocess, "run", side_effect=forbid_blob_read):
                findings, meta = audit.scan_repo(root, staged_only=True, max_file_bytes=80)
            self.assertEqual(meta["scanned"], 1)
            self.assertEqual(meta["status"], "OK")
            self.assertEqual([f.rule_id for f in findings], ["SEC_PRIVATE_KEY_FILE"])

    def test_token_candidate_is_redacted_review_and_thresholds_are_explicit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            candidate = "sk-this_is_only_a_documentation_slug"
            (root / "Example.kt").write_text("// " + candidate, encoding="utf-8")
            for flags, expected in [(("--fail-on-high",), 0), (("--fail-on-high", "--fail-unresolved"), 1)]:
                code, result = self.cli(root, *flags)
                self.assertEqual(code, expected)
                self.assertEqual(result["confirmedCounts"]["HIGH"], 0)
                self.assertEqual(result["findings"][0]["confidence"], "review")
                self.assertNotIn(candidate, json.dumps(result))


class R8ContractRegressions(unittest.TestCase):
    def validate(self, data):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "report.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return guard.validate_r8_json(path)

    def test_valid_report_retains_real_blast_radius(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "report.json"
            path.write_text(json.dumps(valid_r8()), encoding="utf-8")
            self.assertEqual(guard.run_guarded(path, root / "out"), 0)
            report = (root / "out" / "analysis_result.txt").read_text(encoding="utf-8")
            self.assertIn("97.14%", report)
            self.assertIn('"impact": 1', report)
            self.assertIn("Lexample/Foo;", report)

    def test_protobuf_roundtrip_and_zero_ids_are_supported(self):
        data = valid_r8()
        data["keep_constraints_table"][0]["id"] = 0
        data["keep_rule_blast_radius_table"][0]["constraints_id"] = 0
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "report.pb"
            path.write_bytes(json_format.ParseDict(data, keep_radius_pb2.BlastRadiusContainer()).SerializeToString())
            self.assertEqual(guard.run_guarded(path, root / "out"), 0)

    def test_dangling_blast_radius_and_subsumption_are_rejected(self):
        for field in ["class_blast_radius", "field_blast_radius", "method_blast_radius", "subsumed_by"]:
            with self.subTest(field=field):
                data = valid_r8()
                data["keep_rule_blast_radius_table"][0]["blast_radius"][field] = [999]
                self.assertFalse(self.validate(data)[0])

    def test_missing_constraints_unknown_kept_by_and_duplicate_ids_are_rejected(self):
        cases = []
        missing = valid_r8()
        del missing["keep_rule_blast_radius_table"][0]["constraints_id"]
        cases.append(missing)
        dangling = valid_r8()
        dangling["kept_class_info_table"][0]["kept_by"] = [999]
        cases.append(dangling)
        duplicate = valid_r8()
        duplicate["keep_constraints_table"].append(copy.deepcopy(duplicate["keep_constraints_table"][0]))
        cases.append(duplicate)
        for data in cases:
            with self.subTest(data=data):
                self.assertFalse(self.validate(data)[0])

    def test_bad_shapes_counts_and_unknown_schema_return_exit2_without_traceback(self):
        cases = [
            {"build_info": {"live_class_count": "bad"}},
            {"build_info": {"live_class_count": -1}},
            {"build_info": {"live_class_count": 1}, "keep_constraints_table": None},
            {"build_info": {"live_class_count": 1}, "kept_class_info_table": ["bad"]},
            {"build_info": {"live_class_count": 1}, "unknown_table": []},
        ]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for index, data in enumerate(cases):
                with self.subTest(data=data):
                    path = root / f"bad{index}.json"
                    path.write_text(json.dumps(data), encoding="utf-8")
                    result = subprocess.run([sys.executable, str(SCRIPTS / "r8_report_guard.py"), str(path), "--out-dir", str(root / "out")], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("NO_DATA", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertNotIn("100.00%", result.stdout)

    def test_valid_unconstrained_live_report_can_score_100(self):
        self.assertTrue(self.validate({"build_info": {"live_class_count": 5}})[0])


class RoutingExportRegressions(unittest.TestCase):
    def test_abstention_cases_use_out_of_scope(self):
        records = exporter.convert_to_skill_reach_records({"cases": [
            {"id": "backend", "prompt": "Explain a backend API", "kind": "neighbor_negative", "expectSkillActive": False},
            {"id": "android", "prompt": "Build Android UI", "expectSkillActive": True},
        ]})
        self.assertEqual((records[0]["kind"], records[0]["expected_skill"]), ("out_of_scope", None))
        self.assertEqual((records[1]["kind"], records[1]["expected_skill"]), ("implicit", "android-master"))

    def test_invalid_fixture_input_is_rejected_instead_of_successful_empty_export(self):
        for payload in [{}, {"cases": "bad"}, {"cases": [{"id": "x", "prompt": "x", "expectSkillActive": "false"}]}]:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                exporter.convert_to_skill_reach_records(payload)


if __name__ == "__main__":
    unittest.main()
