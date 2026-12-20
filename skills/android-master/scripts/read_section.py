"""List headings or read a single section of a bundled Android Master reference."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

REFERENCES = Path(__file__).resolve().parents[1] / "references"


def read_reference(number: str) -> str:
    if not re.fullmatch(r"[0-9]{2}", number):
        raise ValueError("Use a two-digit reference number such as 01.")
    files = list(REFERENCES.glob(f"{number}-*.md"))
    if len(files) != 1:
        raise ValueError(f"Expected exactly one bundled reference for {number}.")
    path = files[0]
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Expected a regular file in the installed references directory.")
    return path.read_text(encoding="utf-8")


def headings(lines: list[str]):
    """Index the guides' ATX headings, skipping fenced examples."""
    fence = ""
    for index, line in enumerate(lines):
        if fence:
            marker = line.strip()
            if len(marker) >= len(fence) and set(marker) == {fence[0]}:
                fence = ""
        elif opening := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = opening[1]
        elif match := re.match(r" {0,3}(#{1,6})[ \t]+(.+)", line):
            yield index, len(match[1]), match[2].strip()


def select(text: str, query: str | None) -> str:
    lines = text.splitlines(keepends=True)
    index = list(headings(lines))
    sections = [entry for entry in index if entry[1] > 1]
    if not sections:
        raise ValueError("No sections found in the selected guide.")
    if query is None:
        return "\n".join(lines[i].rstrip() for i, _, _ in sections)
    key = query.strip().casefold()
    matches = [s for s in sections if s[2].casefold() == key]
    if not matches:
        matches = [s for s in sections if key in s[2].casefold()]
    if not key or len(matches) != 1:
        raise ValueError("Choose one unambiguous heading from --list.")
    start, level, _ = matches[0]
    end = next((i for i, depth, _ in index if i > start and depth <= level), len(lines))
    return "".join(lines[start:end]).rstrip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("reference", help="two-digit guide number, e.g. 01")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="list available section headings")
    mode.add_argument("--section", help="case-insensitive heading text without # marks, exact or unique substring, including nested sections")
    args = parser.parse_args()
    try:
        result = select(read_reference(args.reference), args.section)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    sys.stdout.buffer.write((result + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
