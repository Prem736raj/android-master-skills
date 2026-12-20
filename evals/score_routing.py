"""Compare a complete set of observed entrypoint and guide reads to a routing catalog."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

CATALOG = Path(__file__).resolve().parents[1] / "skills/android-master/assets/routing-evals.json"


def score(cases: list, records: list) -> dict:
    if not isinstance(records, list) or not records or not cases:
        raise ValueError("Expected a nonempty catalog and observed trace array")
    expected = {case["id"]: case for case in cases}
    if len(expected) != len(cases):
        raise ValueError("Duplicate catalog ID")
    seen = set()
    mismatches = []
    correct_entries = 0
    for record in records:
        case_id = record["id"]
        if case_id in seen or case_id not in expected:
            raise ValueError("Duplicate or unknown trial ID")
        seen.add(case_id)
        case = expected[case_id]
        reads = record["reads"]
        if not isinstance(reads, list) or not all(
            isinstance(key, str) and (key == "SKILL.md" or (key.isascii() and key.isdigit() and len(key) == 2))
            for key in reads
        ):
            raise ValueError("Expected a list of SKILL.md or two-digit guide IDs")
        opened = set(reads)
        active = bool(opened)
        entry_match = active == case["expectSkillActive"] and (not active or "SKILL.md" in opened)
        correct_entries += int(entry_match)
        required = {Path(path).name[:2] for path in case["expectReferences"]}
        avoid = {Path(path).name[:2] for path in case.get("expectNotLoaded", [])}
        if not entry_match or required - opened or avoid & opened:
            mismatches.append({"id": case_id, "entryMatch": entry_match,
                               "missing": sorted(required - opened), "avoidRead": sorted(avoid & opened)})
    if seen != set(expected):
        raise ValueError("Missing trial IDs. Do not count missing traces as abstentions.")
    return {"cases": len(seen), "entryMatches": correct_entries,
            "fullMatches": len(seen) - len(mismatches), "mismatches": mismatches}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", type=Path)
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    args = parser.parse_args()
    try:
        cases = json.loads(args.catalog.read_text(encoding="utf-8"))["cases"]
        records = json.loads(args.traces.read_text(encoding="utf-8"))
        print(json.dumps(score(cases, records), indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Invalid routing evidence: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
