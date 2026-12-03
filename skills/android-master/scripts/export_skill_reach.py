#!/usr/bin/env python3
"""Export bundled routing cases into google/skill-reach JSONL query fixtures.

Usage (from scripts/ directory or anywhere):
  python export_skill_reach.py [--input custom-cases.json] [--output queries.jsonl]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def convert_to_skill_reach_records(evals_payload: dict) -> list[dict]:
    """Emit canonical google/skill-reach fields (`query_id`, `text`, `kind`, `expected_skill`)."""
    records: list[dict] = []
    if not isinstance(evals_payload, dict) or not isinstance(evals_payload.get("cases"), list) or not evals_payload["cases"]:
        raise ValueError("Expected an object containing a non-empty cases array")
    seen: set[str] = set()
    for case in evals_payload["cases"]:
        if not isinstance(case, dict) or type(case.get("expectSkillActive")) is not bool:
            raise ValueError("Each case requires a boolean expectSkillActive")
        for field in ("id", "prompt"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                raise ValueError(f"Each case requires a non-blank {field}")
        if case["id"] in seen:
            raise ValueError(f"Duplicate case id: {case['id']!r}")
        seen.add(case["id"])
        active = case["expectSkillActive"]
        # In Skill Reach, a null oracle requires OUT_OF_SCOPE even for a near-miss prompt.
        # neighbor_negative is meaningful only with an actual neighboring skill oracle.
        kind = (case.get("kind") or "implicit") if active else "out_of_scope"
        if active and kind not in {"implicit", "contextual"}:
            raise ValueError("Active android-master cases must be implicit or contextual")
        records.append(
            {
                "query_id": case["id"],
                "text": case["prompt"],
                "kind": kind,
                "expected_skill": "android-master" if active else None,
            }
        )
    return records


def main() -> int:
    default_in = Path(__file__).resolve().parents[1] / "assets" / "routing-evals.json"
    parser = argparse.ArgumentParser(description="Convert routing-evals.json to google/skill-reach query JSONL.")
    parser.add_argument("--input", type=Path, default=default_in, help="Path to routing-evals.json")
    parser.add_argument("--output", type=Path, default=None, help="Output JSONL file path (default: stdout)")
    args = parser.parse_args()

    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        lines = [json.dumps(r, ensure_ascii=False) for r in convert_to_skill_reach_records(payload)]
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Invalid routing fixtures: {exc}", file=sys.stderr)
        return 2
    out_text = "\n".join(lines) + "\n"
    try:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(out_text, encoding="utf-8")
        else:
            print(out_text, end="")
    except OSError as exc:
        print(f"Could not write routing queries: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
