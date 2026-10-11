"""Planned feedback contract; submission and SQLite persistence are not implemented."""

from typing import Literal

from pydantic import Field

from backend.app.schemas.common import LongText, Schema, ShortText


class Feedback(Schema):
    recommendation_id: ShortText
    career_id: ShortText
    rating: int = Field(ge=1, le=5, strict=True)
    relevance: Literal["relevant", "not_relevant", "unsure"]
    comment: LongText | None = None
