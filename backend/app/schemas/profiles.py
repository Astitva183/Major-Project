"""Student-only profiles. Empty lists and nulls represent unknown/unprovided information."""

from typing import Literal

from pydantic import Field, StrictBool, field_validator, model_validator

from backend.app.schemas.common import LongText, Schema, ShortText


class Education(Schema):
    level: ShortText | None = None
    field_of_study: ShortText | None = None
    stage: Literal["unknown", "studying", "completed", "exploring"] = "unknown"


class Skill(Schema):
    name: ShortText
    possession: Literal["has_skill", "does_not_have_skill", "unknown"] = "unknown"
    proficiency: Literal["unknown", "beginner", "intermediate", "advanced"] = "unknown"
    # A student's declaration is not independent verification.
    source: Literal["self_reported", "resume_self_reported"] = "self_reported"
    canonical_element_id: ShortText | None = Field(None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def check_proficiency(self) -> "Skill":
        if self.possession != "has_skill" and self.proficiency != "unknown":
            raise ValueError(
                "Choose has_skill before rating proficiency, or leave proficiency as unknown. "
                "A rating alone does not tell us whether you have this skill."
            )
        return self


class Preferences(Schema):
    work_environments: list[ShortText] = Field(default_factory=list, max_length=30)
    locations: list[ShortText] = Field(default_factory=list, max_length=30)
    willing_to_relocate: bool | None = Field(default=None, strict=True)
    further_study: bool | None = Field(default=None, strict=True)
    # No server default to India: the provisional product focus is not a student fact.
    target_jurisdiction: ShortText | None = None

    @field_validator("work_environments", "locations")
    @classmethod
    def unique_values(cls, values: list[str]) -> list[str]:
        return deduplicate(values)


def deduplicate(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result = []
    for value in values:
        if value.casefold() not in seen:
            seen.add(value.casefold())
            result.append(value)
    return result


class ContextChoice(Schema):
    role: Literal[
        "field", "subject", "knowledge", "interest", "activity", "domain", "career", "learning"
    ]
    key: ShortText
    name: LongText
    confirmed: StrictBool

    @model_validator(mode="after")
    def positive(self):
        if not self.confirmed:
            raise ValueError("Review and confirm each selected context item")
        return self


class StudentProfile(Schema):
    contexts: list[ContextChoice] = Field(
        default_factory=list, max_length=16, exclude_if=lambda v: not v
    )

    education: Education = Field(default_factory=Education)
    qualifications: list[ShortText] = Field(default_factory=list, max_length=15)
    projects: list[ShortText] = Field(default_factory=list, max_length=15)
    certifications: list[ShortText] = Field(default_factory=list, max_length=15)
    subjects: list[ShortText] = Field(default_factory=list, max_length=50)
    interests: list[ShortText] = Field(default_factory=list, max_length=50)
    preferred_activities: list[ShortText] = Field(default_factory=list, max_length=50)
    goals: list[ShortText] = Field(default_factory=list, max_length=50)
    skills: list[Skill] = Field(default_factory=list, max_length=50)
    preferences: Preferences = Field(default_factory=Preferences)

    @field_validator(
        "qualifications",
        "projects",
        "certifications",
        "subjects",
        "interests",
        "preferred_activities",
        "goals",
    )
    @classmethod
    def unique_values(cls, values: list[str]) -> list[str]:
        return deduplicate(values)

    @field_validator("skills")
    @classmethod
    def unique_skills(cls, skills: list[Skill]) -> list[Skill]:
        seen: dict[str, Skill] = {}
        for skill in skills:
            key = skill.name.casefold()
            if key in seen and (
                seen[key].possession != skill.possession
                or seen[key].proficiency != skill.proficiency
                or seen[key].source != skill.source
                or seen[key].canonical_element_id != skill.canonical_element_id
            ):
                raise ValueError(
                    "Skills have conflicting possession, proficiency, source or concept"
                )
            seen.setdefault(key, skill)
        return list(seen.values())


class ProfileValidationResponse(Schema):
    status: Literal["validated"] = "validated"
    persisted: Literal[False] = False
    message: str = "Profile validated and normalized. It has not been saved."
    profile: StudentProfile
