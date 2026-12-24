"""Recompute a suggestion locally. Only public facts and match categories leave."""

from backend.app.schemas.evidence import EvidenceRequest
from backend.app.schemas.explanations import Claim, Explanation
from backend.app.schemas.learned import LEARNED
from backend.app.schemas.preview import MatchReason
from backend.app.services import gemini
from backend.app.services.evidence_corpus import EvidenceUnavailable, public_facts
from backend.app.services.graph_service import GRAPH_SCHEMA
from backend.app.services.ranking.baseline import preview
from backend.app.services.ranking.graph import preview_graph
from backend.app.services.ranking.learned import learned_preview
from backend.app.services.retrieval import retrieve
from backend.app.services.skill_normalizer import reported_mapping

LABELS = {
    "field": "chosen study area",
    "subject": "studied subject",
    "knowledge": "reported knowledge area",
    "domain": "preferred domain",
    "career": "career goal",
    "learning": "learning objective",
    "interest": "chosen interest",
    "activity": "preferred task",
    "interests": "interest",
    "preferred_activities": "preferred activity",
    "skills": "self-reported skill",
    "subjects": "subject you studied",
}


def ranked_reasons(payload, state, snapshot):
    if payload.strategy == "skills_joint":
        from backend.app.services.ranking.skills import skills_preview

        if payload.answers is not None or payload.generation != snapshot.generation:
            raise gemini.GenerationError("stale")
        result = skills_preview(payload.profile, state)
        for item in result.suggestions:
            if (
                result.generation == payload.generation
                and item.occupation.occupation_id == payload.occupation_id
            ):
                return item.reasons
        raise gemini.GenerationError("stale")
    if payload.strategy in ("profile", "hybrid"):
        from backend.app.services.ranking.guidance import guidance

        if (payload.answers is not None) != (payload.strategy == "hybrid"):
            raise gemini.GenerationError("stale")
        result = guidance(payload, state)
        if result.generation == payload.generation == snapshot.generation:
            for row in result.suggestions:
                if row.occupation.occupation_id == payload.occupation_id:
                    return row.reasons
        raise gemini.GenerationError("stale")
    if payload.strategy in LEARNED:
        if not payload.answers or payload.generation != snapshot.generation:
            raise gemini.GenerationError("stale")
        result = learned_preview(payload, state, for_explanation=True)
        for item in result.suggestions:
            if (
                result.generation == snapshot.generation
                and item.occupation.occupation_id == payload.occupation_id
            ):
                return item.reasons
        raise gemini.GenerationError("stale")
    if payload.strategy == "lexical":
        result = preview(payload.profile, state.catalogue)
        generation = result.generation
        expected = snapshot.generation
    else:
        result = preview_graph(
            payload.profile, state.catalogue, payload.strategy, state.embedding_path
        )
        generation = result.graph_generation
        expected = f"{GRAPH_SCHEMA}:{snapshot.generation}"
    if generation == expected == payload.generation:
        for item in result.suggestions:
            if item.occupation.occupation_id == payload.occupation_id:
                if payload.strategy == "lexical":
                    return item.interest_alignment + item.existing_preparation
                return item.reasons
    raise gemini.GenerationError("stale")


def source_key(row):
    return row.source_file, row.source_row, row.element_id, row.scale_id, row.value, row.date


def supports(reason, fact):
    if source_key(reason) != source_key(fact):
        return False
    if isinstance(reason, MatchReason):
        return reason.source_field == fact.source_field and reason.fact_text == fact.text
    return reason.node_name == fact.text


def skill_context(profile, snapshot, facts):
    reports = {}
    for skill in profile.skills:
        mapping = reported_mapping(skill, snapshot.skill_concepts)
        if mapping.status == "exact":
            reports.setdefault(mapping.canonical_element_id, set()).add(skill.possession)
    claims = {}
    for fact, passage in facts:
        if passage.topic != "skills":
            continue
        status = reports.get(fact.element_id)
        if status == {"does_not_have_skill"}:
            kind = "reported_absence"
            message = "You said you do not have this skill. It may be worth exploring."
        elif status == {"has_skill"}:
            kind = "reported_skill"
            message = "You reported this skill. Your proficiency has not been verified."
        else:
            kind = "unknown"
            message = "Your experience with this skill is unclear. No gap can be inferred."
        claims.setdefault(kind, Claim(kind=kind, text=f"{fact.text} — {message}", citation=passage))
    return list(claims.values())


def compose(matches, title):
    options = [
        dict(
            reason_id=i,
            category=r.input_field if r else "occupation",
            quote=f.text,
            citation=p.evidence_id,
        )
        for i, (r, f, p) in enumerate(matches)
    ]
    return {"career": title, "matches": options}


