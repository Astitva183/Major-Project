"""Stateless roadmap contracts and reviewed resource metadata."""

from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field, model_validator

from backend.app.schemas.careers import OccupationSource
from backend.app.schemas.common import LongText, Schema, ShortText
from backend.app.schemas.gaps import GapRequest, SkillComparison, TechnicalComparison

Kind = Literal["course", "guide", "documentation"]
PROVIDERS = {
    "www.postgresql.org": "PostgreSQL Global Development Group",
    "docs.djangoproject.com": "Django Software Foundation",
    "matlabacademy.mathworks.com": "MathWorks",
    "ngspice.sourceforge.io": "ngspice",
    "ocw.mit.edu": "MIT OpenCourseWare",
    "docs.python.org": "Python Software Foundation",
    "learn.saylor.org": "Saylor University",
    "developers.google.com": "Google for Developers",
    "pressbooks.ccconline.org": "Colorado Community Colleges Online",
}
Identifier = Annotated[str, Field(pattern=r"^[a-z0-9-]{1,60}$")]


class Resource(Schema):
    id: Identifier
    title: ShortText
    provider: ShortText
    url: str = Field(max_length=500)
    skill_ids: list[ShortText] = Field(min_length=1, max_length=35)
    kind: Kind
    difficulty: ShortText | None
    prerequisites: LongText | None
    requires: list[Identifier] = Field(default_factory=list, max_length=20)
    access: LongText
    cost_inr: int | None = Field(strict=True, ge=0)
    certification: Literal["free", "paid", "not_offered", "unknown"]
    hours: float | None = Field(strict=True, gt=0, le=10000)
    activity: LongText
    milestone: LongText
    reviewed_at: AwareDatetime
    verified_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def trusted(self):
        parts = urlsplit(self.url)
        if (
            parts.scheme != "https"
            or PROVIDERS.get(parts.netloc) != self.provider
            or parts.fragment
            or not parts.path.startswith("/")
            or "\\" in self.url
        ):
            raise ValueError("Use a direct, approved provider URL")
        if self.requires and not self.prerequisites:
            raise ValueError("Document the provider prerequisite before linking it")
        return self


class Preferences(Schema):
    weekly_hours: float | None = Field(None, strict=True, ge=0.25, le=168)
    target_weeks: int | None = Field(None, strict=True, ge=1, le=520)
    budget_inr: int | None = Field(None, strict=True, ge=0, le=10000000)
    preferred_types: list[Kind] = Field(default_factory=list, max_length=3)


class PlanRequest(GapRequest):
    objective_ids: list[ShortText] | None = Field(None, max_length=35)
    preferences: Preferences = Field(default_factory=Preferences)


class Objective(Schema):
    skill: SkillComparison | TechnicalComparison
    basis: Literal["reported_need", "student_choice"]
    resource_id: str | None
    issue: str | None


class Step(Schema):
    resource: Resource
    prerequisite_for: list[str]
    end_week: int | None


class Roadmap(Schema):
    status: Literal[
        "ready", "partial", "insufficient_information", "insufficient_evidence", "unavailable"
    ]
    occupation_id: str
    title: str
    generation: str
    source: OccupationSource
    persisted: Literal[False] = False
    objectives: list[Objective]
    steps: list[Step]
    total_hours: float | None
    total_cost_inr: int | None
    timing: Literal["within_target", "over_target", "unknown"]
    message: str
