"""Local skill comparison. Never infer student proficiency from occupational ratings."""

from dataclasses import replace

from backend.app.repositories.catalogue import CatalogueUnavailable, Snapshot
from backend.app.schemas.gaps import GapAnalysis, SkillComparison, SkillEvidence
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.graph_service import RELATIONSHIPS, graph_from_snapshot
from backend.app.services.skill_normalizer import reported_mapping

SKILL_EDGES = {RELATIONSHIPS["essential_skills"], RELATIONSHIPS["transferable_skills"]}


def compare_skills(snapshot: Snapshot, occupation_id: str, profile: StudentProfile) -> GapAnalysis:
    # Build only this career's neighborhood, preserving graph IDs and global normalization.
    summary = next(item for item in snapshot.summaries if item.occupation_id == occupation_id)
    try:
        graph = graph_from_snapshot(replace(snapshot, summaries=(summary,)))
    except (OSError, ValueError, KeyError) as exc:
        raise CatalogueUnavailable("catalogue_corrupt") from exc

    from backend.app.services.software import identifier, key

    tools = {key(n["name"]): identifier(n) for n in graph.nodes if n["kind"] == "Software"}
    outside = []
    reports = {}
    unresolved = []
    for skill in profile.skills:
        tool = tools.get(key(skill.name))
        if tool and skill.canonical_element_id in (None, tool):
            outside.append(skill.name)
            continue
        mapping = reported_mapping(skill, snapshot.skill_concepts)
        if mapping.status != "exact":
            unresolved.append(mapping)
        else:
            reports.setdefault(mapping.canonical_element_id, set()).add(skill.possession)

    nodes = {node["uid"]: node for node in graph.nodes}
    comparisons = []
    observed = set()
    for edge in graph.relationships:
        props = edge["properties"]
        if (
            edge["type"] not in SKILL_EDGES
            or props["scale_id"] != "IM"
            or props["recommend_suppress"]
            or props["not_relevant"]
        ):
            continue
        node = nodes[edge["target_uid"]]
        element_id = node["element_id"]
        # The importer guarantees one importance observation per occupation and skill.
        if element_id in observed or not 1 <= props["value"] <= 5:
            raise CatalogueUnavailable("catalogue_corrupt")
        observed.add(element_id)
        answers = reports.get(element_id, set())
        basis = "unreported"
        if answers:
            basis = "self_reported" if len(answers) == 1 else "conflicting_reports"
        comparisons.append(
            SkillComparison(
                element_id=element_id,
                name=node["name"],
                description=node["description"],
                status=next(iter(answers)) if len(answers) == 1 else "unknown",
                basis=basis,
                evidence=SkillEvidence(
                    relationship=edge["type"],
                    edge_id=edge["uid"],
                    source_file=props["source_file"],
                    source_row=props["source_row"],
                    scale_id=props["scale_id"],
                    importance=props["value"],
                    date=props["date"],
                ),
            )
        )
    comparisons.sort(
        key=lambda row: (-row.evidence.importance, row.name.casefold(), row.element_id)
    )
    names = {concept.element_id: concept.name for concept in snapshot.skill_concepts}
    return GapAnalysis(
        occupation_id=occupation_id,
        title=summary.title,
        generation=snapshot.generation,
        graph_generation=graph.metadata["graph_generation"],
        source=snapshot.source,
        attribution=snapshot.attribution,
        comparisons=comparisons,
        unresolved=unresolved,
        outside_evidence=outside + [names[k] for k in reports if k not in observed],
    )
