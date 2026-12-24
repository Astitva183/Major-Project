"""Request-scoped academic inputs. Deliberately outside the persisted StudentProfile."""

from typing import Annotated, Literal, get_args

from pydantic import Field

from backend.app.schemas.careers import CareerSummary, OccupationSource
from backend.app.schemas.common import Schema
from backend.app.schemas.graph_preview import GraphReason
from backend.app.schemas.profiles import StudentProfile

AcademicAnswers = Annotated[
    list[Annotated[int, Field(strict=True, ge=1, le=7)]], Field(min_length=60, max_length=60)
]
LearnedStrategy = Literal[
    "gcn",
    "gmf",
    "fusion",
    "combined",
    "joint_ordinal",
    "joint_combined",
    "joint_kg_sum",
    "joint_kg_concat",
    "joint_kg_neighbor",
    "joint_kg_weighted",
    "joint_kg_generated",
]
LEARNED = get_args(LearnedStrategy)
PRIMARY: LearnedStrategy = "joint_kg_weighted"


class LearnedRequest(Schema):
    profile: StudentProfile
    strategy: LearnedStrategy = PRIMARY
    answers: AcademicAnswers | None = None


class LearnedRow(Schema):
    occupation: CareerSummary
    rank: int
    rating: float = Field(ge=1, le=5, allow_inf_nan=False)
    model_rank: int
    semantic_rank: int | None = None
    alignment: float | None = None
    preparation: float | None = None
    mean_rank: float | None = None
    reasons: list[GraphReason]


class LearnedPreview(Schema):
    strategy: LearnedStrategy
    method: str
    generation: str
    checkpoint: str
    seed: int
    gcn_weight: float | None
    panel_size: int
    catalogue_size: int
    experimental: Literal[True] = True
    persisted: Literal[False] = False
    semantic_available: bool
    source: OccupationSource
    attribution: str
    suggestions: list[LearnedRow]
