# Intended architecture

## Implemented boundary

```text
React student form -> typed HTTP client -> FastAPI /profiles/validate
                                       -> Pydantic normalization -> response
```

This path is stateless. `/health`, `/profiles/validate`, `/careers` and `/careers/{occupation_id}` are registered application routes. FastAPI also exposes its documentation/schema routes. SQLite, Neo4j, Chroma, hosted Gemini, embeddings, and ML packages are neither imported nor contacted on startup. Configuration may mention them without creating clients.

The frontend collects optional education, subjects, interests, preferred activities, goals, self-reported skill possession/proficiency and work preferences, with no discipline or career whitelist. An omitted education block normalizes to unknown details. Skill absence requires an explicit `does_not_have_skill` statement; unprovided skills do not become gaps. A target jurisdiction is separate from preferred work locations, and India is a visible opt-in suggestion, not a server default. See the [profile contract](profile_gap_review.md).

In-memory state survives navigation within the tab, but not a reload. HTTP errors contain field locations and messages without echoing whole request bodies. Responses use `Cache-Control: no-store`. Operational logging excludes profile bodies and credentials. No persistence was added in the profile-semantics milestone.

## Planned responsibilities

- **SQLite repositories:** consented profiles and feedback; migrations, access controls, retention and deletion before persistence goes live. Python standard library is sufficient initially.
- **Skill normalizer:** resolve free text to versioned ontology identifiers with ambiguity and confidence; never convert unknown into confirmed skill.
- **Neo4j graph service:** catalogue-backed occupations, skills, subjects and education relationships, each with source provenance. Cross-disciplinary coverage must be measured.
- **Ranking baseline:** deterministic, explainable scoring with traceable feature contributions. Explicitly label missing information.
- **Learned ranking/router:** load only evaluated, versioned GCN/GMF/fusion artifacts from a manifest; explicit readiness and fallback policy, no fabricated output. Suitable student–career labels are a prerequisite.
- **Gap service:** distinguish assessed gaps from unknown skills; do not infer absence from omission.
- **Sentence Transformers:** offline catalogue/evidence embeddings with a pinned model and source manifest.
- **Chroma retrieval:** evidence retrieval with source URLs, timestamps, licensing and metadata filters; refuse unsupported statements.
- **Gemini explanations:** backend-hosted generation grounded in ranked results and retrieved evidence. It does not assign ranking scores. Cite evidence IDs, validate provenance and abstain when support is insufficient.
- **Resource matcher/learning plan:** verified resource links and prerequisites matched to evidenced needs and student constraints.
- **Résumé parser:** later, optional enrichment requiring upload validation and consent. Never an entry requirement.

## Planned flow

Catalogue import/validation -> graph -> baseline ranking -> gap assessment -> evidence retrieval -> grounded explanation -> verified resources -> learning plan. Independent evaluation gates learned rankers. Feedback is an observational signal, not automatically an unbiased training label.

Module placeholders are documentation only, have no router or runtime side effects, and are not imported by the live application. There is no recommendation endpoint until its behavior, dependencies, error handling and evaluation are real.

## Implemented offline data boundary

`scripts/import_onet.py` reads the pinned official O*NET 31.0 archive and validates nine selected tables into a local, versioned catalogue, element/scale references, manifest and coverage report. It is never imported by application startup. It performs no downloads, student processing, graph writes or ranking. [Import contract](occupation_import.md).

React browse/detail -> typed GET client -> career routes -> lazy `CatalogueRepository` -> CURRENT manifest/checksums/schema -> cached sorted summaries and byte offsets -> one-record detail seek. List searches inspect only cached title/code summaries. Full relationships are validated once when indexing and discarded from the index. Each process builds its own index; generation/file changes invalidate it. Health is liveness, not catalogue readiness. [Read-only contracts and errors](career_browsing.md).
