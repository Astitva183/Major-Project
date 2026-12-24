"""Student-facing ranking contracts, independent of the research comparison API."""

from typing import Literal

from pydantic import Field

from backend.app.schemas.careers import CareerSummary, OccupationSource
from backend.app.schemas.common import Schema
from backend.app.schemas.graph_preview import GraphReason, GraphSuggestion
from backend.app.schemas.learned import AcademicAnswers
from backend.app.schemas.preview import InputNotice
from backend.app.schemas.profiles import StudentProfile

GuidanceStrategy = Literal["profile", "hybrid"]


class GuidanceRequest(Schema):
    profile: StudentProfile
    answers: AcademicAnswers | None = None


class GuidanceRow(GraphSuggestion):
    profile_points: float
    profile_rank: float
    interest_rank: float | None = None
    rating: float | None = Field(None, ge=1, le=5)
    fusion_index: float | None = Field(None, ge=0, le=1)


class GuidancePreview(Schema):
    strategy: GuidanceStrategy
    method: str
    generation: str
    graph_generation: str
    embedding_model: str
    embedding_revision: str
    source: OccupationSource
    attribution: str
    persisted: Literal[False] = False
    catalogue_size: int
    supported: int
    candidates: int
    profile_percent: int
    checkpoint: str | None = None
    seed: int | None = None
    suggestions: list[GuidanceRow] = Field(max_length=8)
    input_notices: list[InputNotice]


class SkillRow(Schema):
    context_points: float = Field(default=0, ge=0, le=8.001)
    rank: int
    occupation: CareerSummary
    score: float = Field(allow_inf_nan=False)
    reasons: list[GraphReason]


class SkillPreview(Schema):
    strategy: Literal["skills_joint"] = "skills_joint"
    method: Literal["cc-sk4-context"] = "cc-sk4-context"
    context_used: list[str] = Field(default_factory=list)
    generation: str
    checkpoint: str
    candidates: int
    encoded: list[str]
    excluded: list[str]
    suggestions: list[SkillRow]
    source: OccupationSource
    attribution: str
    persisted: Literal[False] = False


class ScoreTrace(Schema):
    occupation_id: str
    concepts: list[str]
    pool: list[float]
    student: list[float]
    root: list[float]
    attention: dict[str, float]
    neighborhood: list[float]
    gcn: float
    gmf: float
    raw: float
    mean: float
    std: float
    standardized: float
    features: list[float]
    coefficients: list[float]
    gate: float
    evidence: float
    context: float
    score: float
    reconstructed: float
