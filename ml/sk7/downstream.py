"""Offline public catalogue checks. No learned scores are supplied to production."""

import json

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from ml.sk7.data import DOC


def main():
    with TestClient(create_app(Settings(_env_file=None, llm_api_key=""))) as client:
        for row in json.loads((DOC / "walk.json").read_bytes())["records"]:
            code = row["code"]
            prefix = "/careers/" + code
            client.get(prefix).raise_for_status()
            stats = {}
            for topic in ["overview", "software", "skills", "knowledge", "detailed"]:
                z = (
                    client.post(prefix + "/evidence", json={"topic": topic})
                    .raise_for_status()
                    .json()
                )
                assert z["occupation_id"] == code and all(
                    p["occupation_id"] == code and p["references"] for p in z["passages"]
                )
                stats[topic] = len(z["passages"])
            gap = client.post(prefix + "/skill-gaps", json={}).raise_for_status().json()
            assert gap["occupation_id"] == code
            objectives = gap["technical"] + gap["comparisons"]
            matched = []
            for offset in range(0, len(objectives), 35):
                body = dict(
                    profile={},
                    generation=gap["generation"],
                    objective_ids=[o["element_id"] for o in objectives[offset : offset + 35]],
                )
                plan = client.post(prefix + "/roadmap", json=body).raise_for_status().json()
                matched.extend(o["skill"]["name"] for o in plan["objectives"] if o["resource_id"])
            print(
                code,
                stats,
                gap["status"],
                len(gap["technical"]),
                len(objectives),
                matched,
            )


if __name__ == "__main__":
    main()
