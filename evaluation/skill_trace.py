"""CC-SK3 fictional local verification. No external requests."""

import json
from unittest.mock import patch

import httpx
import torch
from fastapi.testclient import TestClient
from safetensors.torch import load_file

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import bundle, features
from backend.tests.test_resumes import PDF, docx, pdf, send
from ml.sk3.model import standardize
from ml.skills.data import DOC, REL, WORK

LINES = [
    "Education",
    "B.Tech Computer Science",
    "Skills: Programming, Python, PostgreSQL, Git, Django, Docker",
    "No experience with Excel",
    "Projects",
    "Campus library search",
]


@torch.no_grad()
def main():
    cfg = Settings(
        _env_file=None, llm_provider="gemini", llm_model="offline", llm_api_key="offline"
    )
    with TestClient(create_app(cfg)) as c:

        def post(url, body):
            return c.post(url, json=body).raise_for_status().json()

        def rank(skills):
            return post("/recommendations/skills", {"skills": skills})

        assert not rank([])["suggestions"]
        review = send(c, docx(LINES)).raise_for_status().json()
        assert review == send(c, pdf(LINES), PDF).raise_for_status().json()
        skills = [
            dict(
                name=m["candidates"][0]["name"],
                canonical_element_id=m["canonical_element_id"],
                possession="has_skill",
                source="resume_self_reported",
            )
            for item in review["skills"]
            if (m := item["mapping"])["status"] == "exact"
        ]
        assert len(skills) == 6 and not rank([])["suggestions"]
        result = rank(skills)
        assert result == rank(
            [dict(name=s["name"], possession="has_skill") for s in reversed(skills)]
        )
        model, d, _ = bundle(result["generation"])

        def calc(rows):
            trace = {}
            found, _ = features(StudentProfile(skills=rows), d["nodes"])
            x = torch.tensor([list(found)])
            scores = model(x, trace)[0]
            fused = torch.cat((trace["gcn"], trace["gmf"]), dim=2)
            torch.testing.assert_close(
                model.neural.head(fused)[0, :, 0], trace["neural"][0], rtol=1e-5, atol=1e-5
            )
            torch.testing.assert_close(standardize(trace["neural"])[0] + trace["bonus"][0], scores)
            torch.testing.assert_close(trace["weights"].sum(-1), torch.ones_like(scores)[None])
            order = scores.argsort(descending=True, stable=True)[:8]
            items = rank(rows)["suggestions"]
            assert [(d["codes"][i], scores[i].item()) for i in order] == [
                (row["occupation"]["occupation_id"], row["score"]) for row in items
            ]
            return (
                trace,
                x,
                [
                    (row["occupation"]["occupation_id"], row["occupation"]["title"], row["score"])
                    for row in items
                ],
            )

        t, x, ranking = calc(skills)
        alt = [dict(name="Writing", possession="has_skill")]
        other, _, second = calc(alt)
        diff = {
            k: (t[k] - other[k]).abs().max().item()
            for k in ("student", "aggregate", "weights", "gmf", "gcn")
        }
        assert min(diff.values()) > 0
        print(ranking, second[0], diff, flush=True)
        code = ranking[0][0]
        j = d["codes"].index(code)
        body = dict(
            profile=dict(skills=skills),
            strategy="skills_joint",
            occupation_id=code,
            generation=result["generation"],
            adult_consent=True,
        )

        def transport(_, request):
            context = json.loads(json.loads(request.content)["contents"][0]["parts"][0]["text"])
            print(context, flush=True)
            assert set(context) == {"career", "matches"}
            option = next(
                m.copy()
                for m in context["matches"]
                if m["quote"] in [s["name"] for s in skills if s["name"] != "Programming"]
            )
            assert option.pop("category") == "skills"
            option["focus"] = "preparation"
            part = {"text": json.dumps({"claims": [option]})}
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"finishReason": "STOP", "content": {"role": "model", "parts": [part]}}
                    ]
                },
            )

        with patch.object(httpx.HTTPTransport, "handle_request", transport):
            explanation = post("/recommendations/explain", body)
        assert all(row["citation"]["occupation_id"] == code for row in explanation["claims"])
        assert result == rank(skills)
        params = dict(profile=body["profile"], generation=body["generation"])
        gaps = post(f"/careers/{code}/skill-gaps", params)
        assert not gaps["learning_need_ids"]
        for item in gaps["comparisons"]:
            if item["status"] == "unknown":
                plan = post(
                    f"/careers/{code}/roadmap", dict(**params, objective_ids=[item["element_id"]])
                )
                if plan["steps"]:
                    break
        assert plan["steps"]
        ix = x[0] + len(d["codes"])

        def vec(v):
            return v.tolist()

        model = model.neural
        record = dict(
            evidence=t["evidence"][0, j].tolist(),
            bonus=t["bonus"][0, j].item(),
            standardized=standardize(t["neural"])[0, j].item(),
            fictional=LINES,
            confirmed=skills,
            ids=[d["nodes"][i]["uid"] for i in x[0]],
            initial=vec(load_file(WORK / "initial.safetensors")["initial"][ix]),
            transe=vec(model.entity[ix]),
            relations=REL,
            pooling=vec(t["pool"][0]),
            student=vec(t["student"][0]),
            occupation=code,
            root=vec(model.entity[j]),
            means=vec(model.means[j]),
            messages=vec(t["messages"][j]),
            attention=vec(t["weights"][0, j]),
            aggregate=vec(t["aggregate"][0, j]),
            factor=vec(model.factor[j]),
            fused=vec(torch.cat([t[k][0, j] for k in ("gcn", "gmf")])),
            graph_score=t["graph_score"][0, j].item(),
            gmf_score=t["gmf_score"][0, j].item(),
            ranking=ranking,
            writing=second,
            max_change=diff,
            offline_selection=explanation["claims"],
            comparison_counts={
                status: sum(k["status"] == status for k in gaps["comparisons"])
                for status in ("unknown", "has_skill", "does_not_have_skill")
            },
            roadmap=plan,
        )
        (DOC / "sk3" / "trace.json").write_text(json.dumps(record, indent=2) + "\n")
        print(code, record["comparison_counts"], plan["status"])


if __name__ == "__main__":
    main()
