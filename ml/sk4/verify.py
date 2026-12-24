"""Rehearse only public observations and fictional context choices, offline."""

import json
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.context_graph import DOC
from backend.app.services.context_rank import search


def main():
    cfg = Settings(
        _env_file=None, llm_provider="gemini", llm_model="offline", llm_api_key="offline"
    )
    results = json.loads((DOC / "results.json").read_bytes())
    record = []
    with TestClient(create_app(cfg)) as client:

        def post(path, body):
            return client.post("/recommendations/" + path, json=body).raise_for_status().json()

        for pair in results["pairs"]:
            for case in pair["cases"]:
                label = case["label"]
                match = post("context", dict(query=label))[0]
                assert match["key"] == case["key"]
                item = dict(role="activity", key=case["key"], name=label, confirmed=True)
                profile = dict(skills=pair["skills"], contexts=[item])
                out = post("skills", profile)
                assert out["encoded"] == pair["encoded"]
                rows = out["suggestions"][:5]
                assert [s["occupation"]["occupation_id"] for s in rows] == case["top"]
                assert [s["score"] for s in rows] == case["scores"]
                for r, fact in zip(rows, case["rows"], strict=True):
                    reasons = [k for k in r["reasons"] if k["node_kind"] == "DWA"]
                    assert [k["source_row"] for k in reasons] == (
                        [fact["source_row"]] if fact else []
                    )
                record.append([label, rows[0]["occupation"]["title"], rows[0]["context_points"]])
        base = post("skills", dict(skills=profile["skills"]))
        assert (
            post(
                "skills",
                dict(
                    skills=profile["skills"],
                    education=dict(field_of_study="Electrical Engineering"),
                    subjects=["Art"],
                    goals=["Healthcare"],
                ),
            )
            == base
        )
        bad = dict(item, name="unsupported label")
        bypass = post("skills", dict(skills=profile["skills"], contexts=[bad]))
        assert bypass["suggestions"] == base["suggestions"] and bad["name"] in bypass["excluded"]
        assert (
            client.post(
                "/recommendations/skills",
                json=dict(profile, contexts=[dict(item, confirmed=False)]),
            ).status_code
            == 422
        )
        knowledge = search("Computers and Electronics")[0]
        academic = dict(key=knowledge["key"], name=knowledge["name"], role="field", confirmed=True)
        profile.update(
            education=dict(field_of_study="Mechanical Engineering"), contexts=[item, academic]
        )
        out = post("skills", profile)
        assert out["encoded"] == base["encoded"] and out["candidates"] == 920
        code = out["suggestions"][0]["occupation"]["occupation_id"]
        body = dict(
            strategy="skills_joint",
            occupation_id=code,
            profile=profile,
            generation=out["generation"],
            adult_consent=True,
        )

        def transport(_, request):
            z = json.loads(json.loads(request.content)["contents"][0]["parts"][0]["text"])
            assert set(z) == {"career", "matches"} and "Mechanical Engineering" not in str(z)
            choices = []
            for key, focus in [("activity", "interest"), ("field", "preparation")]:
                v = next(r.copy() for r in z["matches"] if r["category"] == key)
                del v["category"]
                choices.append(dict(**v, focus=focus))
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        dict(
                            content=dict(
                                role="model", parts=[dict(text=json.dumps(dict(claims=choices)))]
                            ),
                            finishReason="STOP",
                        )
                    ]
                },
            )

        assert (
            client.post(
                "/recommendations/explain", json=dict(body, adult_consent=False)
            ).status_code
            == 403
        )
        with patch.object(httpx.HTTPTransport, "handle_request", transport):
            explanation = post("explain", body)
        assert post("skills", profile) == out
        claims = explanation["claims"]
        assert all(r["citation"]["occupation_id"] == code for r in claims)
        assert {"knowledge", "detailed", "preparation"} <= {r["citation"]["topic"] for r in claims}
        gap = dict(generation=out["generation"], profile=profile)
        compare = client.post(f"/careers/{code}/skill-gaps", json=gap).raise_for_status().json()
        goal = next(r["element_id"] for r in compare["technical"] if r["name"] == "Python")
        plan = (
            client.post(f"/careers/{code}/roadmap", json=dict(**gap, objective_ids=[goal]))
            .raise_for_status()
            .json()
        )
        assert plan["steps"]
        guide = client.get(f"/careers/{code}/context").raise_for_status().json()
        assert {"Task", "JobZone", "Knowledge"} <= {r["kind"] for r in guide["observations"]}
        (DOC / "workflow.json").write_text(
            json.dumps(
                dict(
                    first=record,
                    fictional=profile,
                    top=out["suggestions"][0],
                    claims=claims,
                    plan=plan,
                ),
                indent=2,
            )
            + "\n"
        )
        print(record, code, plan["status"])


if __name__ == "__main__":
    main()
