"""Shared strict, bounded text contracts and conservative normalization."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints


def normalize_text(value: object) -> object:
    return " ".join(value.split()) if isinstance(value, str) else value


ShortText = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=120),
    BeforeValidator(normalize_text),
]
LongText = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=2000),
    BeforeValidator(normalize_text),
]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
