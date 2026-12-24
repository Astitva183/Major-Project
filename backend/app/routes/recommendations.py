"""Stateless exploration using the existing profile validation semantics."""

from fastapi import APIRouter, HTTPException, Request

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.routes.careers import unavailable
from backend.app.schemas.common import Schema, ShortText
from backend.app.schemas.explanations import Explanation, ExplanationRequest
from backend.app.schemas.graph_preview import GraphPreview, GraphPreviewRequest
from backend.app.schemas.guidance import GuidancePreview, GuidanceRequest, ScoreTrace, SkillPreview
from backend.app.schemas.learned import LearnedPreview, LearnedRequest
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


@router.post("/learned", response_model=LearnedPreview)
def learned(payload: LearnedRequest, request: Request):
    from backend.app.services.embeddings import EmbeddingsUnavailable
    from backend.app.services.ranking.learned import ModelUnavailable, learned_preview

    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(403, "Untrusted origin.")
    if payload.answers is None:
        raise HTTPException(422, "Complete all 60 questionnaire items for interest prediction.")
    try:
        return learned_preview(payload, request.app.state)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
    except ModelUnavailable:
        raise HTTPException(
            503,
            "Model unavailable. Check the checkpoint and catalogue. No predictions returned.",
        ) from None
    except EmbeddingsUnavailable:
        raise HTTPException(
            503, "Semantic index unavailable. Choose a single model or lexical matching."
        ) from None


@router.post("/guidance", response_model=GuidancePreview)
def student_guidance(payload: GuidanceRequest, request: Request):
    from backend.app.services.embeddings import EmbeddingsUnavailable
    from backend.app.services.ranking.guidance import guidance
    from backend.app.services.ranking.learned import ModelUnavailable

    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(403, "Untrusted origin.")
    try:
        return guidance(payload, request.app.state)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
    except EmbeddingsUnavailable:
        raise HTTPException(
            503, "Local semantic index unavailable. Restore the index or browse careers."
        ) from None
    except ModelUnavailable:
        raise HTTPException(
            503, "Academic predictions unavailable. Use wider profile matches."
        ) from None


class ContextSearch(Schema):
    query: ShortText


@router.post("/context")
def context_search(payload: ContextSearch, request: Request):
    from backend.app.services.context_graph import GEN
    from backend.app.services.context_rank import search
    from backend.app.services.resume_parser import NEGATION

    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(403, "Untrusted origin.")
    try:
        if request.app.state.catalogue.snapshot().generation != GEN:
            raise ValueError
        return [] if NEGATION.search(payload.query) else search(payload.query)
    except (CatalogueUnavailable, OSError, ValueError):
        raise HTTPException(503, "Verified context graph unavailable.") from None


@router.post("/skills", response_model=SkillPreview)
def skills(profile: StudentProfile, request: Request):
    return _skills(profile, request)


@router.post("/skills/inspect", response_model=list[ScoreTrace])
def inspect_scores(profile: StudentProfile, request: Request):
    traces = []
    _skills(profile, request, traces)
    return traces


def _skills(profile, request, traces=None):
    from backend.app.services.ranking.skills import ModelUnavailable, skills_preview

    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(403, "Untrusted origin.")
    try:
        if traces is None:
            return skills_preview(profile, request.app.state)
        return skills_preview(profile, request.app.state, diagnostics=traces)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
    except ModelUnavailable:
        raise HTTPException(
            503,
            "Skills model unavailable. Restore the verified CC-SK4 bundle. No fallback.",
        ) from None


def unified_preview(payload, request):
    """Shared recomputation for server-owned history."""
    from backend.app.schemas.learned import LEARNED

    if payload.strategy == "skills_joint":
        if payload.answers is not None:
            raise HTTPException(422, "Unexpected academic responses.")
        return skills(payload.profile, request)
    if payload.strategy in ("profile", "hybrid"):
        if (payload.answers is not None) != (payload.strategy == "hybrid"):
            raise HTTPException(422, "Questionnaire and ranking mode do not match.")
        return student_guidance(
            GuidanceRequest(profile=payload.profile, answers=payload.answers), request
        )
    if payload.strategy in LEARNED:
        return learned(
            LearnedRequest(
                profile=payload.profile, answers=payload.answers, strategy=payload.strategy
            ),
            request,
        )
    if payload.strategy == "lexical":
        return recommendation_preview(payload.profile, request)
    return graph_preview(
        GraphPreviewRequest(profile=payload.profile, strategy=payload.strategy), request
    )


@router.post("/explain", response_model=Explanation)
def explain_recommendation(payload: ExplanationRequest, request: Request):
    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(403, detail={"code": "origin", "message": "Untrusted origin."})
    if not payload.adult_consent:
        raise HTTPException(
            403, detail={"code": "consent_required", "message": "Adult consent required."}
        )
    from backend.app.services.embeddings import EmbeddingsUnavailable
    from backend.app.services.evidence_corpus import EvidenceUnavailable
    from backend.app.services.explanations import explain
    from backend.app.services.gemini import GenerationError
    from backend.app.services.ranking.learned import ModelUnavailable

    try:
        return explain(payload, request.app.state)
    except CatalogueUnavailable as exc:
        raise unavailable(exc) from exc
    except ModelUnavailable:
        raise HTTPException(
            503,
            detail={
                "code": "model_unavailable",
                "message": "Frozen model unavailable. Restore the matching local checkpoint.",
            },
        ) from None
    except (EvidenceUnavailable, EmbeddingsUnavailable):
        raise HTTPException(
            503,
            detail={
                "code": "evidence_unavailable",
                "message": "Install the matching local embeddings and evidence index first.",
            },
        ) from None
    except GenerationError as exc:
        code = str(exc)
        status, message = {
            "stale": (409, "Refresh your recommendations before requesting an explanation."),
            "insufficient": (422, "No retrieved evidence supports this match."),
            "invalid": (502, "The explanation could not be verified and was discarded."),
            "limited": (429, "Gemini rate limit reached. Try again later."),
            "timeout": (504, "Gemini timed out. Try again later."),
            "unavailable": (
                503,
                "Gemini is unavailable. Check the backend configuration or try later.",
            ),
        }[code]
        detail = {"code": code, "message": message}
        if exc.diagnostic:
            detail["diagnostic"] = exc.diagnostic
        raise HTTPException(status, detail=detail) from None
