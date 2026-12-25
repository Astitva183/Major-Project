"""CC-SK4 recommendation and inspection contracts."""

from typing import Literal

from pydantic import Field

from backend.app.schemas.careers import CareerSummary, CatalogueSchema, OccupationSource
from backend.app.schemas.common import Schema


class GraphReason(CatalogueSchema):
    occupation_id: str
    input_field: str
    input_text: str
    node_uid: str
    node_kind: str
    node_name: str
    element_id: str
    relationship: str
    source_file: str
    source_row: int
    scale_id: str | None
    value: float | None
    date: str | None
    match: Literal["exact", "lexical", "semantic"]
    similarity: float | None
    observation_weight: float = Field(ge=0, le=1)
    contribution: float = Field(ge=0, le=1)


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
