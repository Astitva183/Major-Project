"""Stateless request and source-bound explanation contract."""

from typing import Literal

from pydantic import Field, StrictBool

from backend.app.schemas.careers import OccupationSource
from backend.app.schemas.common import Schema, ShortText
from backend.app.schemas.evidence import RetrievedPassage
from backend.app.schemas.guidance import GuidanceStrategy
from backend.app.schemas.learned import AcademicAnswers, LearnedStrategy
from backend.app.schemas.profiles import StudentProfile


class ExplanationRequest(Schema):
    profile: StudentProfile
    occupation_id: ShortText
    strategy: (
        Literal["skills_joint", "lexical", "graph", "semantic_graph"]
        | LearnedStrategy
        | GuidanceStrategy
    )
    answers: AcademicAnswers | None = None
    generation: ShortText
    adult_consent: StrictBool


class Claim(Schema):
    kind: Literal["reason", "reported_absence", "reported_skill", "unknown"]
    text: str
    citation: RetrievedPassage


class Explanation(Schema):
    occupation_id: str
    generation: str
    index_generation: str
    persisted: Literal[False] = False
    claims: list[Claim] = Field(min_length=1)
    attribution: str
    source: OccupationSource
