#!/usr/bin/env python3
"""Validation wrapper around unmodified upstream Apache-2.0 R8 scripts (M19 & M20).

Rejects empty inputs, invalid report schemas, and unresolved score/blast-radius
references (NO_DATA -> exit 2) BEFORE delegating to analyze.py.
Also clarifies that in_app_files is a relative-path heuristic (never edit dependency caches).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import analyze  # noqa: E402
import convert_pb_to_json  # noqa: E402
from google.protobuf import json_format  # noqa: E402
import keep_radius_pb2  # noqa: E402


def validate_r8_json(json_path: Path, project_root: Path | None = None) -> tuple[bool, str, dict]:
    try:
        if not json_path.is_file() or json_path.stat().st_size == 0:
            return False, "NO_DATA: empty or missing R8 JSON file", {}
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return False, f"NO_DATA: unreadable/invalid JSON ({exc})", {}
    if not isinstance(data, dict):
        return False, "NO_DATA: root JSON is not an object", {}

    bi = data.get("build_info")
    if not isinstance(bi, dict):
        return False, "NO_DATA: missing build_info metadata", {}

    # Use the shipped protobuf schema, not a second handwritten report parser.
    # Null tables are rejected rather than silently interpreted as omitted coverage.
    table_names = [field.name for field in keep_radius_pb2.BlastRadiusContainer.DESCRIPTOR.fields if field.is_repeated]
    for name in table_names:
        if name in data and (not isinstance(data[name], list) or any(not isinstance(item, dict) for item in data[name])):
            return False, f"NO_DATA: {name} must be an array of objects", {}
    try:
        message = json_format.ParseDict(data, keep_radius_pb2.BlastRadiusContainer())
        data = json_format.MessageToDict(message, preserving_proto_field_name=True, always_print_fields_with_no_presence=True)
    except (json_format.ParseError, ValueError, TypeError, RecursionError) as exc:
        return False, f"NO_DATA: invalid R8 report schema ({exc})", {}
    bi = data["build_info"]
    if any(value < 0 for value in bi.values()):
        return False, "NO_DATA: negative build_info count", {}
    live = sum(bi.get(k, 0) for k in ("live_class_count", "live_field_count", "live_method_count"))
    kept_tables = ("kept_class_info_table", "kept_field_info_table", "kept_method_info_table")
    tot_items = sum(len(data[tbl]) for tbl in kept_tables)
    if live <= 0 and tot_items <= 0:
        return False, "NO_DATA: report contains zero live/kept items (empty R8 report)", {}
    if live > 0 and tot_items > live:
        return False, "NO_DATA: kept item count exceeds live item count", {}

    ids: dict[str, set[int]] = {}
    for name in table_names:
        values = [item["id"] for item in data[name]]
        if len(values) != len(set(values)):
            return False, f"NO_DATA: duplicate id in {name}", {}
        ids[name] = set(values)
    r_ids = ids["keep_rule_blast_radius_table"]
    for rule in data["keep_rule_blast_radius_table"]:
        if rule["constraints_id"] not in ids["keep_constraints_table"]:
            return False, "NO_DATA: unknown constraints_id referenced", {}
        blast = rule.get("blast_radius", {})
        for field, table in zip(("class_blast_radius", "field_blast_radius", "method_blast_radius"), kept_tables):
            if any(ref not in ids[table] for ref in blast.get(field, [])):
                return False, f"NO_DATA: unknown {field} item referenced", {}
        if any(ref not in r_ids for ref in blast.get("subsumed_by", [])):
            return False, "NO_DATA: unknown subsumed_by rule referenced", {}
    for table in kept_tables:
        for item in data[table]:
            if any(ref not in r_ids for ref in item["kept_by"]):
                return False, "NO_DATA: unknown keep rule id referenced", {}
    for item in data["kept_class_info_table"]:
        if item["class_reference_id"] not in ids["type_reference_table"]:
            return False, "NO_DATA: unknown class_reference_id referenced", {}

    file_origins = {
        f["id"]: f for f in data["file_origin_table"]
    }
    verified_project_sources: list[str] = []
    if project_root and project_root.is_dir():
        root_res = project_root.resolve(strict=True)
        for r in data.get("keep_rule_blast_radius_table", []):
            origin = r.get("origin") if isinstance(r, dict) else None
            fo_id = origin.get("file_origin_id") if isinstance(origin, dict) else None
            fo = file_origins.get(fo_id, {})
            src = fo.get("filename") if isinstance(fo, dict) else None
            normalized = src.replace("\\", "/").lower() if isinstance(src, str) else ""
            if src and not fo.get("provided_by_build_system") and not fo.get("maven_coordinate") and not any(tok in normalized for tok in (".gradle/caches", ".m2/", "/intermediates/", "/transformed/")):
                cand = (root_res / src).resolve()
                try:
                    cand.relative_to(root_res)
                    if cand.is_file():
                        verified_project_sources.append(src)
                except ValueError:
                    pass
    return True, "OK", {"live": live, "tot_items": tot_items, "verified_project_sources": verified_project_sources, "validated_data": data}


def _run_guarded(input_path: Path, out_dir: Path, project_root: Path | None = None) -> int:
    if not input_path.is_file() or input_path.stat().st_size == 0:
        print(f"NO_DATA: missing or 0-byte input R8 artifact: {input_path}", file=sys.stderr)
        return 2

    out_dir.mkdir(parents=True, exist_ok=True)
    if input_path.suffix.lower() == ".pb":
        json_out = out_dir / "keepruleradius.json"
        ok = convert_pb_to_json.convert_pb_to_json(str(input_path), str(json_out))
        if not ok:
            print("NO_DATA: failed converting R8 protobuf to JSON.", file=sys.stderr)
            return 2
        json_path = json_out
    else:
        json_path = input_path

    valid, msg, info = validate_r8_json(json_path, project_root=project_root)
    if not valid:
        print(msg, file=sys.stderr)
        return 2

    # Analyze canonical field names and integer IDs; preserve the original input bytes.
    with tempfile.TemporaryDirectory(prefix="validated-r8-", dir=out_dir) as temp_dir:
        canonical = Path(temp_dir) / "report.json"
        canonical.write_text(json.dumps(info["validated_data"]), encoding="utf-8")
        analyze.analyze(str(canonical), output_dir=str(out_dir))
    print(f"Guarded R8 analysis complete (live={info['live']}, kept_items={info['tot_items']}, project_owned_sources={len(info['verified_project_sources'])}). Note: treat in_app_files heuristically; never edit dependency caches.")
    return 0


def run_guarded(input_path: Path, out_dir: Path, project_root: Path | None = None) -> int:
    try:
        if project_root is not None and not project_root.is_dir():
            print("NO_DATA: project root is not a directory", file=sys.stderr)
            return 2
        return _run_guarded(input_path, out_dir, project_root)
    except (OSError, ValueError, TypeError, KeyError, SystemExit) as exc:
        print(f"NO_DATA: report analysis could not complete ({exc})", file=sys.stderr)
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Validated wrapper around upstream Apache-2.0 R8 scripts.")
    parser.add_argument("input", type=Path, help="Input .pb or .json R8 report path")
    parser.add_argument("--out-dir", type=Path, required=True, help="Unique writable output directory")
    parser.add_argument("--project-root", type=Path, default=None, help="Target repo root for ownership validation")
    args = parser.parse_args()
    return run_guarded(args.input, args.out_dir, args.project_root)


if __name__ == "__main__":
    raise SystemExit(main())
