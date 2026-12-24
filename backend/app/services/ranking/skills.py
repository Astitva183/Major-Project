"""Local known-occupation source retrieval. Source overlaps are joined after ranking."""

import json
from functools import lru_cache
from hashlib import sha256

from backend.app.core.config import PROJECT_ROOT
from backend.app.repositories.occupation_facts import label_key
from backend.app.schemas.graph_preview import GraphReason
from backend.app.schemas.guidance import SkillPreview, SkillRow
from backend.app.services.ranking.graph import _graph_index
from backend.app.services.ranking.learned import ModelUnavailable
from backend.app.services.software import identifier, key

ROOT = PROJECT_ROOT / "private/cc-sk1/masked"


def checked(path, expected):
    if path.is_symlink() or path.stat().st_size > 16000000:
        raise ModelUnavailable
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ModelUnavailable
    return content


@lru_cache(maxsize=1)
def decode(blob, metadata):
    from safetensors.torch import load

    from ml.skills.model import restore

    return restore(load(blob)), json.loads(metadata)


def bundle(generation):
    try:
        lock = json.loads((PROJECT_ROOT / "docs/skill_model/lock.json").read_bytes())
        run = next(
            row for row in lock["runs"] if row["file"] == lock["selected"] and row["arm"] == "joint"
        )
        model, data = decode(
            checked(ROOT / run["file"], run["sha256"]),
            checked(ROOT / "mapping.json", lock["mapping"]),
        )
        if data["generation"] != generation:
            raise ModelUnavailable
        return model, data, run["sha256"]
    except Exception as exc:
        raise ModelUnavailable from exc


def features(profile, nodes):
    lookup = {label_key(n["name"]): i for i, n in enumerate(nodes)}
    blocked = {key(s.name) for s in profile.skills if s.possession != "has_skill"}
    found = {}
    omitted = []
    for s in profile.skills:
        k = key(s.name)
        i = lookup.get(k)
        if (
            i is None
            or k in blocked
            or nodes[i]["kind"] not in ("Skill", "Software")
            or s.canonical_element_id not in (None, identifier(nodes[i]))
            or (s.source == "resume_self_reported" and not s.canonical_element_id)
        ):
            omitted.append(s.name)
            continue
        found[i] = ("skills", s.name)
    for field, kind in (("interests", "Interest"), ("preferred_activities", "Activity")):
        for text in getattr(profile, field):
            i = lookup.get(label_key(text))
            if i is not None and nodes[i]["kind"] == kind:
                found[i] = (field, text)
            else:
                omitted.append(text)
    return dict(sorted(found.items())), omitted


def overlaps(code, graph, nodes, found):
    for i, (field, text) in found.items():
        n = nodes[i]
        for edge in graph.incoming[n["uid"]]:
            if graph.nodes[edge["source_uid"]]["occupation_id"] != code:
                continue
            p = edge["properties"]
            yield GraphReason(
                occupation_id=code,
                input_field=field,
                input_text=text,
                node_uid=n["uid"],
                node_kind=n["kind"],
                node_name=n["name"],
                element_id=n["element_id"],
                relationship=edge["type"],
                source_file=p["source_file"],
                source_row=p["source_row"],
                scale_id=p.get("scale_id"),
                value=p.get("value"),
                date=p.get("date"),
                match="exact",
                similarity=None,
                observation_weight=1,
                contribution=0,
            )
            break


def skills_preview(profile, state):
    snap = state.catalogue.snapshot()
    model, d, checkpoint = bundle(snap.generation)
    found, excluded = features(profile, d["nodes"])
    rows = []
    if any(field == "skills" for field, _ in found.values()):
        import torch

        with torch.inference_mode():
            scores = model(torch.tensor([list(found)]))[0]
            if not scores.isfinite().all():
                raise ModelUnavailable
            order = scores.argsort(descending=True, stable=True)[:8].tolist()
        graph = _graph_index(state.catalogue, snap.generation)
        jobs = {s.occupation_id: s for s in snap.summaries}
        for rank, j in enumerate(order, 1):
            code = d["codes"][j]
            rows.append(
                SkillRow(
                    rank=rank,
                    occupation=jobs[code],
                    score=scores[j].item(),
                    reasons=list(overlaps(code, graph, d["nodes"], found)),
                )
            )
    return SkillPreview(
        generation=snap.generation,
        checkpoint=checkpoint,
        candidates=len(d["codes"]),
        encoded=[d["nodes"][i]["name"] for i in found] if rows else [],
        excluded=excluded,
        suggestions=rows,
        source=snap.source,
        attribution=snap.attribution,
    )
