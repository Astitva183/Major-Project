"""Small source facts for lexical exploration, extracted from validated records."""

import re
import unicodedata
from dataclasses import dataclass

VARIANTS = {
    "painter": "paint",
    "painters": "paint",
    "illustrators": "illustration",
    "illustrator": "illustration",
    "agricultural": "agriculture",
    "artists": "artist",
    "painting": "paint",
    "paints": "paint",
    "drawing": "draw",
    "nursing": "nurse",
    "nurses": "nurse",
    "animals": "animal",
    "plants": "plant",
    "crops": "crop",
    "teaching": "teach",
    "teacher": "teach",
    "teachers": "teach",
    "mathematical": "mathematics",
    "farming": "farm",
    "farms": "farm",
}
STOP_WORDS = frozenset(
    "a an the i me my and or of for to in on with about am is are be "
    "interested interest enjoy love like want would work job jobs career careers "
    "things something help helping people learning learn use using".split()
)


def label_key(text):
    """Shared exact label comparison before tokenization or approximate matching."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def raw_tokens(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def tokens(text):
    return frozenset(
        VARIANTS.get(word, word) for word in raw_tokens(text) if word not in STOP_WORDS
    )


@dataclass(frozen=True)
class OccupationFact:
    text: str
    source_field: str
    source_file: str
    source_row: int | None
    element_id: str | None
    date: str | None
    scale_id: str | None
    value: float | None
    points: int
    words: frozenset[str]


def facts_for(career, source_token_cache):
    def source_tokens(text):
        if text not in source_token_cache:
            source_token_cache[text] = tokens(text)
        return source_token_cache[text]

    facts = []
    for field, points in [("title", 4), ("description", 3)]:
        text = getattr(career, field)
        if text:
            facts.append(
                OccupationFact(
                    text,
                    field,
                    career.source_file,
                    None,
                    None,
                    None,
                    None,
                    None,
                    points,
                    source_tokens(text),
                )
            )
    for family in [
        "career_interest_types",
        "specific_interest_areas",
        "essential_skills",
        "transferable_skills",
        "work_activities",
    ]:
        for row in getattr(career, family) or []:
            scale, minimum = ("OI", 4) if "interest" in family else ("IM", 3)
            if (
                row.scale_id != scale
                or row.value < minimum
                or row.recommend_suppress is True
                or row.not_relevant is True
            ):
                continue
            # Dictionary definitions often enumerate unrelated example domains.
            # Match the named element, not every word in its generic definition.
            for column, points in [("name", 2)]:
                text = getattr(row, column)
                if text:
                    facts.append(
                        OccupationFact(
                            text,
                            f"{family}.{column}",
                            row.source_file,
                            row.source_row,
                            row.element_id,
                            row.date,
                            row.scale_id,
                            row.value,
                            points,
                            source_tokens(text),
                        )
                    )
    return tuple(facts)
