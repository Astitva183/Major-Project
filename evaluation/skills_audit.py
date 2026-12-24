"""Fictional software checks on the installed frozen model. No evaluation data access."""

import argparse
import json
import logging

import torch
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import create_app
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import bundle, features
from backend.tests.test_resumes import PDF, docx, pdf, send
from ml.skills.data import DOC

LINES = [
    "B.Tech Computer Science",
    "Skills: Programming",
    "Projects",
    "Built a library API with Python, Django and PostgreSQL.",
    "Experience",
    "Packaged the library with Docker.",
    "No experience with Excel.",
    "Certifications",
    "Git fundamentals workshop",
]
PROFILES = {
    "software": "Programming|Python|Django|PostgreSQL|Docker|Git",
    "data": "Python|pandas|NumPy|SQL|Tableau|Mathematics",
    "mechanical": "AutoCAD|MATLAB|Mechanical Design|Mathematics|Science|Operations Analysis",
    "electrical": "LabVIEW|MATLAB|ngspice|Circuit Design|Science|Troubleshooting",
    "commerce": "Excel|QuickBooks|Power BI|Writing|Mathematics|Management of Financial Resources",
    "health": (
        "Active Listening|Social Perceptiveness|Service Orientation|"
        "Science|Speaking|Critical Thinking"
    ),
    "creative": "Photoshop|Adobe Illustrator|Writing|Active Listening|Fine Arts|Design",
    "short": "Writing",
    "ambiguous": "Java",
    "unsupported": "unlisted example 987",
    "empty": "",
    "conflict": "SQL",
}


@torch.no_grad()
def run(live=False):
    cfg = (
        get_settings()
        if live
        else Settings(_env_file=None, llm_api_key="", llm_provider="gemini", llm_model="offline")
    )
    if live and (
        cfg.llm_provider != "gemini"
        or cfg.llm_model != "gemini-3.1-flash-lite"
        or not cfg.llm_api_key.get_secret_value()
    ):
        raise ValueError("Expected authorized configuration unavailable")
    with TestClient(create_app(cfg)) as client:

        def post(path, body):
            return client.post(path, json=body).raise_for_status().json()

        def rank(rows):
            return post("/recommendations/skills", dict(skills=rows))

        review = send(client, docx(LINES)).raise_for_status().json()
        assert review == send(client, pdf(LINES), PDF).raise_for_status().json()
        rows = [
            dict(
                name=m["candidates"][0]["name"],
                possession="has_skill",
                source="resume_self_reported",
                canonical_element_id=m["canonical_element_id"],
            )
            for entry in review["skills"]
            if (m := entry["mapping"])["status"] == "exact"
        ]
        assert sorted(s["name"] for s in rows) == sorted(PROFILES["software"].split("|"))
        result = rank(rows)
        code = result["suggestions"][0]["occupation"]["occupation_id"]
        base = dict(generation=result["generation"], profile={"skills": rows})
        payload = dict(**base, strategy="skills_joint", occupation_id=code, adult_consent=True)
        if live:
            response = client.post("/recommendations/explain", json=payload)
            assert rank(rows) == result
            print("Live status", response.status_code, "rank unchanged")
            if response.status_code != 200:
                raise SystemExit(1)
            data = response.json()
            assert all(c["citation"]["occupation_id"] == code for c in data["claims"])
            print(
                "Verified citations",
                [
                    (c["citation"]["topic"], c["citation"]["evidence_id"])
                    for c in data["claims"]
                    if c["kind"] == "reason"
                ],
            )
            return
        assert client.post("/recommendations/explain", json=payload).status_code == 503
        assert rank(rows) == result
        assert (
            client.post(
                "/recommendations/explain", json=dict(payload, adult_consent=False)
            ).status_code
            == 403
        )
        model, mapping, checkpoint = bundle(result["generation"])
        record = {}
        for domain, names in PROFILES.items():
            claims = [dict(name=n, possession="has_skill") for n in names.split("|") if n]
            if domain == "conflict":
                claims.append(
                    dict(name="Structured query language SQL", possession="does_not_have_skill")
                )
            out = rank(claims)
            if domain == "software":
                assert out == result
            found, _ = features(StudentProfile(skills=claims), mapping["nodes"])
            case = record[domain] = dict(
                inputs=claims, encoded=out["encoded"], excluded=out["excluded"]
            )
            if not out["suggestions"]:
                assert domain in ("ambiguous", "unsupported", "empty", "conflict")
                continue
            trace = {}
            scores = model(torch.tensor([list(found)]), trace)[0]
            ids = scores.argsort(descending=True, stable=True)[:8]
            assert [(mapping["codes"][i], scores[i].item()) for i in ids] == [
                (s["occupation"]["occupation_id"], s["score"]) for s in out["suggestions"]
            ]
            if domain == "software":
                reference = trace
            case["max_absolute_change_from_software"] = {
                k: (trace[k] - reference[k]).abs().max().item()
                for k in ("student", "aggregate", "weights", "gmf", "gcn")
            }
            if domain != "software":
                assert min(case["max_absolute_change_from_software"].values()) > 0
            case["top"] = [[s["occupation"]["title"], s["score"]] for s in out["suggestions"]]
            print(domain, len(found), case["top"][0], case["excluded"])
        gap = post(f"/careers/{code}/skill-gaps", base)
        tools = [r for r in gap["technical"] if r["status"] == "has_skill"]
        assert not gap["learning_need_ids"] and tools
        py = next(t for t in tools if t["name"] == "Python")
        problem = next(t for t in gap["comparisons"] if t["name"] == "Complex Problem Solving")
        plan = post(
            f"/careers/{code}/roadmap",
            dict(**base, objective_ids=[py["element_id"], problem["element_id"]]),
        )
        assert plan["status"] == "ready" and all(
            o["basis"] == "student_choice" for o in plan["objectives"]
        )
        print([s["resource"]["id"] for s in plan["steps"]])
        (DOC / "sk3" / "workflow.json").write_text(
            json.dumps(
                dict(
                    checkpoint=checkpoint,
                    fictional=LINES,
                    review=review["skills"],
                    cases=record,
                    software_examples=tools,
                    combined_plan=plan,
                ),
                indent=2,
            )
            + "\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized-free-tier-once", action="store_true")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    run(args.authorized_free_tier_once)
