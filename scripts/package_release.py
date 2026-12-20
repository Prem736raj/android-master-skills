"""Validate and package full-plugin/standalone artifacts; stdlib, no app-quality grade."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", ".gradle", ".kotlin", ".agents", ".codex", ".aws"}
VENDOR = {
    "LICENSE.txt": "58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd",
    "scripts/analyze.py": "59b55ac94cc1509e244792edeef26111b048d130eb74b6eb4f14ad5f1f30473b",
    "scripts/convert_pb_to_json.py": "06397052c96d80cc0ffd7077faf197555c2e9c9363a7fff59ae84f28169998e2",
    "scripts/keep_radius_pb2.py": "37f0f038d7870c71b8d3cdd5b9b9361d79bde265e2754e3ffd511f53107a2e1a",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def files(root: Path) -> list[Path]:
    result = []
    for directory, dirs, names in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name not in SKIP)
        for name in dirs + names:
            if (Path(directory) / name).is_symlink():
                raise ValueError(f"Symlink is not a release input: {Path(directory) / name}")
        for name in sorted(names):
            if name.lower() in {"local.properties", "google-services.json", "key.properties", ".env"}:
                continue
            if name not in SKIP and not name.lower().endswith((".pyc", ".pyo", ".tmp", ".bak", ".jks", ".keystore", ".apk", ".aab")):
                result.append(Path(directory) / name)
    return sorted(result)


def validate_tree(root: Path) -> None:
    root = root.resolve()
    for path in files(root):
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 10))
        if path.suffix == ".md":
            for link in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link) or link.startswith("#"):
                    continue
                target = (path.parent / unquote(link.split("#", 1)[0])).resolve()
                if not target.is_relative_to(root) or not target.exists():
                    raise ValueError(f"Missing or external local reference: {path.relative_to(root)} -> {link}")


def validate(root: Path) -> dict:
    skill = root / "skills/android-master"
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"]):
        raise ValueError("Expected a numeric release version")
    for name, expected in VENDOR.items():
        if digest((skill / name).read_bytes()) != expected:
            raise ValueError(f"Upstream artifact bytes changed: {name}")
    for required in ("SKILL.md", "NOTICE.md", "assets/routing-evals.json", "assets/evals/cases.json",
                     "scripts/android_doctor.py", "scripts/read_section.py", "scripts/r8_report_guard.py"):
        if not (skill / required).is_file():
            raise ValueError(f"Incomplete standalone skill: {required}")
    validate_tree(root)
    validate_tree(skill)  # Consumer copy must not depend on parent repository files.
    return manifest


def build(root: Path, output: Path) -> dict:
    root, output = root.resolve(), output.resolve()
    if output.is_relative_to(root):
        raise ValueError("Release output must be outside the source/plugin folder")
    manifest = validate(root)
    if output.exists():
        raise ValueError("Release output must not exist; artifacts are never silently overwritten")
    output.mkdir(parents=True)
    version = manifest["version"]
    report = {"version": version, "scope": "Structure, portable references and artifact integrity; not app/model quality", "artifacts": {}}
    for kind, base in (("plugin", root), ("standalone", root / "skills/android-master")):
        archive = output / f"android-master-v{version}-{kind}.zip"
        members = files(base)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as package:
            for path in members:
                info = zipfile.ZipInfo("android-master/" + path.relative_to(base).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                package.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        checksum = digest(archive.read_bytes())
        archive.with_suffix(".zip.sha256").write_text(f"{checksum}  {archive.name}\n", encoding="utf-8")
        report["artifacts"][kind] = {"file": archive.name, "sha256": checksum, "files": len(members), "bytes": archive.stat().st_size}
    (output / "release-manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = {"version": validate(ROOT)["version"], "structure": "PASS"} if args.check else build(ROOT, args.output)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        print(f"Release validation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
