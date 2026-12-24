"""Source-backed graph traversal with optional local semantic concept retrieval."""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from backend.app.repositories.catalogue import CatalogueUnavailable
from backend.app.repositories.occupation_facts import label_key, tokens
from backend.app.schemas.graph_preview import GraphPreview, GraphReason, GraphSuggestion
from backend.app.schemas.preview import InputNotice
from backend.app.services.embeddings import local_encoder, read_index
from backend.app.services.graph_service import graph_from_snapshot
from backend.app.services.ranking.baseline import profile_inputs

MIN_SIMILARITY = 0.55
MAX_CONCEPTS = 5


@dataclass(frozen=True)
class GraphIndex:
    graph: object
    nodes: dict
    incoming: dict
    label_keys: dict
    label_tokens: dict

    @classmethod
    def build(cls, graph):
        incoming = defaultdict(list)
        nodes = {node["uid"]: node for node in graph.nodes}
        for edge in graph.relationships:
            props = edge["properties"]
            if props.get("recommend_suppress") is True or props.get("not_relevant") is True:
                continue
            # Rating values gate observations; incompatible scales are never added together.
            if edge["type"] != "USES_SOFTWARE":
                scale, minimum = ("OI", 4) if "INTEREST" in edge["type"] else ("IM", 3)
                if props.get("scale_id") != scale or props.get("value", 0) < minimum:
                    continue
            incoming[edge["target_uid"]].append(edge)
        labels = {uid: node["name"] for uid, node in nodes.items() if "name" in node}
        return cls(
            graph,
            nodes,
            dict(incoming),
            {uid: label_key(name) for uid, name in labels.items()},
            {uid: tokens(name) for uid, name in labels.items()},
        )


@lru_cache(maxsize=1)
def _graph_index(repository, generation):
    snapshot = repository.snapshot()
    if snapshot.generation != generation:
        raise CatalogueUnavailable("catalogue_corrupt")
    try:
        return GraphIndex.build(graph_from_snapshot(snapshot))
    except (OSError, ValueError, KeyError) as exc:
        raise CatalogueUnavailable("catalogue_corrupt") from exc


def _concepts(term, graph_index, semantic_scores, selected=None):
    field, text, options = term
    result = []
    query = label_key(text)
    if field == "skills" and selected is not None:
        return [
            (1.0, uid, "exact", None)
            for uid in graph_index.incoming
            if graph_index.nodes[uid]["kind"] == "Skill"
            and graph_index.nodes[uid]["element_id"] == selected
            and graph_index.label_keys[uid] == query
        ]
    if field == "skills":
        exact = [
            node
            for node in graph_index.nodes.values()
            if node["kind"] in {"Skill", "Software"}
            and graph_index.label_keys[node["uid"]] == query
        ]
        if len(exact) != 1:
            return []
    for uid in graph_index.incoming:
        node = graph_index.nodes[uid]
        if field == "skills" and node["kind"] not in {"Skill", "Software"}:
            continue
        # Never infer possession of a semantically similar or broader skill.
        if query == graph_index.label_keys[uid]:
            result.append((1.0, uid, "exact", None))
        elif field != "skills" and node["kind"] != "Software":
            if any(words <= graph_index.label_tokens[uid] for _, words, _ in options):
                result.append((0.85, uid, "lexical", None))
            elif uid in semantic_scores and semantic_scores[uid] >= MIN_SIMILARITY:
                similarity = round(min(1.0, float(semantic_scores[uid])), 6)
                result.append((similarity, uid, "semantic", similarity))
    result.sort(key=lambda item: (-item[0], item[2] != "exact", item[1]))
    # Ambiguous exact reported skills must be clarified; do not pick an ID arbitrarily.
    if field == "skills" and len(result) != 1:
        return []
    return result[:MAX_CONCEPTS]


