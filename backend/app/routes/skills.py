"""Canonical skill lookup; never asserts skill possession or modifies a profile."""

from fastapi import APIRouter, Request

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.routes.careers import unavailable
from backend.app.schemas.skills import SkillNormalizationRequest, SkillNormalizationResponse

router = APIRouter(prefix="/skills", tags=["skills"])


@router.post("/normalize", response_model=SkillNormalizationResponse)
def normalize(payload: SkillNormalizationRequest, request: Request):
    from backend.app.services.skill_normalizer import normalize_skills

    try:
        snapshot = request.app.state.catalogue.snapshot()
        return normalize_skills(payload.skills, snapshot)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
