"""Local readiness check by default. Requires explicit authorization for one request."""

import argparse
import json
from types import SimpleNamespace

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.explanations import ExplanationRequest
from backend.app.schemas.profiles import StudentProfile
from backend.app.services import explanations, gemini
from backend.app.services.evidence_corpus import occupation_passages
from backend.app.services.ranking.baseline import preview
from ml.prepare_dataset import sha256

FIXTURE = PROJECT_ROOT / "evaluation/fixtures/professor_profiles.json"
DIGEST = "46753b77f62ba12ab55888a5f03279cc368dedee7e269c14265bab6cc14c0aa3"


def reviewed_profile():
    data = FIXTURE.read_bytes()
    if sha256(data) != DIGEST:
        raise ValueError("Fixture changed")
    row = next(r for r in json.loads(data)["profiles"] if r["id"] == "visual_arts")
    return StudentProfile.model_validate(row["profile"])


def check(live):
    settings = get_settings()
    ready = (
        settings.llm_provider == "gemini"
        and bool(settings.llm_model.strip())
        and bool(settings.llm_api_key.get_secret_value().strip())
    )
    print("Configuration fields populated:", ready)
    if live and not ready:
        raise gemini.GenerationError("unavailable")
    state = SimpleNamespace(
        settings=settings,
        catalogue=CatalogueRepository(settings.catalogue_path),
        chroma_path=settings.chroma_path,
    )
    profile = reviewed_profile()
    result = preview(profile, state.catalogue)
    for suggestion in result.suggestions:
        request = ExplanationRequest(
            profile=profile,
            occupation_id=suggestion.occupation.occupation_id,
            strategy="lexical",
            generation=result.generation,
            adult_consent=live,
        )
        try:
            snapshot, _, matches, generation = explanations.evidence_for(request, state)
        except gemini.GenerationError as exc:
            if str(exc) != "insufficient":
                raise
            continue
        print("Local evidence:", request.occupation_id, len(matches), "matches", generation)
        if not live:
            print("Offline only. No provider request.")
            return
        response = explanations.explain(request, state)
        canonical = {p.evidence_id: p for p in occupation_passages(snapshot, request.occupation_id)}
        if (
            response.index_generation != generation
            or response.generation != snapshot.generation
            or response.occupation_id != request.occupation_id
            or not any(c.kind == "reason" for c in response.claims)
            or any(
                canonical[c.citation.evidence_id].model_dump()
                != c.citation.model_dump(exclude={"similarity"})
                for c in response.claims
            )
        ):
            raise gemini.GenerationError("invalid")
        print("Live structured selection and canonical citations verified:", len(response.claims))
        return
    raise gemini.GenerationError("insufficient")


def weighted_offline():
    """Prepared-machine regression. Simulate only the SDK transport, never Google."""
    from unittest.mock import patch

    import httpx
    from fastapi.testclient import TestClient

    from backend.app.core.config import Settings
    from backend.app.main import create_app
    from ml.scibs.mapping import require

    settings = Settings(
        _env_file=None, llm_provider="gemini", llm_model="offline", llm_api_key="offline"
    )
    app = create_app(settings)
    trace = json.loads((PROJECT_ROOT / "docs/executed_trace.json").read_bytes())
    answers = trace["answers"]
    profile = dict(interests=["writing", "mathematics", "biology", "teaching"])
    rank = "/recommendations/learned"
    explain = "/recommendations/explain"
    with TestClient(app) as client:

        def ranking(fields):
            return (
                client.post(rank, json=dict(profile=fields, answers=answers))
                .raise_for_status()
                .json()
            )

        before = ranking(profile)
        code = before["suggestions"][0]["occupation"]["occupation_id"]
        require(code == "17-2011.00" and before["strategy"] == "joint_kg_weighted")
        require(len(before["suggestions"]) == 48)
        generation = before["generation"]
        canonical = {
            p.evidence_id: p.model_dump(mode="json")
            for p in occupation_passages(app.state.catalogue.snapshot(), code)
        }
        # Changing reviewed skills affects comparison and planning, never the ranking.
        for status, source in [
            ("has_skill", "resume_self_reported"),
            ("does_not_have_skill", "self_reported"),
        ]:
            fields = profile | dict(skills=[dict(name="Writing", possession=status, source=source)])
            require(ranking(fields) == before)
            request = dict(profile=fields, generation=generation)
            gaps = (
                client.post(f"/careers/{code}/skill-gaps", json=request).raise_for_status().json()
            )
            writing = next(r for r in gaps["comparisons"] if r["name"] == "Writing")
            require(writing["status"] == status and writing["basis"] == "self_reported")
            plan = client.post(f"/careers/{code}/roadmap", json=request).raise_for_status().json()
            needs = [r["skill"]["element_id"] for r in plan["objectives"]]
            require(
                needs == gaps["learning_need_ids"] == ([] if status == "has_skill" else ["2.A.1.c"])
            )

        body = dict(
            profile=profile,
            answers=answers,
            occupation_id=code,
            generation=generation,
            strategy=before["strategy"],
            adult_consent=True,
        )
        calls = []

        def transport(_, request):
            payload = json.loads(request.content)
            context = json.loads(payload["contents"][0]["parts"][0]["text"])
            calls.append(context)
            selection = context["matches"][0].copy()
            selection.pop("category")
            selection["focus"] = "interest"
            if len(calls) == 2:
                selection["citation"] = "unverified"
            part = {"text": json.dumps({"claims": [selection]})}
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"finishReason": "STOP", "content": {"role": "model", "parts": [part]}}
                    ]
                },
            )

        with patch.object(httpx.HTTPTransport, "handle_request", transport):
            require(client.post(explain, json=body | {"adult_consent": False}).status_code == 403)
            require(not calls)
            response = client.post(explain, json=body).raise_for_status()
            require(response.headers["cache-control"] == "no-store" and len(calls) == 1)
            data = response.json()
            require(
                set(calls[0]) == {"career", "matches"}
                and calls[0]["career"] == "Aerospace Engineers"
            )
            for option in calls[0]["matches"]:
                require(set(option) == {"category", "reason_id", "quote", "citation"})
                require(
                    option["category"] == "interests"
                    and option["quote"] in ("Science", "Mathematics")
                )
                require(option["quote"] in canonical[option["citation"]]["excerpt"].split("; "))
            require(data["occupation_id"] == code and data["claims"][0]["kind"] == "reason")
            for claim in data["claims"]:
                citation = claim["citation"].copy()
                citation.pop("similarity")
                require(citation == canonical[citation["evidence_id"]])
            require(ranking(profile) == before)
            bad = client.post(explain, json=body)
            require(bad.status_code == 502 and bad.json()["detail"]["code"] == "invalid")
            require(len(calls) == 2 and ranking(profile) == before)
        # Only the fixed fictional case is exported for the offline Chrome check.
        return {"request": body, "response": data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--approved-adult-test-and-cost", action="store_true")
    parser.add_argument("--weighted-offline", action="store_true")
    args = parser.parse_args()
    if args.weighted_offline:
        if args.live or args.approved_adult_test_and_cost:
            parser.error("Weighted offline verification cannot use live flags")
        print(json.dumps(weighted_offline(), allow_nan=False))
        return
    if args.live != args.approved_adult_test_and_cost:
        parser.error("Live mode requires explicit test and cost approval")
    try:
        check(args.live)
    except gemini.GenerationError as exc:
        parser.error(f"Explanation check failed ({exc})")
    except Exception:
        parser.error("Check reviewed fixture, local indexes and provider configuration")


if __name__ == "__main__":
    main()
