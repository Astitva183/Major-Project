"""CC-SK4 scores verified observations and the frozen joint neural interactions."""

import json
from functools import lru_cache
from hashlib import sha256

from backend.app.core.config import PROJECT_ROOT
from backend.app.repositories.occupation_facts import label_key
from backend.app.schemas.guidance import Basis, GraphReason, SkillPreview, SkillRow
from backend.app.services.ranking import ModelUnavailable
from backend.app.services.ranking.graph import _graph_index
from backend.app.services.ranking.present import family, preparation, profile_strength
from backend.app.services.software import identifier, key

ROOT = PROJECT_ROOT / "private/cc-sk3"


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

    from ml.sk3.model import restore

    return restore(load(blob)), json.loads(metadata)


def bundle(generation):
    try:
        lock = json.loads((PROJECT_ROOT / "docs/skill_model/sk3/lock.json").read_bytes())
        model, data = decode(
            checked(ROOT / "joint.safetensors", lock["checkpoint"]),
            checked(ROOT / "mapping.json", lock["mapping"]),
        )
        if data["generation"] != generation:
            raise ModelUnavailable
        return model, data, lock["checkpoint"]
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


def overlaps(code, graph, nodes, found, counts=None):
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
                shared_by=None if counts is None else counts[i],
            )
            break


def skills_preview(profile, state, *, diagnostics=None):
    snap = state.catalogue.snapshot()
    model, d, checkpoint = bundle(snap.generation)
    found, excluded = features(profile, d["nodes"])
    rows = []
    from backend.app.services.context_graph import GEN, TYPES, VERSION
    from backend.app.services.context_graph import graph as context_graph
    from backend.app.services.context_rank import strengths
    from ml.sk4.context import adjustment, coefficient

    choices = {}
    if profile.contexts:
        try:
            if snap.generation != GEN:
                raise ModelUnavailable
            z = context_graph()
            supported = strengths()
            for item in profile.contexts:
                if item.key not in supported or z["nodes"][item.key]["name"] != item.name:
                    excluded.append(item.name)
                    continue
                choices[item.role, item.key] = item.name
        except (ValueError, OSError) as exc:
            raise ModelUnavailable from exc
    counts = model.evidence.visible.sum(1).tolist()
    if any(field == "skills" for field, _ in found.values()):
        import torch

        with torch.inference_mode():
            x = torch.tensor([list(found)])
            trace = {}
            scores = model(x, trace)[0]
            points = torch.zeros_like(scores)
            if choices:
                try:
                    points = coefficient() * adjustment(choices, d["codes"])
                except (ValueError, OSError) as exc:
                    raise ModelUnavailable from exc
                scores = scores + points
            if not scores.isfinite().all():
                raise ModelUnavailable
            order = scores.argsort(descending=True, stable=True)[:8].tolist()
        graph = _graph_index(state.catalogue, snap.generation)
        jobs = {s.occupation_id: s for s in snap.summaries}
        for rank, j in enumerate(order, 1):
            code = d["codes"][j]
            if diagnostics is not None:
                from backend.app.services.ranking.inspection import decompose

                with torch.inference_mode():
                    diagnostics.append(
                        decompose(
                            model,
                            trace,
                            d["nodes"],
                            found,
                            code,
                            j,
                            points[j].item(),
                            scores[j].item(),
                        )
                    )
            reasons = list(overlaps(code, graph, d["nodes"], found, counts))
            for (role, key_id), label in choices.items():
                strength, r = supported[key_id].get(code, (0, None))
                if strength <= 0:
                    continue
                kind = z["nodes"][key_id]["kind"]
                reasons.append(
                    GraphReason(
                        occupation_id=code,
                        input_field=role,
                        input_text=label,
                        node_uid=VERSION + ":" + key_id,
                        node_kind=kind,
                        node_name=label,
                        element_id=key_id,
                        relationship=TYPES[kind]
                        if kind == "Knowledge"
                        else "PERFORMS_TASK/MAPS_TO_DWA",
                        source_file=r["source_file"],
                        source_row=r["source_row"],
                        scale_id=r.get("scale_id"),
                        value=r.get("value"),
                        date=r["date"],
                        match="exact",
                        similarity=None,
                        observation_weight=strength,
                        contribution=0,
                        shared_by=len(supported[key_id]),
                    )
                )
            direct = trace["bonus"][0, j].item()
            rows.append(
                SkillRow(
                    basis=Basis(
                        skills=direct,
                        context=points[j].item(),
                        learned=scores[j].item() - direct - points[j].item(),
                    ),
                    family=family(code),
                    preparation=preparation(code),
                    context_points=points[j].item(),
                    rank=rank,
                    occupation=jobs[code],
                    score=scores[j].item(),
                    reasons=reasons,
                )
            )
    return SkillPreview(
        generation=snap.generation,
        checkpoint=checkpoint,
        candidates=len(d["codes"]),
        encoded=[d["nodes"][i]["name"] for i in found] if rows else [],
        context_used=[f"{role} · {label}" for (role, _), label in choices.items()] if rows else [],
        excluded=excluded,
        profile_strength=profile_strength(found, choices, counts, len(d["codes"])),
        suggestions=rows,
        source=snap.source,
        attribution=snap.attribution,
    )