def graph_order(
    profile,
    snapshot,
    graph_index,
    *,
    embedding_index=None,
    encoder=None,
    panel=None,
    guidance=False,
):
    positives, _, notices = profile_inputs(profile, skills_first=guidance)
    semantic = embedding_index is not None
    semantic_inputs = [term[1] for term in positives if term[0] != "skills"]
    vectors = (
        embedding_index.similarities(encoder, semantic_inputs)
        if semantic and semantic_inputs
        else []
    )
    semantic_rows = iter(vectors)
    matches = defaultdict(list)
    chosen = {s.name: s.canonical_element_id for s in profile.skills}
    for term in positives:
        field, text, _ = term
        scores = (
            dict(zip(embedding_index.uids, next(semantic_rows), strict=True))
            if semantic and field != "skills"
            else {}
        )
        best = {}
        for strength, uid, method, similarity in _concepts(
            term, graph_index, scores, chosen.get(text)
        ):
            node = graph_index.nodes[uid]
            for edge in graph_index.incoming[uid]:
                occupation = graph_index.nodes[edge["source_uid"]]["occupation_id"]
                props = edge["properties"]
                # Normalize each approved rating within its own source scale.
                maximum = {"OI": 7.0, "IM": 5.0}.get(props.get("scale_id"))
                observation_weight = min(1.0, props["value"] / maximum) if maximum else 1.0
                contribution = round(strength * observation_weight, 6)
                reason = GraphReason(
                    occupation_id=occupation,
                    input_field=field,
                    input_text=text,
                    node_uid=uid,
                    node_kind=node["kind"],
                    node_name=node["name"],
                    element_id=node["element_id"],
                    relationship=edge["type"],
                    source_file=props["source_file"],
                    source_row=props["source_row"],
                    scale_id=props.get("scale_id"),
                    value=props.get("value"),
                    date=props.get("date"),
                    match=method,
                    similarity=similarity,
                    observation_weight=round(observation_weight, 6),
                    contribution=contribution,
                )
                previous = best.get(occupation)
                if previous is None or contribution > previous.contribution:
                    best[occupation] = reason
        if not best or len(best) > len(snapshot.summaries) / 2:
            notices.append(
                InputNotice(
                    input_field=field,
                    input_text=text,
                    reason="broad_match" if best else "no_supported_match",
                )
            )
            continue
        for occupation, reason in best.items():
            matches[occupation].append(reason)
    suggestions = []
    summaries = {item.occupation_id: item for item in snapshot.summaries}
    for occupation, reasons in matches.items():
        # Keep catalogue-wide broadness checks. Restrict before specialization collapse.
        if panel is not None and occupation not in panel:
            continue
        if guidance:
            unique = {}
            for reason in reasons:
                priority = (reason.input_field == "skills", reason.contribution)
                if reason.node_uid not in unique or priority > unique[reason.node_uid][0]:
                    unique[reason.node_uid] = (priority, reason)
            reasons = [r for _, r in unique.values()]
        alignment = {"interests", "preferred_activities"}
        suggestions.append(
            GraphSuggestion(
                occupation=summaries[occupation],
                rank=1,
                interest_alignment=round(
                    sum(r.contribution for r in reasons if r.input_field in alignment), 6
                ),
                existing_preparation=round(
                    sum(r.contribution for r in reasons if r.input_field not in alignment), 6
                ),
                reasons=reasons,
            )
        )
    suggestions.sort(
        key=lambda row: (
            -row.interest_alignment,
            -row.existing_preparation,
            row.occupation.title.casefold(),
            row.occupation.occupation_id,
        )
    )
    if guidance or panel is not None:
        return suggestions, notices
    seen, distinct = set(), []
    for row in suggestions:
        base = row.occupation.occupation_id.split(".")[0]
        if base not in seen:
            seen.add(base)
            distinct.append(row)
    return distinct, notices


def rank_graph(profile, snapshot, graph_index, *, embedding_index=None, encoder=None):
    semantic = embedding_index is not None
    distinct, notices = graph_order(
        profile, snapshot, graph_index, embedding_index=embedding_index, encoder=encoder
    )
    distinct = distinct[:8]
    for rank, row in enumerate(distinct, 1):
        row.rank = rank
    return GraphPreview(
        status="ready" if distinct else "insufficient_information",
        method="semantic-graph-exploration-v1" if semantic else "graph-exploration-v1",
        graph_generation=graph_index.graph.metadata["graph_generation"],
        source=snapshot.source,
        attribution=snapshot.attribution,
        embedding_model=embedding_index.metadata["model_id"] if semantic else None,
        embedding_revision=embedding_index.metadata["model_revision"] if semantic else None,
        message=(
            "Source-linked career exploration, not validated suitability or a success prediction."
            if distinct
            else "No sufficiently specific graph connections found. "
            "Add more detail or browse careers."
        ),
        suggestions=distinct,
        input_notices=notices,
    )


def preview_graph(profile, repository, strategy, embedding_path):
    snapshot = repository.snapshot()
    index = _graph_index(repository, snapshot.generation)
    if strategy == "semantic_graph":
        embeddings = read_index(index.graph, embedding_path)
        return rank_graph(
            profile, snapshot, index, embedding_index=embeddings, encoder=local_encoder()
        )
    return rank_graph(profile, snapshot, index)
