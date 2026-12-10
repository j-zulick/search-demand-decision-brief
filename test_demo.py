import json
import unittest
from pathlib import Path

from demo import evaluate


class DemoTest(unittest.TestCase):
    def test_original_cases_and_negative_control(self):
        data = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))
        result = evaluate(data)
        concepts = {item["concept"]: item for item in result["concepts"]}
        assert concepts["Tire storage"]["decision"] == "advance_to_review"
        assert concepts["Brake inspection"]["decision"] == "hold"
        assert concepts["Tire storage"]["phrases"][1]["volume"] == 0
        assert len(concepts["Tire storage"]["phrases"][0]["evidence"]) == 1
        assert concepts["Brake inspection"]["phrases"][1]["out_of_market_row_seen"]
        data["candidates"].append(dict(data["candidates"][0], volume=91))
        assert evaluate(data)["concepts"][1]["reason"] == "resolve_conflicting_dated_observations"
