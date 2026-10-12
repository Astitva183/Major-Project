"""Exploration contracts, separate from the richer future recommendation schema."""

from typing import Literal

from pydantic import Field

from backend.app.schemas.careers import CareerSummary, CatalogueSchema, OccupationSource


class InputNotice(CatalogueSchema):
    input_field: str
    input_text: str
    reason: Literal[
        "unknown_skill",
        "reported_absence",
        "no_supported_match",
        "too_broad",
        "negated_or_ambiguous",
        "duplicate_term",
        "broad_match",
    ]


class MatchReason(CatalogueSchema):
    occupation_id: str
    input_field: Literal["interests", "preferred_activities", "subjects", "skills"]
    input_text: str
    matched_term: str
    matched_tokens: list[str]
    match_method: Literal["all_tokens", "explicit_alias"]
    fact_text: str
    source_field: str
    source_file: str
    source_row: int | None
    element_id: str | None
    date: str | None
    scale_id: str | None
    value: float | None
    contribution: int = Field(ge=0)


class RankingFactors(CatalogueSchema):
    interest_alignment: int = Field(ge=0)
    existing_preparation: int = Field(ge=0)


class PreviewSuggestion(CatalogueSchema):
    occupation: CareerSummary
    rank: int = Field(ge=1)
    interest_alignment: list[MatchReason]
    existing_preparation: list[MatchReason]
    reported_absence_context: list[MatchReason]
    ranking_factors: RankingFactors


class RecommendationPreview(CatalogueSchema):
    status: Literal["ready", "insufficient_information"]
    persisted: Literal[False] = False
    message: str
    method: Literal["lexical-exploration-v1"] = "lexical-exploration-v1"
    suggestions: list[PreviewSuggestion] = Field(max_length=8)
    matched_occupation_count: int
    input_notices: list[InputNotice]
    source: OccupationSource | None
    generation: str | None
    attribution: str | None
    browse_url: Literal["/#career"] = "/#career"
