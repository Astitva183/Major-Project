"""Explicit local lookup. No profile write, possession inference or query cache."""

from functools import lru_cache
from threading import Lock

from backend.app.repositories.occupation_facts import label_key
from backend.app.schemas.skills import SkillCandidate, SkillMapping, SkillNormalizationResponse
from backend.app.services.embeddings import EmbeddingsUnavailable, encode, local_encoder
from backend.app.services.ranking.skills import bundle
from backend.app.services.resume_parser import NEGATION
from backend.app.services.software import identifier, key, software_match

_lock = Lock()


@lru_cache(maxsize=1)
def vectors(generation, checkpoint):
    _, data, actual = bundle(generation)
    if checkpoint != actual:
        raise EmbeddingsUnavailable()
    return encode(
        local_encoder(), [n["name"] for n in data["nodes"] if n["kind"] in ("Software", "Skill")]
    )


def review(text, snapshot):
    _, data, checkpoint = bundle(snapshot.generation)
    nodes = [n for n in data["nodes"] if n["kind"] in ("Software", "Skill")]
    supported = {identifier(n): n for n in nodes}
    choices = []

    def add(node, method):
        choices.append(
            SkillCandidate(
                element_id=identifier(node),
                name=node["name"],
                description=node.get("category") or node.get("description"),
                match=method,
            )
        )

    if not NEGATION.search(text):
        match = software_match(text, snapshot.software_concepts)
        if match:
            for c in match.candidates:
                if c.element_id in supported:
                    add(
                        supported[c.element_id],
                        "exact_name" if label_key(text) == label_key(c.name) else "reviewed_alias",
                    )
        else:
            for n in nodes:
                if label_key(n["name"]) == key(text):
                    add(n, "exact_name")
            if not choices and len(text) >= 3:
                with _lock:
                    matrix = vectors(snapshot.generation, checkpoint)
                    scores = matrix @ encode(local_encoder(), [text])[0]
                for i in (-scores).argsort(kind="stable")[:5]:
                    if scores[i] >= 0.55:
                        add(nodes[i], "semantic")
    ambiguous = bool(len(choices) > 1 and all(c.match != "semantic" for c in choices))
    mapping = SkillMapping(
        input=text,
        status="ambiguous" if ambiguous else "candidates" if choices else "unmapped",
        candidates=choices,
    )
    return SkillNormalizationResponse(
        method="cc-sk1-review-v1",
        generation=snapshot.generation,
        source=snapshot.source,
        attribution=snapshot.attribution,
        mappings=[mapping],
    )
