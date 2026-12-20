import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
from score_routing import score


class ScoreRoutingTests(unittest.TestCase):
    cases = [
        dict(id="fix", expectSkillActive=True, expectReferences=["references/01-ui.md"],
             expectNotLoaded=["references/07-work.md"]),
        dict(id="skip", expectSkillActive=False, expectReferences=[]),
    ]

    def test_distinguishes_discovery_from_complete_reads(self):
        records = [dict(id="fix", reads=["SKILL.md", "01", "01"]), dict(id="skip", reads=[])]
        self.assertEqual(score(self.cases, records)["fullMatches"], 2)
        records[0]["reads"] = ["SKILL.md", "07"]
        result = score(self.cases, records)
        self.assertEqual(result["entryMatches"], 2)
        self.assertEqual(result["fullMatches"], 1)
        self.assertEqual(result["mismatches"][0]["missing"], ["01"])
        self.assertEqual(result["mismatches"][0]["avoidRead"], ["07"])
        records[1]["reads"] = ["08"]
        self.assertEqual(score(self.cases, records)["entryMatches"], 1)

    def test_absent_duplicate_unknown_and_invalid_records_are_not_skips(self):
        first = dict(id="fix", reads=["SKILL.md", "01"])
        for records in ([first], [first, first], [first, dict(id="other", reads=[])],
                        [first, dict(id="skip", reads=None)], [first, dict(id="skip", reads=["bad"])]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                score(self.cases, records)
