"""Catalogue-derived canonical skill names and conservative lexical candidates."""

import re
import unicodedata
from difflib import SequenceMatcher

from backend.app.schemas.skills import SkillCandidate, SkillMapping, SkillNormalizationResponse

MAX_CANDIDATES = 5


def _key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _words(text):
    return set(re.findall(r"[^\W_]+", text)) - {"a", "an", "the", "and", "of", "in", "for"}


def _candidate(concept, method):
    return SkillCandidate(
        element_id=concept.element_id,
        name=concept.name,
        description=concept.description,
        match=method,
    )


def map_skill(text, concepts):
    """Only a unique normalized exact label selects an ID. Suggestions need review."""
    query = _key(text)
    exact = [concept for concept in concepts if _key(concept.name) == query]
    if exact:
        return SkillMapping(
            input=text,
            status="exact" if len(exact) == 1 else "ambiguous",
            canonical_element_id=exact[0].element_id if len(exact) == 1 else None,
            candidates=[_candidate(concept, "exact_name") for concept in exact[:MAX_CANDIDATES]],
        )
    query_words = _words(query)
    ranked = []
    # These scores determine suggestion ordering, not confidence or skill proficiency.
    for concept in concepts:
        name = _key(concept.name)
        name_words = _words(name)
        overlap = query_words & name_words
        union = query_words | name_words
        token_score = len(overlap) / len(union) if union else 0
        text_score = SequenceMatcher(None, query, name, autojunk=False).ratio()
        if token_score >= 0.6 and overlap:
            ranked.append((token_score, concept, "token_overlap"))
        elif min(len(query), len(name)) >= 5 and text_score >= 0.86:
            ranked.append((text_score, concept, "text_similarity"))
    ranked.sort(key=lambda row: (-row[0], row[1].name.casefold(), row[1].element_id))
    candidates = [_candidate(concept, method) for _, concept, method in ranked[:MAX_CANDIDATES]]
    return SkillMapping(
        input=text, status="candidates" if candidates else "unmapped", candidates=candidates
    )


def normalize_skills(names, snapshot):
    return SkillNormalizationResponse(
        generation=snapshot.generation,
        source=snapshot.source,
        attribution=snapshot.attribution,
        mappings=[map_skill(name, snapshot.skill_concepts) for name in names],
    )
