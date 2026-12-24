"""Deterministic source-backed lexical preview. No student state is retained."""

from backend.app.repositories.occupation_facts import label_key, raw_tokens, tokens
from backend.app.schemas.preview import (
    InputNotice,
    MatchReason,
    PreviewSuggestion,
    RankingFactors,
    RecommendationPreview,
)

# Whole-input aliases only; these do not infer additional student facts.
ALIASES = {
    "helping people": ("patient care", "social service"),
    "visual storytelling": ("illustration", "graphic design"),
    "sustainable farming": ("agriculture", "farm"),
    "working with animals": ("animal",),
}
NEGATIONS = {"not", "no", "never", "dislike", "hate", "avoid", "don", "dont", "without"}


def alternatives(text):
    raw = raw_tokens(text)
    if NEGATIONS.intersection(raw):
        return [], "negated_or_ambiguous"
    result = [(text, tokens(text), "all_tokens")]
    result.extend(
        (alias, tokens(alias), "explicit_alias") for alias in ALIASES.get(" ".join(raw), ())
    )
    result = [item for item in result if item[1]]
    return result, None if result else "too_broad"


def profile_inputs(profile, *, skills_first=False):
    positives, absences, notices, seen = [], [], [], set()
    preparation = ["skills", "subjects"] if skills_first else ["subjects", "skills"]
    for field in ["interests", "preferred_activities", *preparation]:
        for item in getattr(profile, field):
            text = item.name if field == "skills" else item
            if field == "skills" and item.possession != "has_skill":
                reason = "unknown_skill" if item.possession == "unknown" else "reported_absence"
                notices.append(InputNotice(input_field=field, input_text=text, reason=reason))
                if item.possession == "does_not_have_skill":
                    options, _ = alternatives(text)
                    absences.append((field, text, options))
                continue
            options, issue = alternatives(text)
            axis = "alignment" if field in {"interests", "preferred_activities"} else "preparation"
            key = (axis, frozenset(option[1] for option in options))
            if not issue and key in seen:
                issue = "duplicate_term"
            if issue:
                notices.append(InputNotice(input_field=field, input_text=text, reason=issue))
            else:
                seen.add(key)
                positives.append((field, text, options))
    return positives, absences, notices


def best_match(occupation_id, facts, supplied, *, contribution=True, selected=None):
    field, text, options = supplied
    best = None
    for fact in facts:
        if field == "skills" and fact.source_field not in {
            "essential_skills.name",
            "transferable_skills.name",
        }:
            continue
        if (
            field == "skills"
            and selected is not None
            and (fact.element_id != selected or label_key(fact.text) != label_key(text))
        ):
            continue
        for term, words, method in options:
            if words <= fact.words and (best is None or fact.points > best.contribution):
                best = MatchReason(
                    occupation_id=occupation_id,
                    input_field=field,
                    input_text=text,
                    matched_term=term,
                    matched_tokens=sorted(words),
                    match_method=method,
                    fact_text=fact.text,
                    source_field=fact.source_field,
                    source_file=fact.source_file,
                    source_row=fact.source_row,
                    element_id=fact.element_id,
                    date=fact.date,
                    scale_id=fact.scale_id,
                    value=fact.value,
                    contribution=fact.points,
                )
    if best and not contribution:
        best.contribution = 0
    return best


def preview(profile, repository):
    supplied, absences, notices = profile_inputs(profile)
    if not supplied:
        return RecommendationPreview(
            status="insufficient_information",
            suggestions=[],
            matched_occupation_count=0,
            input_notices=notices,
            source=None,
            generation=None,
            attribution=None,
            message="Add a topic you enjoy, an activity, a studied subject or a skill you say you "
            "have, then try again. You can also browse careers without a profile.",
        )
    snapshot = repository.snapshot()
    chosen = {s.name: s.canonical_element_id for s in profile.skills}
    distinct, candidates, discriminating, ready = lexical_order(snapshot, supplied, notices, chosen)
    suggestions = distinct[:8] if ready else []
    for rank, item in enumerate(suggestions, 1):
        item.rank = rank
        for absence in absences:
            context = best_match(
                item.occupation.occupation_id,
                snapshot.facts[item.occupation.occupation_id],
                absence,
                contribution=False,
                selected=chosen.get(absence[1]),
            )
            if context:
                item.reported_absence_context.append(context)
    return RecommendationPreview(
        status="ready" if ready else "insufficient_information",
        suggestions=suggestions,
        matched_occupation_count=len(candidates),
        input_notices=notices,
        source=snapshot.source,
        generation=snapshot.generation,
        attribution=snapshot.attribution,
        message=(
            "Initial exploration based on your responses and sourced occupation information. "
            "This is not validated career suitability or a prediction of success."
            if ready
            else "The inputs are too widely shared for a useful preview. Add a more specific "
            "topic or activity, or browse careers."
            if len(distinct) >= 5 and not discriminating
            else "Fewer than five distinct occupation families have supported matches. "
            "Try short, specific topics "
            "or activities, add another subject, or browse careers. We have not filled the "
            "list with generic suggestions."
        ),
    )


def lexical_order(snapshot, supplied, notices, chosen=None):
    """Shared full order before the UI limit. Apply the same sufficiency rule offline."""
    chosen = chosen or {}
    candidates, match_counts = [], [0] * len(supplied)
    for occupation in snapshot.summaries:
        alignment, preparation = [], []
        facts = snapshot.facts[occupation.occupation_id]
        for index, term in enumerate(supplied):
            match = best_match(occupation.occupation_id, facts, term, selected=chosen.get(term[1]))
            if match:
                match_counts[index] += 1
                target = (
                    alignment if term[0] in {"interests", "preferred_activities"} else preparation
                )
                target.append(match)
        if not alignment and not preparation:
            continue
        candidates.append(
            PreviewSuggestion(
                occupation=occupation,
                rank=1,
                interest_alignment=alignment,
                existing_preparation=preparation,
                reported_absence_context=[],
                ranking_factors=RankingFactors(
                    interest_alignment=sum(item.contribution for item in alignment),
                    existing_preparation=sum(item.contribution for item in preparation),
                ),
            )
        )
    for index, term in enumerate(supplied):
        if not match_counts[index]:
            notices.append(
                InputNotice(input_field=term[0], input_text=term[1], reason="no_supported_match")
            )
        elif match_counts[index] > len(snapshot.summaries) / 2:
            notices.append(
                InputNotice(input_field=term[0], input_text=term[1], reason="broad_match")
            )
    candidates.sort(
        key=lambda item: (
            -item.ranking_factors.interest_alignment,
            -item.ranking_factors.existing_preparation,
            item.occupation.title.casefold(),
            item.occupation.occupation_id,
        )
    )
    discriminating = any(0 < count <= len(snapshot.summaries) / 2 for count in match_counts)
    # Specializations share the six-digit O*NET-SOC base before the dot.
    # Keep the strongest representative, preserving the existing deterministic
    # order. This is presentation diversity, not a claim of semantic coverage.
    representatives = {}
    for candidate in candidates:
        base = candidate.occupation.occupation_id.split(".")[0]
        previous = representatives.get(base)
        if previous is None or (
            candidate.ranking_factors == previous.ranking_factors
            and candidate.occupation.occupation_id.endswith(".00")
        ):
            representatives[base] = candidate
    distinct = [
        candidate
        for candidate in candidates
        if representatives[candidate.occupation.occupation_id.split(".")[0]] is candidate
    ]
    ready = len(distinct) >= 5 and discriminating
    return distinct, candidates, discriminating, ready