def validate_claims(draft, matches, *, contextual=False):
    claims = []
    seen = set()
    for choice in draft.claims:
        i = choice.reason_id
        if i in seen:
            raise gemini.GenerationError("invalid", "duplicate")
        if not 0 <= i < len(matches):
            raise gemini.GenerationError("invalid", "reason_id")
        seen.add(i)
        reason, fact, passage = matches[i]
        if passage is None or choice.citation != passage.evidence_id:
            raise gemini.GenerationError("invalid", "citation")
        if fact is None or choice.quote != fact.text:
            raise gemini.GenerationError("invalid", "quote")
        if reason is None:
            if not contextual or choice.focus != "occupation":
                raise gemini.GenerationError("invalid", "focus")
            claims.append(
                Claim(
                    kind="reason",
                    text=f"O*NET describes this occupation as follows. {fact.text}",
                    citation=passage,
                )
            )
            continue
        alignment = reason.input_field in {
            "interests",
            "preferred_activities",
            "interest",
            "domain",
            "activity",
            "career",
            "learning",
        }
        focus = "interest" if alignment else "preparation"
        if choice.focus != focus:
            raise gemini.GenerationError("invalid", "focus")
        method = reason.match_method if isinstance(reason, MatchReason) else reason.match
        link = {
            "semantic": "linked by meaning",
            "explicit_alias": "matched through a wording variant",
        }.get(method, "matched")
        factor = "interest alignment" if alignment else "existing preparation"
        text = (
            f"Your {LABELS[reason.input_field]} “{reason.input_text}” was {link} to "
            f"“{choice.quote}” in O*NET. This contributed to {factor}."
        )
        if contextual:
            text = (
                f"Your {LABELS[reason.input_field]} “{reason.input_text}” was {link} to "
                f"“{choice.quote}” in O*NET. This is a separate source match."
            )
        if reason.input_field in {
            "field",
            "subject",
            "knowledge",
            "interest",
            "domain",
            "activity",
            "career",
            "learning",
        }:
            text = (
                f"Your {LABELS[reason.input_field]} matches an O*NET observation. "
                f"“{fact.text}” This does not establish proficiency or eligibility."
            )
        claims.append(Claim(kind="reason", text=text, citation=passage))
    return claims


def evidence_for(payload, state):
    """Reconstruct matched public evidence locally without loading provider credentials."""
    snapshot = state.catalogue.snapshot()
    reasons = ranked_reasons(payload, state, snapshot)
    code = payload.occupation_id
    facts = []
    generations = set()
    neural = payload.strategy == "skills_joint"
    topics = ["overview", "interests", "activities", "skills"]
    if neural:
        topics.insert(0, "software")
        if payload.profile.contexts:
            topics.extend(["knowledge", "detailed", "preparation"])
            reasons = sorted(reasons, key=lambda r: r.node_kind not in ("Knowledge", "DWA"))
    source = list(public_facts(snapshot, code)) if neural else snapshot.facts[code]
    for topic in topics:
        query = (
            next((r.node_name for r in reasons if r.node_kind == "Software"), None)
            if topic == "software"
            else None
        )
        if topic in ("knowledge", "detailed"):
            kind = "Knowledge" if topic == "knowledge" else "DWA"
            query = next((r.node_name[:120] for r in reasons if r.node_kind == kind), None)
        result = retrieve(
            snapshot, state.chroma_path, code, EvidenceRequest(topic=topic, limit=6, query=query)
        )
        generations.add(result.index_generation)
        if len(generations) != 1 or result.catalogue_generation != snapshot.generation:
            raise EvidenceUnavailable()
        for passage in result.passages:
            if passage.occupation_id != code or passage.topic != topic:
                raise EvidenceUnavailable()
            for ref in passage.references:
                for fact in source:
                    if (
                        source_key(ref) == source_key(fact)
                        and ref.source_field == fact.source_field
                    ):
                        facts.append((fact, passage))
    matches = [
        (r, f, p)
        for r in reasons
        for f, p in facts
        if (neural or r.contribution > 0) and supports(r, f)
    ][:12]
    if not matches and (neural or payload.strategy in LEARNED):
        # A public description may be cited without asserting any student alignment.
        matches = [
            (None, f, p)
            for f, p in facts
            if f.source_field == "description" and f.text == p.excerpt
        ][:1]
    if not matches:
        raise gemini.GenerationError("insufficient")
    return snapshot, facts, matches, generations.pop()


def explain(payload, state):
    settings = state.settings
    if (
        settings.llm_provider != "gemini"
        or not settings.llm_model.strip()
        or not settings.llm_api_key.get_secret_value().strip()
    ):
        raise gemini.GenerationError("unavailable")
    snapshot, facts, matches, generation = evidence_for(payload, state)
    code = payload.occupation_id
    context = compose(matches, matches[0][2].title)
    draft = gemini.generate(settings, context)
    claims = validate_claims(
        draft, matches, contextual=payload.strategy in LEARNED or payload.strategy == "skills_joint"
    )
    preparation = next(((f, p) for f, p in facts if f.source_field == "jobzone.name"), None)
    if preparation:
        f, p = preparation
        claims.append(
            Claim(
                kind="reason",
                text=f"{f.text}. Typical US preparation only. Eligibility is unassessed.",
                citation=p,
            )
        )
    claims.extend(skill_context(payload.profile, snapshot, facts))
    return Explanation(
        occupation_id=code,
        generation=payload.generation,
        index_generation=generation,
        claims=claims,
        source=snapshot.source,
        attribution=snapshot.attribution,
    )
