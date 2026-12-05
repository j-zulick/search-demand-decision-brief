import copy
import json
import unittest
from pathlib import Path

from demo import evaluate

BASE = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))


def run(change=None):
    data = copy.deepcopy(BASE)
    if change:
        change(data["candidates"])
    return {item["concept"]: item for item in evaluate(data)["concepts"]}


def phrase(concept, text):
    return next(p for p in concept["phrases"] if p["phrase"] == text)


class DecisionCases(unittest.TestCase):
    def test_duplicate_spelling_is_counted_once(self):
        wall = run()["Wall rack"]
        self.assertEqual([p["phrase"] for p in wall["phrases"]], ["apartment bike rack", "wall rack fitting"])
        self.assertEqual(len(phrase(wall, "apartment bike rack")["evidence"]), 1)

    def test_recorded_zero_stays_zero_and_alone_does_not_advance(self):
        self.assertEqual(phrase(run()["Wall rack"], "wall rack fitting")["volume"], 0)
        only_zero = run(lambda rows: rows.__delitem__(slice(0, 2)))["Wall rack"]
        self.assertEqual(only_zero["decision"], "hold")

    def test_foreign_market_evidence_never_advances(self):
        concepts = run(lambda rows: rows.append(dict(rows[3], volume=99999)))
        self.assertEqual(concepts["Floor rack"]["decision"], "hold")
        self.assertEqual(phrase(concepts["Floor rack"], "no drill bike rack")["evidence"], [])

    def test_same_date_disagreement_from_another_source_holds(self):
        concepts = run(lambda rows: rows.append(dict(rows[0], source="synthetic-us-b", volume=40)))
        self.assertEqual(concepts["Wall rack"]["reason"], "resolve_conflicting_dated_observations")

    def test_dated_us_evidence_reverses_the_floor_hold(self):
        new = {"concept": "Floor rack", "phrase": "apartment floor rack", "market": "US",
               "volume": 30, "source": "synthetic-us-a", "observed_on": "2026-12-04"}
        self.assertEqual(run(lambda rows: rows.append(new))["Floor rack"]["decision"], "advance_to_review")

    def test_invalid_rows_are_rejected(self):
        for bad in ({"volume": -1}, {"volume": "90"}, {"volume": True}, {"observed_on": "12/03/2026"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(lambda rows, bad=bad: rows[0].update(bad))


if __name__ == "__main__":
    unittest.main()
