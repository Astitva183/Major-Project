# Initial decisions and assumptions

1. **Scope:** student-first and multi-discipline. Education is free text rather than an IT-centric or country-specific enum. Undecided students may state that explicitly. Work experience, a résumé and identifying information are not required.
2. **Foundation only:** stateless validation precedes persistence and recommendations. Unknown information remains unknown; omitted lists are not claims of no skills. Skill declarations are `self_reported`, not externally confirmed.
3. **Frontend:** React + Vite + TypeScript, plain CSS, native labelled controls and simple hash navigation. No routing, state, UI or icon library is needed for four small pages. Provider secrets never use the `VITE_` prefix.
4. **Backend:** FastAPI + Pydantic v2, centralized Pydantic Settings and explicit origins. Paths are anchored to the source checkout. Development uses an editable install; a standalone deployment's path policy is a later decision.
5. **Persistence:** SQLite initially, via Python standard library. No database is created now. Privacy, consent, access and deletion precede adding writes.
6. **Graph/retrieval/generation:** Neo4j for relationships, Sentence Transformers for embeddings, Chroma for evidence, hosted Gemini for grounded explanations. These are planned dependencies, not infrastructure provisioned by this task.
7. **Scoring separation:** deterministic ranking comes before learned ranking; the LLM explains evidence but cannot supply or silently modify scores.
8. **Training:** PyTorch + PyTorch Geometric support future GCN/GMF experiments. Architectures, task definition, negative sampling and training objectives remain decisions contingent on suitable labels. A graph or catalogue alone cannot validate personalized recommendation accuracy.
9. **Dependencies:** foundation versions are exact and the working development environment is locked. Optional extras specify future ranges only and must be separately resolved/tested. Node 24 LTS is used because installed Node 18 does not meet [Vite's supported engine requirement](https://vite.dev/guide/).
10. **Catalogue:** the official O*NET 31.0 Database is now the pinned occupational-fact source for offline import. Its US scope, missingness and SOC-group breadth are documented; educational/Indian entry mappings remain unimplemented. It must not become a hard-coded exclusive list of careers.
11. **Validation semantics:** normalize whitespace and duplicate text only. Reject conflicting skill levels instead of choosing the higher value. Limits constrain accidental oversized inputs; production body limits/rate controls are a deployment milestone.

## Profile semantics milestone — 2026-10-11

- **Provisional focus:** undergraduate students across disciplines; India for future pathway guidance. Neither is a schema restriction or a student fact. Both remain subject to review.
- **Unknown-safe education:** education may be omitted, level/field are nullable, and the study-stage default is `unknown`. A valid incomplete profile does not imply enough information for ranking.
- **Explicit skill possession:** `has_skill`, `does_not_have_skill`, `unknown` are separate from optional proficiency. Only `has_skill` permits a rating; unknown/absent possession with a rating is rejected. Missing skills remain unprovided, and self-report never becomes external verification.
- **Optional exploration context:** interests, preferred activities and goals remain separate, bounded lists. No mandatory questionnaire, résumé, work history, or assessment score is introduced.
- **Jurisdiction:** nullable free text with a visible “Use India” suggestion. The student must choose/type a value; clearing leaves null. No inference from preferred locations or citizenship. Jurisdiction validation against sources is future work.
- **Compatibility:** preserve old literal education strings and explicit stage values; never reinterpret them silently. Legacy rated skills require explicit possession; see [compatibility and migration notes](profile_gap_review.md). No persisted profiles or database were found in this checkout before editing.
- **Scope:** still validation-only; existing recommendation/result schemas remain planned and need separate factor/provenance design. Interest-led ranking, suitable datasets, evaluation and GCN/GMF academic obligations remain unresolved.

## Occupation import milestone - 2026-10-11

Use the complete official 31.0 text ZIP with a project-recorded SHA-256; parse nine selected tables with the Python standard library. Validate actual text headers and dictionary reference semantics. Preserve occupational scales, flags, dates and nulls; never convert them to student assertions or Indian entry requirements. Publish complete immutable generations and an atomic CURRENT pointer; repeat identical imports without appending records. No new dependencies or application integrations. The archive-advertised text dictionary URL returned 404; the working versioned Excel dictionary plus direct TSV inspection are recorded in [occupation import](occupation_import.md).
