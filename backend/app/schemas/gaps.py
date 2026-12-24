"""Versioned, stateless comparison of student reports with occupational evidence."""

from typing import Literal

from pydantic import Field, computed_field

from backend.app.schemas.careers import CatalogueSchema, OccupationSource
from backend.app.schemas.common import Schema
from backend.app.schemas.profiles import StudentProfile
from backend.app.schemas.skills import SkillMapping


class GapRequest(Schema):
    profile: StudentProfile = Field(default_factory=StudentProfile)
    generation: str | None = Field(default=None, min_length=1, max_length=120)


class SkillEvidence(CatalogueSchema):
    relationship: Literal["HAS_ESSENTIAL_SKILL", "HAS_TRANSFERABLE_SKILL"]
    edge_id: str
    source_file: str
    source_row: int = Field(ge=2)
    date: str
    scale_id: Literal["IM"]
    importance: float = Field(ge=1, le=5)


class SkillComparison(CatalogueSchema):
    element_id: str
    name: str
    description: str | None
    status: Literal["has_skill", "does_not_have_skill", "unknown"]
    basis: Literal["self_reported", "unreported", "conflicting_reports"]
    evidence: SkillEvidence


class SoftwareEvidence(CatalogueSchema):
    relationship: Literal["USES_SOFTWARE"] = "USES_SOFTWARE"
    edge_id: str
    source_file: str
    source_row: int
    category_id: str
    category: str


class TechnicalComparison(CatalogueSchema):
    element_id: str
    name: str
    status: Literal["has_skill", "does_not_have_skill", "unknown"]
    basis: Literal["self_reported", "unreported", "conflicting_reports"]
    sources: list[Literal["self_reported", "resume_self_reported"]]
    evidence: SoftwareEvidence


class GapAnalysis(CatalogueSchema):
    method: Literal["occupational-skill-comparison-v1"] = "occupational-skill-comparison-v1"
    persisted: Literal[False] = False
    occupation_id: str
    title: str
    generation: str
    graph_generation: str
    source: OccupationSource
    attribution: str
    comparisons: list[SkillComparison]
    technical: list[TechnicalComparison]
    unresolved: list[SkillMapping] = Field(max_length=50)
    outside_evidence: list[str] = Field(max_length=50)

    @computed_field
    @property
    def status(self) -> Literal["ready", "insufficient_evidence"]:
        return "ready" if self.comparisons else "insufficient_evidence"

    @computed_field
    @property
    def learning_need_ids(self) -> list[str]:
        """Ordered references into comparisons, for optional future learning plans."""
        return [
            row.element_id
            for row in self.comparisons
            if row.status == "does_not_have_skill" and row.evidence.importance >= 3
        ]
