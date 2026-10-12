"""Run only the reviewed fictional demo set against the real local HTTP endpoint.

Outputs are ignored by default. This is evidence capture, not a relevance metric
or an interface for recording real student profiles.
"""

import argparse
import json
import urllib.request
from pathlib import Path

from backend.app.repositories.occupation_facts import tokens

ROOT = Path(__file__).resolve().parents[1]


def check_reason(reason, detail, example, axis):
    field = reason["input_field"]
    values = example["profile"].get(field, [])
    if field == "skills":
        expected = "does_not_have_skill" if axis == "reported_absence_context" else "has_skill"
        assert any(
            v["name"] == reason["input_text"] and v["possession"] == expected for v in values
        )
        assert reason["source_field"] in {"essential_skills.name", "transferable_skills.name"}
    else:
        assert reason["input_text"] in values
    assert reason["occupation_id"] == detail["occupation_id"]
    parts = reason["source_field"].split(".")
    if len(parts) == 1:
        assert reason["fact_text"] == detail[parts[0]]
    else:
        matches = [
            row for row in detail[parts[0]] or [] if row["source_row"] == reason["source_row"]
        ]
        assert len(matches) == 1
        row = matches[0]
        assert reason["fact_text"] == row[parts[1]]
        for key in ["source_file", "element_id", "date", "scale_id", "value"]:
            assert reason[key] == row[key]
    assert set(reason["matched_tokens"]) <= tokens(reason["fact_text"])
    assert (
        reason["contribution"] == 0
        if axis == "reported_absence_context"
        else reason["contribution"] > 0
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".dist/demo-review.json")
    args = parser.parse_args()
    fixture = json.loads(
        (ROOT / "evaluation/fixtures/professor_profiles.json").read_text(encoding="utf-8")
    )
    results, details, checks = [], {}, 0
    for example in fixture["profiles"]:
        request = urllib.request.Request(
            "http://127.0.0.1:8000/recommendations/preview",
            data=json.dumps(example["profile"]).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.load(response)
        results.append({**example, "response": body})
        print(example["id"], body["status"], body["matched_occupation_count"])
        for item in body["suggestions"]:
            code = item["occupation"]["occupation_id"]
            print(" ", code, item["occupation"]["title"])
            if code not in details:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:8000/careers/{code}", timeout=30
                ) as response:
                    details[code] = json.load(response)["career"]
            for axis in ["interest_alignment", "existing_preparation", "reported_absence_context"]:
                for reason in item[axis]:
                    check_reason(reason, details[code], example, axis)
                    checks += 1
                if axis != "reported_absence_context":
                    assert (
                        sum(r["contribution"] for r in item[axis]) == item["ranking_factors"][axis]
                    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Checked {checks} actual reasons against live occupation details and fictional inputs.")


if __name__ == "__main__":
    main()
