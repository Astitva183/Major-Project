# Evidence-based skill comparison

The response now includes a separate `technical` array for USES_SOFTWARE. Software ID = sw + category ID + SHA-256 of the source example, separated by colons. Each row carries the exact workplace example, category, graph edge, source row, possession, basis and reported sources. These rows do not carry IM ratings. Conflicting reports resolve to unknown. The response status and learning_need_ids retain their general-skill meaning. Software objectives require a student choice even when the general rating list is empty.

Open **Compare skills** in any recommendation or career detail. Validate a
profile first to personalize it. Browsing without a profile shows occupational
skills as unknown. Edit and revalidate to change your answers. The panel sends
only validated skills and the current generation to the backend when opened.
Nothing is saved. The comparison never invokes Gemini, Chroma, Neo4j, an
encoder or a recommendation strategy. It requires the [local O*NET
catalogue](occupation_import.md).

## API

`POST /careers/{occupation_id}/skill-gaps` takes JSON. For example, to
compare a fictional report with Registered Nurses, use occupation
`29-1141.00` and the following body.

```json
{
  "profile": {
    "skills": [
      {"name": "Active Listening", "possession": "has_skill"},
      {"name": "Writing", "possession": "does_not_have_skill"},
      {"name": "Speaking", "possession": "unknown"}
    ]
  }
}
```

The optional profile follows the [student contract](profile_gap_review.md).
An empty body object requests the occupational list without student reports.
The optional top-level `generation` accepts the catalogue generation or the
graph generation returned by the originating page. A mismatch returns 409.
Unknown career IDs return 404, invalid payloads 422 and unavailable or corrupt
catalogues 503. Responses use no-store.

## Evidence and interpretation

The service builds the chosen occupation's neighborhood using the existing
[graph builder](knowledge_graph.md) and globally verified skill concepts.
It reads HAS_ESSENTIAL_SKILL and HAS_TRANSFERABLE_SKILL importance (IM)
observations. Each comparison includes the element ID, skill name, source
definition when available, relationship, graph edge ID, original source file,
row, date and importance on the 1–5 scale. Source release, archive URL,
checksum, license and attribution are shared at response level. Suppressed,
not-relevant and level-only observations are excluded. Software examples
lack comparable importance ratings. No eligible observations yields HTTP 200
with `insufficient_evidence` and empty comparisons and priorities.

A [unique normalized exact name](skill_normalization.md) establishes a match.
An explicitly selected catalogue ID can resolve an ambiguous name only when
its current name also matches exactly. See [résumé review](resumes.md).
Stale IDs, approximate, unresolved ambiguous and unmatched names go to `unresolved`
for review. `outside_evidence` lists exact canonical names without a usable
rating for this career. Neither group proves absence. The comparison status
retains has_skill, does_not_have_skill or unknown. Its basis distinguishes
self_reported (including explicit uncertainty), unreported and conflicting_reports.
Conflicting canonical assertions stay unknown. Invalid duplicate profile
assertions fail the existing profile validation. Proficiency, subjects, goals
and interests never establish possession. No assessments or confirmed gaps
are available.

## Roadmap contract

For `occupational-skill-comparison-v1`, use the occupation ID and catalogue
generation together with `learning_need_ids`. These ordered canonical IDs
reference rows in `comparisons`. Only self-reported absences with IM ≥ 3
qualify, reusing the project's occupational evidence threshold. Sort by
descending importance, then case-insensitive label and ID. Lower ratings
remain visible separately. The threshold is an exploration policy. It has
not been evaluated as a learning sequence. An empty list says nothing about
readiness. Verify student priorities and resource evidence before building a
plan. Recompute after a profile or catalogue change.

O*NET describes US occupational observations. These ratings do not establish
student proficiency, mandatory qualifications or Indian eligibility.
