"""Richer future recommendation contracts; the implemented preview uses schemas.preview.

Scores must include method/version and are not probabilities by default. Evidence
requires provenance. Unknown skills must remain distinct from assessed gaps.
"""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, Field, HttpUrl

from backend.app.schemas.common import LongText, Schema, ShortText


class SupportingEvidence(Schema):
    evidence_id: ShortText
    title: ShortText
    source_url: HttpUrl
    publisher: ShortText
    retrieved_at: AwareDatetime
    excerpt: LongText
    supports: LongText


class SkillGap(Schema):
    skill: ShortText
    status: Literal["confirmed_gap", "unknown"]
    rationale: LongText
    evidence_ids: list[ShortText] = Field(min_length=1)


class EducationalPrerequisite(Schema):
    description: LongText
    jurisdiction: ShortText
    evidence_ids: list[ShortText] = Field(min_length=1)


class LearningResource(Schema):
    title: ShortText
    url: HttpUrl
    provider: ShortText
    skills: list[ShortText]
    verified_at: AwareDatetime
    verification_method: LongText


class CareerRecommendation(Schema):
    career_id: ShortText
    title: ShortText
    rank: int = Field(ge=1, strict=True)
    score: float = Field(allow_inf_nan=False)
    scoring_method: ShortText
    scoring_version: ShortText
    evidence: list[SupportingEvidence] = Field(min_length=1)
    skill_gaps: list[SkillGap]
    educational_prerequisites: list[EducationalPrerequisite]
    resources: list[LearningResource]
    explanation: LongText | None = None


class RecommendationResults(Schema):
    generated_at: datetime
    catalogue_version: ShortText
    recommendations: list[CareerRecommendation]
