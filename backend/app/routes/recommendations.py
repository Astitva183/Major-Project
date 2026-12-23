"""Stateless exploration using the existing profile validation semantics."""

from fastapi import APIRouter, HTTPException, Request

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.routes.careers import unavailable
from backend.app.schemas.graph_preview import GraphPreview, GraphPreviewRequest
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


@router.post("/graph", response_model=GraphPreview)
def graph_preview(payload: GraphPreviewRequest, request: Request):
    from backend.app.services.embeddings import EmbeddingsUnavailable
    from backend.app.services.ranking.graph import preview_graph

    try:
        return preview_graph(
            payload.profile,
            request.app.state.catalogue,
            payload.strategy,
            request.app.state.embedding_path,
        )
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
    except EmbeddingsUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "embeddings_unavailable",
                "message": "Build the matching local embedding index or explicitly use graph mode.",
            },
        ) from exc
