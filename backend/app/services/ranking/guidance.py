"""Profile evidence first. Never interpolate raw graph points and neural ratings."""

from collections import Counter, defaultdict

from backend.app.repositories.occupation_facts import label_key
from backend.app.schemas.guidance import GuidancePreview, GuidanceRow
from backend.app.schemas.learned import PRIMARY
from backend.app.schemas.preview import InputNotice
from backend.app.services.embeddings import local_encoder, read_index
from backend.app.services.ranking.graph import _graph_index, graph_order
from backend.app.services.ranking.learned import ModelUnavailable, infer_joint
from backend.app.services.skill_normalizer import reported_mapping


def confirmed_profile(profile, snapshot):
    """Reject conflicting spellings and stale IDs. Software requires an exact graph match."""
    statuses = defaultdict(set)
    for skill in profile.skills:
        statuses[label_key(skill.name)].add(skill.possession)
    accepted, notices = [], []
    for skill in profile.skills:
        if skill.possession != "has_skill":
            accepted.append(skill)
            continue
        mapping = reported_mapping(skill, snapshot.skill_concepts)
        if len(statuses[label_key(skill.name)]) > 1 or (
            mapping.status != "exact"
            and (
                skill.canonical_element_id
                or skill.source == "resume_self_reported"
                or mapping.status == "ambiguous"
            )
        ):
            notices.append(
                InputNotice(
                    input_field="skills", input_text=skill.name, reason="no_supported_match"
                )
            )
            continue
        accepted.append(
            skill.model_copy(update={"canonical_element_id": mapping.canonical_element_id})
        )
    subjects = list(profile.subjects)
    if profile.education.field_of_study:
        subjects.append(profile.education.field_of_study)
    return profile.model_copy(update={"skills": accepted, "subjects": subjects}), notices


def midranks(values):
    counts = Counter(values.values())
    offset, positions = 0, {}
    for value in sorted(counts, reverse=True):
        positions[value] = offset + (counts[value] + 1) / 2
        offset += counts[value]
    return {code: positions[value] for code, value in values.items()}


def rank(rows, ratings, percent):
    pool = {
        r.occupation.occupation_id: r
        for r in rows
        if ratings is None or r.occupation.occupation_id in ratings
    }
    points = {
        code: round(row.interest_alignment + row.existing_preparation, 6)
        for code, row in pool.items()
    }
    profile = midranks(points)
    interest = midranks({code: ratings[code] for code in pool}) if ratings is not None else {}
    costs = {
        code: int(2 * (percent * profile[code] + (100 - percent) * interest.get(code, 0)))
        for code in pool
    }
    ordered = sorted(pool, key=lambda c: (costs[c], -points[c], c))
    result = []
    for position, code in enumerate(ordered[:8], 1):
        index = None
        if ratings is not None:
            index = (
                1 if len(pool) == 1 else (200 * len(pool) - costs[code]) / (200 * (len(pool) - 1))
            )
        result.append(
            GuidanceRow(
                **pool[code].model_dump(exclude={"rank"}),
                rank=position,
                profile_points=points[code],
                profile_rank=profile[code],
                interest_rank=interest.get(code),
                rating=ratings[code] if ratings is not None else None,
                fusion_index=index,
            )
        )
    return result, len(pool)


def guidance(payload, state):
    snapshot = state.catalogue.snapshot()
    index = _graph_index(state.catalogue, snapshot.generation)
    vectors = read_index(index.graph, state.embedding_path)
    profile, notices = confirmed_profile(payload.profile, snapshot)
    rows, skipped = graph_order(
        profile, snapshot, index, embedding_index=vectors, encoder=local_encoder(), guidance=True
    )
    ratings, lock = None, {}
    hybrid = payload.answers is not None
    if hybrid:
        predictions, lock = infer_joint(PRIMARY, payload.answers, snapshot.generation)
        ratings = {r["code"]: r[PRIMARY] for r in predictions}
        if not ratings.keys() <= {s.occupation_id for s in snapshot.summaries}:
            raise ModelUnavailable
    percent = state.settings.guidance_profile_percent if hybrid else 100
    suggestions, count = rank(rows, ratings, percent)
    strategy = "hybrid" if hybrid else "profile"
    return GuidancePreview(
        strategy=strategy,
        method=f"{strategy}-v1-p{percent}",
        generation=snapshot.generation,
        graph_generation=index.graph.metadata["graph_generation"],
        embedding_model=vectors.metadata["model_id"],
        embedding_revision=vectors.metadata["model_revision"],
        source=snapshot.source,
        attribution=snapshot.attribution,
        catalogue_size=len(snapshot.summaries),
        supported=len(rows),
        candidates=count,
        profile_percent=percent,
        checkpoint=lock.get("sha256"),
        seed=lock.get("demo_seed"),
        suggestions=suggestions,
        input_notices=notices + skipped,
    )
