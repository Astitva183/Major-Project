"""Graph exploration response; scores are method-relative, never suitability."""

from typing import Literal

from pydantic import Field

from backend.app.schemas.careers import CareerSummary, CatalogueSchema, OccupationSource
from backend.app.schemas.common import Schema
from backend.app.schemas.preview import InputNotice
from backend.app.schemas.profiles import StudentProfile


class GraphPreviewRequest(Schema):
    profile: StudentProfile
    strategy: Literal["graph", "semantic_graph"] = "graph"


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


class GraphSuggestion(CatalogueSchema):
    occupation: CareerSummary
    rank: int
    interest_alignment: float
    existing_preparation: float
    reasons: list[GraphReason]


class GraphPreview(CatalogueSchema):
    status: Literal["ready", "insufficient_information"]
    persisted: Literal[False] = False
    method: Literal["graph-exploration-v1", "semantic-graph-exploration-v1"]
    graph_generation: str
    source: OccupationSource
    attribution: str
    embedding_model: str | None
    embedding_revision: str | None
    message: str
    suggestions: list[GraphSuggestion] = Field(max_length=8)
    input_notices: list[InputNotice]
