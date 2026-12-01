"""Prepare an isolated Android evaluation; never scores builds or visual quality."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

EVALS = Path(__file__).resolve().parents[3] / "evals"
PLUGIN = EVALS.parent
WRAPPER_FILES = ("gradlew", "gradlew.bat", "gradle/wrapper/gradle-wrapper.jar")


def prepare(case: str, destination: Path, bootstrap: Path) -> Path:
    catalog = json.loads((EVALS / "cases.json").read_text(encoding="utf-8"))
    matches = [item for item in catalog["cases"] if item["id"] == case]
    if len(matches) != 1:
        raise ValueError(f"Unknown case: {case}")
    destination = destination.resolve()
    bootstrap = bootstrap.resolve()
    if destination == PLUGIN or PLUGIN in destination.parents:
        raise ValueError("Evaluation workspaces must be outside the installed plugin")
    if destination.exists():
        raise ValueError("Destination must not exist; existing projects are never overwritten")
    for relative in WRAPPER_FILES:
        if not (bootstrap / relative).is_file():
            raise ValueError(f"Missing trusted Gradle wrapper input: {relative}")
    inputs = {}
    for source_root in (EVALS / "common", EVALS / "cases" / case):
        for source in source_root.rglob("*"):
            if source.is_symlink():
                raise ValueError(f"Symlink in fixture: {source}")
            if source.is_file():
                relative = source.relative_to(source_root).as_posix()
                if relative in inputs:
                    raise ValueError(f"Duplicate fixture destination: {relative}")
                inputs[relative] = source
    # No shell, SDK installation, downloads or Gradle execution in this helper.
    destination.mkdir(parents=True)
    for relative, source in inputs.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for relative in WRAPPER_FILES:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bootstrap / relative, target)
    evidence = {
        "case": case,
        "seedSha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in inputs.items()},
        "wrapperSha256": {name: hashlib.sha256((destination / name).read_bytes()).hexdigest() for name in WRAPPER_FILES},
        "dimensions": {name: {"status": "not_run", "evidence": []} for name in
                       ("compilation", "behavior", "visual_review", "reference_loading")},
        "note": "Manual evidence worksheet, not a machine-issued grade. Preparation proves no app behavior.",
    }
    (destination / "evaluation-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--bootstrap", required=True, type=Path, help="Trusted project supplying only Gradle wrapper executable files")
    args = parser.parse_args(argv)
    try:
        print(prepare(args.case, args.destination, args.bootstrap))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Preparation failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
