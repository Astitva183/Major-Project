"""Stateless exploration using the existing profile validation semantics."""

from fastapi import APIRouter, Request

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.routes.careers import unavailable
from backend.app.schemas.preview import RecommendationPreview
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.baseline import preview

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("/preview", response_model=RecommendationPreview)
def recommendation_preview(profile: StudentProfile, request: Request):
    try:
        return preview(profile, request.app.state.catalogue)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
