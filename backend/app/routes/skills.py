"""Canonical skill lookup; never asserts skill possession or modifies a profile."""

from fastapi import APIRouter, Request

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.routes.careers import unavailable
from backend.app.schemas.skills import SkillNormalizationRequest, SkillNormalizationResponse

router = APIRouter(prefix="/skills", tags=["skills"])


@router.post("/normalize", response_model=SkillNormalizationResponse)
def normalize(payload: SkillNormalizationRequest, request: Request, supported: bool = False):
    from backend.app.services.skill_normalizer import normalize_skills

    try:
        snapshot = request.app.state.catalogue.snapshot()
        if supported:
            from fastapi import HTTPException

            from backend.app.services.concept_review import EmbeddingsUnavailable, review
            from backend.app.services.ranking.learned import ModelUnavailable

            if len(payload.skills) != 1:
                raise HTTPException(422, "Review one term at a time.")
            try:
                return review(payload.skills[0], snapshot)
            except (ModelUnavailable, EmbeddingsUnavailable):
                raise HTTPException(503, "Local concept lookup unavailable.") from None
        return normalize_skills(payload.skills, snapshot)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
