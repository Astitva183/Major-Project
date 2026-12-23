"""Feedback for saved results. Ratings are voluntary observations."""

from typing import Literal

from pydantic import Field, StrictBool

from backend.app.schemas.accounts import Item
from backend.app.schemas.common import LongText, Schema, ShortText


class Feedback(Schema):
    recommendation_id: ShortText
    career_id: ShortText
    rating: int = Field(ge=1, le=5, strict=True)
    relevance: Literal["relevant", "not_relevant", "unsure"]
    comment: LongText | None = None


class SavedFeedback(Item):
    target: Literal["recommendation", "explanation", "roadmap"]
    rating: int = Field(strict=True, ge=1, le=5)
    comment: LongText | None = None
    evaluation_consent: StrictBool
