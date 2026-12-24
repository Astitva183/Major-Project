"""Deterministic planning from a freshly computed skill comparison."""

from math import ceil

from backend.app.schemas.learning import Objective, Roadmap, Step
from backend.app.services import resource_matcher
from backend.app.services.gap_service import compare_skills


class InvalidObjective(ValueError):
    pass


def build_plan(snapshot, code, payload):
    gaps = compare_skills(snapshot, code, payload.profile)
    available = [*gaps.comparisons, *gaps.technical]
    needs = gaps.learning_need_ids
    chosen = needs if payload.objective_ids is None else payload.objective_ids
    if len(set(chosen)) != len(chosen) or not set(chosen) <= {s.element_id for s in available}:
        raise InvalidObjective()
    preferences = payload.preferences
    resources = {}
    status = "insufficient_information"
    message = "Select at least one skill you want to practice. Unknown skills are not gaps."
    if not available:
        status = "insufficient_evidence"
        message = "No usable occupational skill or software evidence. Try another career."
    elif chosen:
        try:
            resources = resource_matcher.current_catalogue(snapshot)
        except (ValueError, OSError):
            pass
        status = "unavailable"
        message = "No matching verified resources. Review your budget or choose another objective."
        if not resources:
            message = "Resource catalogue unavailable. Ask the operator to verify the catalogue."

    selected = {}
    objectives = []
    now = resource_matcher.utc_now()
    for skill in available:
        if skill.element_id not in chosen:
            continue
        key, chain, issue = resource_matcher.match(
            skill.element_id, resources, selected, preferences, now
        )
        selected.update((row.id, row) for row in chain)
        objectives.append(
            Objective(
                skill=skill,
                basis="reported_need" if skill.element_id in needs else "student_choice",
                resource_id=key,
                issue=issue,
            )
        )
    steps = []
    hours = 0 if selected else None
    cost = 0 if selected else None
    for row in selected.values():
        hours = hours + row.hours if hours is not None and row.hours is not None else None
        cost = cost + row.cost_inr if cost is not None and row.cost_inr is not None else None
        steps.append(
            Step(
                resource=row,
                prerequisite_for=[r.id for r in selected.values() if row.id in r.requires],
                end_week=ceil(hours / preferences.weekly_hours)
                if hours and preferences.weekly_hours
                else None,
            )
        )
    timing = "unknown"
    if steps:
        status = "ready"
        message = "Check prerequisites first. Activities are practice suggestions."
        if any(o.issue for o in objectives):
            status = "partial"
            message = "Some objectives have no usable resource. Review the reasons below."
        if preferences.target_weeks and steps[-1].end_week:
            timing = (
                "within_target" if steps[-1].end_week <= preferences.target_weeks else "over_target"
            )
    return Roadmap(
        status=status,
        occupation_id=code,
        title=gaps.title,
        generation=gaps.generation,
        source=gaps.source,
        objectives=objectives,
        steps=steps,
        total_hours=hours,
        total_cost_inr=cost,
        timing=timing,
        message=message,
    )
