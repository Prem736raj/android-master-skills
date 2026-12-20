"""Portable section extraction, including mixed punctuation and fenced examples."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/android-master"
sys.path.insert(0, str(SKILL / "scripts"))
import read_section


GUIDE = """# Title
Introduction.
## Release
Keep this.
### Release notes
Include café → 你好.
~~~shell
## Not a heading
~~~~
### Review
Another child.
## Last
Stop here.
"""


class ReadSectionTests(unittest.TestCase):
    def test_exact_match_wins_and_includes_children(self):
        section = read_section.select(GUIDE, "release")
        self.assertEqual(section, GUIDE[GUIDE.index("## Release"):GUIDE.index("## Last")].rstrip())
        self.assertEqual(read_section.select(GUIDE, "LAST"), "## Last\nStop here.")

    def test_unique_substring_stops_at_sibling_and_ignores_fenced_headings(self):
        for marker in ("~", "`"):
            guide = GUIDE.replace("~", marker)
            self.assertEqual(read_section.select(guide, None),
                             "## Release\n### Release notes\n### Review\n## Last")
            self.assertEqual(read_section.select(guide, " NOTES "),
                             guide[guide.index("### Release notes"):guide.index("### Review")].rstrip())

    def test_no_accidental_full_dump(self):
        for selector in ("Title", "Re", "", "  ", "nowhere"):
            with self.subTest(selector=selector), self.assertRaises(ValueError):
                read_section.select(GUIDE, selector)
        with self.assertRaises(ValueError):
            read_section.select(GUIDE + "## Last\n", "Last")

    def test_guide_numbers_only_and_no_redirects(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            refs = base / "references"
            refs.mkdir()
            outside = base / "01-external.md"
            outside.write_text("private", encoding="utf-8")
            with patch.object(read_section, "REFERENCES", refs):
                for selector in ("../01", "1", "٠١", "*", "01"):
                    with self.subTest(selector=selector), self.assertRaises(ValueError):
                        read_section.read_reference(selector)
                for name in ("02-first.md", "02-second.md"):
                    (refs / name).touch()
                with self.assertRaises(ValueError):
                    read_section.read_reference("02")
                try:
                    (refs / "01-redirection.md").symlink_to(outside)
                except OSError:  # Windows accounts without symlink privileges
                    return
                with self.assertRaises(ValueError):
                    read_section.read_reference("01")

    def test_copied_install_from_an_unrelated_directory_with_ascii_io(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            script = base / "installed skill/scripts/read_section.py"
            script.parent.mkdir(parents=True)
            shutil.copyfile(read_section.__file__, script)
            refs = script.parents[1] / "references"
            refs.mkdir()
            (refs / "01-guide.md").write_text(GUIDE, encoding="utf-8")

            def run(*args):
                return subprocess.run([sys.executable, str(script), "01", *args], cwd=base,
                                      env=dict(os.environ, PYTHONIOENCODING="ascii"), capture_output=True)

            listing = run("--list")
            self.assertEqual(listing.returncode, 0, listing.stderr)
            self.assertNotIn(b"Keep this", listing.stdout)
            section = run("--section", "notes")
            self.assertEqual(section.returncode, 0, section.stderr)
            self.assertIn("café → 你好", section.stdout.decode("utf-8"))
            for args in ((), ("--section", "re"), ("--list", "--section", "notes")):
                failed = run(*args)
                self.assertEqual(failed.returncode, 2)
                self.assertEqual(failed.stdout, b"")

    def test_each_installed_heading_is_selectable(self):
        for file in (SKILL / "references").glob("*.md"):
            guide = read_section.read_reference(file.name[:2])
            for heading in read_section.select(guide, None).splitlines():
                with self.subTest(guide=file.name, heading=heading):
                    excerpt = read_section.select(guide, heading.lstrip("# "))
                    self.assertEqual(excerpt.splitlines()[0], heading)
                    self.assertLess(len(excerpt), len(guide))


if __name__ == "__main__":
    unittest.main()
