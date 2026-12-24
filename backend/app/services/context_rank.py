"""Bounded source matching on reviewed context. No inference from degree names."""

import json
from collections import defaultdict
from functools import lru_cache

from backend.app.repositories.occupation_facts import label_key
from backend.app.services.context_graph import DOC, graph, unique

ROLES = {
    "field": 0.5,
    "subject": 0.5,
    "knowledge": 1.0,
    "interest": 2.0,
    "activity": 2.0,
    "domain": 2.0,
    "career": 2.0,
    "learning": 2.0,
}


@lru_cache(maxsize=1)
def columns(identity):
    z = graph()
    indices = defaultdict(dict)
    for code in z["rows"]:
        for r, n in unique(z, code):
            if n["kind"] == "Knowledge":
                score = (r["value"] - 1) / 4
            elif n["kind"] == "DWA":
                score = 1.0
            else:
                continue
            indices[r["key"]][code] = (score, r)
    return indices


def strengths():
    return columns(id(graph()))


def search(query):
    z = graph()
    keys = list(strengths())
    exact = [k for k in keys if label_key(query) == label_key(z["nodes"][k]["name"])]
    literal = [k for k in keys if label_key(query) in label_key(z["nodes"][k]["name"])]
    if not exact:
        from backend.app.services.embeddings import EmbeddingsUnavailable, encode, local_encoder

        try:
            sims = vectors(id(z)) @ encode(local_encoder(), [query])[0]
            literal = literal[:3] + [keys[i] for i in (-sims).argsort()[:6] if sims[i] >= 0.35]
        except EmbeddingsUnavailable:
            pass
    return [dict(key=k, **z["nodes"][k]) for k in list(dict.fromkeys(exact + literal))[:6]]


@lru_cache(maxsize=1)
def vectors(identity):
    from backend.app.services.embeddings import encode, local_encoder

    z = graph()
    return encode(local_encoder(), [z["nodes"][k]["name"] for k in strengths()])


def adjustment(choices, codes):
    import torch

    if not choices:
        return torch.zeros(len(codes))
    by_role = defaultdict(set)
    ids = strengths()
    for role, key in choices:
        if role not in ROLES or key not in ids:
            raise ValueError("Unsupported context")
        by_role[role].add(key)
    values = torch.zeros(len(codes))
    denom = sum(ROLES[r] for r in by_role)
    for role, keys in sorted(by_role.items()):
        for k in sorted(keys):
            col = torch.tensor([ids[k].get(c, (0.0,))[0] for c in codes])
            values += col * (ROLES[role] / len(keys) / denom)
    return values


@lru_cache(maxsize=1)
def coefficient():
    lock = json.loads((DOC / "lock.json").read_bytes())
    if lock["selected"] != 8:
        raise ValueError("Unexpected context coefficient")
    return lock["selected"]
