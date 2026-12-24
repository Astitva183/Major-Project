"""Prepared-machine software trace with a fictional DOCX and offline Gemini transport."""

import json
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app.core.config import PROJECT_ROOT, Settings
from backend.app.main import create_app
from backend.tests.test_resumes import docx, send
from ml.scibs.mapping import require


def check():
    settings = Settings(
        _env_file=None, llm_provider="gemini", llm_model="offline", llm_api_key="offline"
    )
    answers = json.loads((PROJECT_ROOT / "docs/executed_trace.json").read_bytes())["answers"]
    profile = {"interests": ["mathematics"]}
    with TestClient(create_app(settings)) as client:

        def ranking(fields, values):
            return (
                client.post("/recommendations/guidance", json=dict(profile=fields, answers=values))
                .raise_for_status()
                .json()
            )

        prior = ranking(profile, answers)
        reviewed = send(client, docx(["Skills: Programming"])).raise_for_status().json()
        mapping = reviewed["skills"][0]["mapping"]
        require(mapping["status"] == "exact" and mapping["input"] == "Programming")
        require(prior == ranking(profile, answers))
        confirmed = profile | {
            "skills": [
                dict(
                    name="Programming",
                    source="resume_self_reported",
                    canonical_element_id=mapping["canonical_element_id"],
                    possession="has_skill",
                )
            ]
        }
        combined = ranking(confirmed, answers)
        require(prior["suggestions"][0]["occupation"] != combined["suggestions"][0]["occupation"])
        for fields in (profile, confirmed):
            for values in (None, answers):
                result = ranking(fields, values)
                print(
                    result["method"],
                    "programming",
                    bool(fields.get("skills")),
                    result["candidates"],
                )
                for item in result["suggestions"][:3]:
                    print(
                        item["occupation"]["title"],
                        item["profile_points"],
                        item["profile_rank"],
                        item["rating"],
                        item["interest_rank"],
                        item["fusion_index"],
                    )
                    if values and fields == confirmed:
                        for r in item["reasons"]:
                            print(
                                r["node_name"],
                                r["source_file"],
                                r["source_row"],
                                r["value"],
                                r["match"],
                                r["similarity"],
                                r["contribution"],
                            )

        def transport(_, request):
            context = json.loads(json.loads(request.content)["contents"][0]["parts"][0]["text"])
            require(set(context) == {"career", "matches"})
            option = context["matches"][0].copy()
            category = option.pop("category")
            option["focus"] = (
                "interest" if category in ("interests", "preferred_activities") else "preparation"
            )
            part = {"text": json.dumps({"claims": [option]})}
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"finishReason": "STOP", "content": {"role": "model", "parts": [part]}}
                    ]
                },
            )

        for values in (None, answers):
            before = ranking(confirmed, values)
            title = before["suggestions"][0]["occupation"]
            body = dict(
                profile=confirmed,
                answers=values,
                occupation_id=title["occupation_id"],
                generation=before["generation"],
                strategy=before["strategy"],
                adult_consent=True,
            )
            with patch.object(httpx.HTTPTransport, "handle_request", transport):
                data = client.post("/recommendations/explain", json=body).raise_for_status().json()
            require(
                all(
                    c["citation"]["occupation_id"] == title["occupation_id"] for c in data["claims"]
                )
            )
            require(before == ranking(confirmed, values))
            print(before["strategy"], title["title"], "offline citation and parity passed")


if __name__ == "__main__":
    check()
