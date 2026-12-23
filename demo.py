"""Deterministic, local replay for the documented fictional example."""

import argparse
import json
from datetime import date
from pathlib import Path


def evaluate(data):
    groups = {}
    for row in data["candidates"]:
        key = (row["concept"], row["phrase"].strip().casefold())
        if not key[1] or not key[0]:
            raise ValueError("Concept and phrase must be non-empty")
        if key[0] not in groups:
            groups[key[0]] = {}
        phrase = groups[key[0]].setdefault(key[1], {"observed": set(), "out_of_market": False})
        if row.get("market") != data["market"]:
            phrase["out_of_market"] = True
            continue
        volume = row.get("volume")
        if volume is None or not row.get("source") or not row.get("observed_on"):
            continue
        if type(volume) is not int or volume < 0:
            raise ValueError("Volume must be a non-negative integer")
        date.fromisoformat(row["observed_on"])
        phrase["observed"].add((row["observed_on"], row["source"], volume))

    output = []
    for concept, phrases in sorted(groups.items()):
        items = []
        for term, record in sorted(phrases.items()):
            evidence = sorted(record["observed"], reverse=True)
            latest = [result for result in evidence if result[0] == evidence[0][0]]
            volumes = {result[2] for result in latest}
            state = "conflict" if len(volumes) > 1 else "observed" if volumes else "unknown"
            items.append({
                "phrase": term, "state": state,
                "volume": next(iter(volumes)) if len(volumes) == 1 else None,
                "out_of_market_row_seen": record["out_of_market"],
                "evidence": latest,
            })
        if any(item["state"] == "conflict" for item in items):
            decision, reason = "hold", "resolve_conflicting_dated_observations"
        elif any((item["volume"] or 0) > 0 for item in items):
            decision, reason = "advance_to_review", "positive_market_observation"
        else:
            decision, reason = "hold", "supply_positive_dated_market_evidence"
        output.append({"concept": concept, "decision": decision, "reason": reason, "phrases": items})
    return {"audience": data["audience"], "market": data["market"], "concepts": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    options = parser.parse_args()
    try:
        data = json.loads(options.fixture.read_text(encoding="utf-8"))
        result = evaluate(data)
    except KeyError as error:
        parser.error(f"missing required field '{error.args[0]}'")
    except (AttributeError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
