"""Prespecified student cold-start groups, all without resumes."""

from backend.app.services.ranking.baseline import profile_inputs


def cohorts(profile):
    yield "all_unseen_students"
    supplied, _, _ = profile_inputs(profile)
    if len(supplied) <= 1:
        yield "single_or_sparse_input"
    if not any(s.possession == "has_skill" for s in profile.skills):
        yield "no_declared_possession"
    if not profile.skills or all(s.possession == "unknown" for s in profile.skills):
        yield "unknown_or_unreported_skills"
