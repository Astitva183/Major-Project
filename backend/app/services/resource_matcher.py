"""Local reviewed metadata only. No HTTP or student storage at request time."""

from datetime import UTC, datetime, timedelta
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from pydantic import TypeAdapter

from backend.app.core.config import PROJECT_ROOT
from backend.app.schemas.learning import Preferences, Resource

ROOT = PROJECT_ROOT / "data/resources"
REVIEWED = ROOT / "reviewed.json"
LOCAL = ROOT / "active.json"
RESOURCES = TypeAdapter(list[Resource])
MAX_AGE = timedelta(days=90)


def load_catalogue(path: Path, skill_ids: set[str]):
    rows = RESOURCES.validate_json(path.read_bytes())
    by_id = {}
    seen = set()
    for row in rows:
        parts = urlsplit(row.url)
        keys = {
            ("url", parts.netloc, parts.path.rstrip("/"), tuple(sorted(parse_qsl(parts.query)))),
            ("course", row.provider, row.title.casefold()),
        }
        if row.id in by_id:
            if row == by_id[row.id]:
                continue
            raise ValueError("Conflicting resource IDs")
        if keys & seen:
            raise ValueError("Duplicate course or URL under different IDs")
        if not set(row.skill_ids) <= skill_ids:
            raise ValueError("Unknown skill ID")
        seen.update(keys)
        by_id[row.id] = row
    return by_id


def dependency_order(resources, root):
    graph = {}
    pending = [root]
    while pending:
        key = pending.pop()
        if key in graph:
            continue
        graph[key] = resources[key].requires
        pending.extend(graph[key])
    return tuple(TopologicalSorter(graph).static_order())


def match(skill_id, resources, selected, preferences: Preferences, now: datetime):
    """Choose a complete, affordable chain. Already selected courses count once."""
    reasons = set()
    choices = []
    for row in resources.values():
        if skill_id not in row.skill_ids:
            continue
        try:
            order = dependency_order(resources, row.id)
        except CycleError:
            reasons.add("Prerequisite cycle")
            continue
        except KeyError:
            reasons.add("Missing prerequisite")
            continue
        chain = [resources[key] for key in order if key not in selected]
        if any(not is_current(r, now) for r in chain):
            reasons.add("Unavailable link or expired review")
            continue
        combined = [*selected.values(), *chain]
        if preferences.budget_inr is not None:
            if any(r.cost_inr is None for r in combined):
                reasons.add("Unknown cost")
                continue
            if sum(r.cost_inr for r in combined) > preferences.budget_inr:
                reasons.add("Above remaining budget")
                continue
        known = all(r.hours is not None for r in combined)
        hours = sum(r.hours or 0 for r in combined)
        capacity = (preferences.target_weeks or 0) * (preferences.weekly_hours or 0)
        fit = (0 if known and hours <= capacity else 1 if not known else 2) if capacity else 0
        types = preferences.preferred_types
        preference = types.index(row.kind) if row.kind in types else len(types)
        key = (bool(chain), fit, preference, not known, hours, len(chain), row.id)
        choices.append((key, row.id, chain))
    if not choices:
        return None, [], ", ".join(sorted(reasons)) or "No reviewed resource for this skill"
    _, key, chain = min(choices)
    return key, chain, None


def valid_ids(snapshot):
    return {s.element_id for s in snapshot.skill_concepts} | {
        s.element_id for group in getattr(snapshot, "software_concepts", {}).values() for s in group
    }


def current_catalogue(snapshot):
    return load_catalogue(LOCAL if LOCAL.exists() else REVIEWED, valid_ids(snapshot))


def utc_now():
    return datetime.now(UTC)


def is_current(row: Resource, now: datetime):
    return (
        row.verified_at is not None
        and row.reviewed_at <= row.verified_at <= now
        and now - row.reviewed_at <= MAX_AGE
    )
