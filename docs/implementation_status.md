# Implementation status

Milestones 1–3: **runnable foundation, profile semantics and offline occupation import implemented** (2026-10-11). Read this file before changing code. The application still validates profiles only.

## Provisional product assumptions

- Initial audience: undergraduate students across disciplines. This is provisional, not an API eligibility restriction or an inferred education level.
- Initial target for future pathway guidance: India, also provisional. The form visibly suggests India through a “Use India” button; students may choose it, type another jurisdiction or leave the field unanswered. The backend never defaults an unanswered jurisdiction to India.

## Implemented

- Python package installable from the repository root; FastAPI application factory.
- `GET /health` liveness and `POST /profiles/validate` in-memory validation.
- Central environment settings, backend secrets, project-root paths, explicit development CORS.
- Bounded, extra-field-forbidding Pydantic education/profile, recommendation/evidence and feedback contracts.
- Whitespace cleanup and case-insensitive duplicate removal; conflicting duplicate skill levels are rejected. No inferred skills, proficiency or persistence claims.
- React/Vite/TypeScript profile form, typed API client, 12-second timeout, loading states, useful errors and normalized summary.
- Optional student skills/preferences, unknown proficiency, self-reported skill provenance; no required experience or résumé.
- Education can be omitted; level/field default to null and stage to `unknown`. `{}` is a valid incomplete profile, not proof of readiness for personalized recommendations.
- Skill `possession` distinguishes `has_skill`, `does_not_have_skill` and `unknown`. Omitted/empty skills stay unprovided. Only `has_skill` permits a non-unknown optional proficiency; conflicting assertions are rejected.
- Optional `preferred_activities` and `goals` lists added alongside interests; the form groups them in a collapsible section. Subjects describe study exposure, not mastery or interests.
- Optional `preferences.target_jurisdiction` is separate from preferred work locations. Null booleans stay unknown and explicit false stays negative.
- Frontend, backend, synthetic fixture and tests updated together. See [profile gap review](profile_gap_review.md) for the current contract, old-payload handling and migration assessment.
- ResultsPage, CareerDetailPage and LearningPlanPage clearly marked upcoming.
- Privacy-aware validation errors, no-store responses, Git exclusions and a single reviewed synthetic fixture.
- Backend regression tests and recorded live/browser/build verification (see `verification.md`).

## Planned, not implemented

- Non-US coverage validation and local educational/entry mapping; O*NET 31.0 occupational import itself is implemented.
- SQLite profile/feedback persistence, consent, authentication, retention and deletion.
- Neo4j schema/import/query; canonical skill normalization.
- Embeddings, Chroma indexing/retrieval, evidence refresh and citations.
- Ranking baselines, GCN, GMF, fusion, routing and model manifests.
- Suitable student–career labels and independent model evaluation.
- Hosted Gemini grounded explanations, verified resources and learning plans.
- Résumé parsing; optional throughout.
- Career/recommendation/resource/feedback/résumé API routes.
- Deployment, production security and observability.

Schemas and future module files do not imply those features work. There are no career recommendations, trained models, benchmark results, student datasets or paid integrations in this repository.

## Compatibility and verification

The endpoint and unsaved response envelope are unchanged. A legacy rated skill without possession now receives 422 rather than an inferred possession claim. Legacy name-only/unknown-proficiency skills remain accepted as unknown. The old frontend may send its preselected `studying` value as an explicit answer; serve the updated client with the backend and ask students to review any reused old payload. No profile storage exists in this checkout, and the configured profile database does not exist; no data migration was needed.

The profile-semantics test/build/browser evidence is recorded separately in [verification](verification.md). Only health and profile validation routes are registered. Optional integrations and ranking remain unimplemented. Planned output schema classes exist, but their features and factor/provenance design are unfinished.

## Remaining decisions / next milestone

O*NET 31.0 is now the pinned occupational-fact source. Import integrity and SOC-group coverage are recorded; suitability for the provisional India pathway context and pilot discipline coverage still require review. Identify sources for India-specific educational/entry pathways without assuming the occupation catalogue supplies them.

Ranking objective, signal sufficiency, factors/weights, missing-data policy and score presentation remain open; the product draft's interest-led ordering is a proposal, not implemented behavior. Suitable student–career labels, independent evaluation and academic proposal/supervisor requirements must be established before committing to GCN/GMF experiments. Do not combine catalogue import, ranking and training into this profile milestone.

## Offline occupation import - 2026-10-11

Implemented `python -m scripts.import_onet --retrieved-at YYYY-MM-DD` using Python standard library only. It checks the pinned full-release ZIP, exact selected text schemas, required fields, duplicate IDs/relationships, occupation/element/scale references, finite ratings/ranges, flags and dates. It retains source observations and explicit nulls, publishes immutable complete generations and an atomic CURRENT pointer, and emits manifest/coverage or failure diagnostics. Same inputs and importer reuse identical output. Raw/source/generated data remain ignored. Reviewed synthetic fixtures are in `backend/tests/fixtures`.

Full release: 1,016 occupations; all rows from nine selected tables imported; zero validation failures. See [commands, exact release, counts, exclusions and source caveats](occupation_import.md), and [verification](verification.md). No profile schema, frontend, application route, ranking, graph, model or deployment changes. The application does not load the catalogue at startup.
