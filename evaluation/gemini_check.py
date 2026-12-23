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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--approved-adult-test-and-cost", action="store_true")
    args = parser.parse_args()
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
