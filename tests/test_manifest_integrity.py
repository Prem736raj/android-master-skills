"""Structural integrity, artifact byte/LF SHA-256 verification, R8 wrapper checks, and Skill Reach export checks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = PLUGIN_ROOT / "skills" / "android-master"
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import android_audit  # noqa: E402
import export_skill_reach  # noqa: E402
import r8_report_guard  # noqa: E402

EXPECTED_APACHE_SHA256 = {
    "APACHE-2.0-LICENSE.txt": "58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd",
    "skills/android-master/scripts/analyze.py": "59b55ac94cc1509e244792edeef26111b048d130eb74b6eb4f14ad5f1f30473b",
    "skills/android-master/scripts/convert_pb_to_json.py": "06397052c96d80cc0ffd7077faf197555c2e9c9363a7fff59ae84f28169998e2",
    "skills/android-master/scripts/keep_radius_pb2.py": "37f0f038d7870c71b8d3cdd5b9b9361d79bde265e2754e3ffd511f53107a2e1a",
}


class ManifestAndArtifactIntegrityTests(unittest.TestCase):
    def test_audit_rules_json_matches_script_catalog_strictly(self):
        manifest = json.loads((SKILL_DIR / "scripts" / "audit_rules.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schemaVersion"], android_audit.AUDIT_SCHEMA_VERSION)
        rules_list = manifest["rules"]
        ids_list = [r["id"] for r in rules_list]
        cat_ids_list = [r.rule_id for r in android_audit.RULE_CATALOG]
        # Catch duplicate IDs (N03)
        self.assertEqual(len(ids_list), len(set(ids_list)))
        self.assertEqual(len(cat_ids_list), len(set(cat_ids_list)))
        self.assertEqual(set(ids_list), set(cat_ids_list))

        manifest_ids = {r["id"]: r for r in rules_list}
        for meta in android_audit.RULE_CATALOG:
            entry = manifest_ids[meta.rule_id]
            self.assertEqual(tuple(entry["severities"]), meta.severities, meta.rule_id)
            self.assertEqual(entry["confidence"], meta.confidence, meta.rule_id)
            self.assertEqual(entry["scope"], meta.scope, meta.rule_id)
            self.assertEqual(bool(entry.get("optIn", False)), meta.opt_in, meta.rule_id)

    def test_bundled_apache_files_match_exact_upstream_sha256_and_notice(self):
        notice = (PLUGIN_ROOT / "NOTICE.md").read_text(encoding="utf-8")
        upstream = (PLUGIN_ROOT / "UPSTREAM-SOURCES.md").read_text(encoding="utf-8")
        for rel, expected_digest in EXPECTED_APACHE_SHA256.items():
            p = PLUGIN_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing Apache-2.0 artifact: {rel}")
            actual = hashlib.sha256(p.read_bytes()).hexdigest().lower()
            self.assertEqual(actual, expected_digest, f"SHA-256 mismatch for {rel}")
            self.assertIn(expected_digest, notice, f"Digest missing from NOTICE.md: {rel}")
            self.assertIn(expected_digest, upstream, f"Digest missing from UPSTREAM-SOURCES.md: {rel}")

    def test_routing_fixtures_and_canonical_skill_reach_schema(self):
        evals = json.loads((SKILL_DIR / "assets" / "routing-evals.json").read_text(encoding="utf-8"))
        cases = evals["cases"]
        ids = [c.get("id") for c in cases]
        self.assertTrue(all(ids))
        self.assertEqual(len(ids), len(set(ids)), "Duplicate fixture IDs")
        self.assertGreaterEqual(len(cases), 10)
        self.assertTrue(any(c["expectSkillActive"] for c in cases))
        self.assertTrue(any(not c["expectSkillActive"] for c in cases))
        required = {p.relative_to(SKILL_DIR).as_posix() for p in (SKILL_DIR / "references").glob("*.md")}
        covered = {r for c in cases if c["expectSkillActive"] for r in c["expectReferences"]}
        self.assertEqual(required, covered)
        offline = next(c for c in cases if c["id"] == "android-gravitas-agentic-feature")
        self.assertIn("references/08-offline-sync-and-delivery.md", offline["expectReferences"])
        for c in cases:
            for ref in c["expectReferences"] + c.get("expectNotLoaded", []):
                self.assertTrue((SKILL_DIR / ref).is_file(), f"Missing ref: {ref}")

        converted = export_skill_reach.convert_to_skill_reach_records(evals)
        self.assertEqual(len(converted), len(cases))
        for orig, rec in zip(cases, converted):
            self.assertEqual(set(rec.keys()), {"query_id", "text", "kind", "expected_skill"})
            self.assertEqual(rec["query_id"], orig["id"])
            self.assertEqual(rec["text"], orig["prompt"])
            self.assertIn(rec["kind"], {"implicit", "neighbor_negative", "out_of_scope"})
            self.assertEqual(rec["expected_skill"], "android-master" if orig["expectSkillActive"] else None)
            self.assertEqual(rec["kind"] == "out_of_scope", rec["expected_skill"] is None)
            self.assertFalse(set(orig["expectReferences"]) & set(orig.get("expectNotLoaded", [])))

    def test_source_pins_are_complete_sha1_commit_identifiers(self):
        provenance = (PLUGIN_ROOT / "UPSTREAM-SOURCES.md").read_text(encoding="utf-8")
        rows = [line for line in provenance.splitlines() if line.startswith("| `") and line.count("|") >= 5]
        self.assertEqual(len(rows), 13)
        for row in rows:
            upstream = urlsplit(row.split("|")[2].strip(" `"))
            self.assertEqual((upstream.scheme, upstream.netloc), ("https", "github.com"))
            source, commit = row.split("|")[1], row.split("|")[3].strip(" `")
            self.assertRegex(commit, r"^[0-9a-f]{40}$", source)

    def test_r8_report_guard_rejects_empty_and_accepts_valid_synthetic_report(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            empty_pb = root / "empty.pb"
            empty_pb.write_bytes(b"")
            self.assertEqual(r8_report_guard.run_guarded(empty_pb, root / "out1"), 2)

            empty_json = root / "empty.json"
            empty_json.write_text("{}", encoding="utf-8")
            self.assertEqual(r8_report_guard.run_guarded(empty_json, root / "out2"), 2)

            good_json = root / "good.json"
            sample = {
                "build_info": {"live_class_count": 10, "live_field_count": 5, "live_method_count": 20},
                "file_origin_table": [{"id": 1, "filename": "app/proguard-rules.pro", "provided_by_build_system": False}],
                "maven_coordinate_table": [],
                "type_reference_table": [{"id": 1, "java_descriptor": "Lcom/example/Foo;"}],
                "keep_constraints_table": [{"id": 1, "constraints": ["DONT_SHRINK"]}],
                "keep_rule_blast_radius_table": [
                    {
                        "id": 10,
                        "constraints_id": 1,
                        "origin": {"file_origin_id": 1, "line_number": 1},
                        "source": "-keep class com.example.Foo",
                        "blast_radius": {"class_blast_radius": [100]},
                    }
                ],
                "kept_class_info_table": [{"id": 100, "class_reference_id": 1, "kept_by": [10]}],
                "kept_field_info_table": [],
                "kept_method_info_table": [],
            }
            (root / "app").mkdir()
            (root / "app" / "proguard-rules.pro").write_text("-keep class com.example.Foo\n", encoding="utf-8")
            good_json.write_text(json.dumps(sample), encoding="utf-8")
            self.assertEqual(r8_report_guard.run_guarded(good_json, root / "out3", project_root=root), 0)
            self.assertTrue((root / "out3" / "analysis_result.txt").is_file())

    def test_skill_links_and_plugin_manifest_consistency(self):
        manifest = json.loads((PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "android-master")
        self.assertEqual(manifest["version"], "1.10.0")
        self.assertIsInstance(manifest["author"], dict)
        self.assertTrue((PLUGIN_ROOT / manifest["logo"]).is_file())
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        for m in re.finditer(r"\[[^\]]+\]\(\./([^)#\s]+)\)", skill_md):
            self.assertTrue((SKILL_DIR / m.group(1)).is_file(), f"Broken link in SKILL.md: {m.group(1)}")


if __name__ == "__main__":
    unittest.main()
