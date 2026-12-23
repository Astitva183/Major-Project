# Intended architecture

## Optional résumé boundary

The profile page sends a consented raw PDF or DOCX to the loopback
`POST /resumes/review` endpoint. A bounded stream feeds a short-lived
interpreter over pipes. Optional PDF, hardened XML and process-monitoring
dependencies load only on demand. The backend extracts section entries and
calls the existing catalogue skill normalizer. It returns proposals with line
numbers for transient review. There is no file store or profile write here.

The student selects and edits individual entries. React merges them into the
unsaved form atomically and invalidates prior results. A chosen concept ID
must match its name for lexical, graph, semantic graph, comparison and local
explanation matching. The roadmap uses the same comparison. Qualifications,
projects and certifications are separate bounded context lists omitted from
browser ranking requests. No eligibility or mastery inference is made.

Only the existing owner-scoped profile save writes confirmed data. SQLite
migration 3 adds skill source and optional canonical ID. Existing rows default
to ordinary self-reports. Review consent is separate from storage, Gemini
and research permissions. See [parser limits and workflow](resumes.md).

## Offline research boundary

The research steward produces disjoint development and controlled full
exports. Training accepts only the former. The evaluator checks catalogue,
study and checkpoint fingerprints and uses the shared pre-display lexical
and graph ordering functions. Human review consumes independent assessments,
local Chroma retrieval and frozen explanations. Neither evaluator reads
account storage or changes production scoring. See the
[study protocol](../evaluation/protocol.md).

## Student accounts and opt-in persistence

The React account provider bootstraps a cookie session separately from
anonymous clients. Only /account accepts credentialed CORS. The dashboard
reads owner-scoped data through FastAPI and the SQLite student repository.
Authentication, consent, record ownership and writes are checked inside
transactions. Argon2 verification and costly ranking and planning work run
outside write transactions. Saves recheck session and consent before commit.

Students own sessions, current consent decisions, a profile and saved items.
Skills and preferences reference the profile. Saved recommendation snapshots
use the server's matching result and generation, including source evidence
and embedding provenance where applicable. Saved plans must match a fresh
server computation. Progress references one resource per saved step.
The dashboard flags a plan as historical when its method, occupational
generation or included resource metadata changes, reviews expire or required
catalogues become unavailable. Historical snapshots hide course links.

Feedback references an owned snapshot. Cascades erase dependent records on
removal. Account data never enters model training or automatic recommendation
scoring. See [the API and privacy guide](accounts.md).

## Implemented boundary

```text
React student form -> typed HTTP client -> FastAPI /profiles/validate
                                       -> Pydantic normalization -> response
```

This path is stateless. `/health`, `/profiles/validate`, `/careers`, `/careers/{occupation_id}` and `/recommendations/preview` are registered application routes. FastAPI also exposes its documentation/schema routes. SQLite is opened only by private account operations. Neo4j, Chroma, hosted Gemini, embeddings, and ML packages are neither imported nor contacted on startup. Configuration may mention them without creating clients.

The frontend collects optional education, subjects, interests, preferred activities, goals, self-reported skill possession/proficiency and work preferences, with no discipline or career whitelist. An omitted education block normalizes to unknown details. Skill absence requires an explicit `does_not_have_skill` statement; unprovided skills do not become gaps. A target jurisdiction is separate from preferred work locations, and India is a visible opt-in suggestion, not a server default. See the [profile contract](profile_gap_review.md).

In-memory state survives navigation within the tab, but not a reload. HTTP errors contain field locations and messages without echoing whole request bodies. Responses use `Cache-Control: no-store`. Operational logging excludes profile bodies and credentials. No persistence was added in the profile-semantics milestone.

## Planned responsibilities

- **Skill normalizer:** resolve free text to versioned ontology identifiers with ambiguity and confidence; never convert unknown into confirmed skill.
- **Neo4j graph service:** catalogue-backed occupations, skills, subjects and education relationships, each with source provenance. Cross-disciplinary coverage must be measured.
- **Ranking baseline:** the lexical exploration baseline is implemented below; independent relevance evaluation and refinements remain planned.
- **Learned ranking/router:** load only evaluated, versioned GCN/GMF/fusion artifacts from a manifest; explicit readiness and fallback policy, no fabricated output. Suitable student–career labels are a prerequisite.
- **Gap service:** distinguish assessed gaps from unknown skills; do not infer absence from omission.
- **Sentence Transformers:** offline catalogue/evidence embeddings with a pinned model and source manifest.
- **Chroma retrieval:** evidence retrieval with source URLs, timestamps, licensing and metadata filters; refuse unsupported statements.
- **Gemini explanations:** backend-hosted generation grounded in ranked results and retrieved evidence. It does not assign ranking scores. Cite evidence IDs, validate provenance and abstain when support is insufficient.
- **Resource matcher/learning plan:** verified resource links and prerequisites matched to evidenced needs and student constraints.
- **Résumé parser:** later, optional enrichment requiring upload validation and consent. Never an entry requirement.

## Planned flow

Catalogue import/validation -> graph -> baseline ranking -> gap assessment -> evidence retrieval -> grounded explanation -> verified resources -> learning plan. Independent evaluation gates learned rankers. Feedback is an observational signal, not automatically an unbiased training label.

Remaining module placeholders are documentation only, have no router or runtime side effects, and are not imported by the live application. The implemented preview is an unvalidated exploration aid, not the future full recommendation/learning-plan system.

## Implemented offline data boundary

`scripts/import_onet.py` reads the pinned official O*NET 31.0 archive and validates nine selected tables into a local, versioned catalogue, element/scale references, manifest and coverage report. It is never imported by application startup. It performs no downloads, student processing, graph writes or ranking. [Import contract](occupation_import.md).

React browse/detail -> typed GET client -> career routes -> lazy `CatalogueRepository` -> CURRENT manifest/checksums/schema -> cached sorted summaries and byte offsets -> one-record detail seek. List searches inspect only cached title/code summaries. Full relationships are validated once when indexing; the MVP also retains eligible text facts for preview matching, without retaining all relationship statistics. Each process builds its own index; generation/file changes invalidate it. Health is liveness, not catalogue readiness. [Read-only contracts and errors](career_browsing.md).

## Implemented exploration boundary — 2026-10-12

Validated React profile in tab memory -> explicit exploration action -> typed POST `/recommendations/preview` -> existing StudentProfile validation -> deterministic lexical baseline -> cached source facts from the verified catalogue snapshot -> structured matches -> results -> existing career detail. Interest/activity and preparation factors remain separate. No student cache/storage, provider or model. Source-only feature/token indexing adds memory/initial-load work but avoids relationship-file scans on warm preview requests. Future graph, learned ranking, retrieval and generation responsibilities above remain planned. [Full policy and contract](recommendation_preview.md).

## Occupational graph construction

The offline graph builder consumes a verified catalogue snapshot and preserves source observations in versioned occupation–skill/interest/activity/software edges. The explicit Neo4j importer and generation-scoped query helper are implemented but not yet verified against a live database. Existing ranking remains lexical. See [graph guide](knowledge_graph.md).

## Canonical skill mapping

The verified catalogue index also retains unique canonical skill labels and IDs. The stateless skill lookup API returns exact mappings or unresolved candidate suggestions; no student profile storage, ranking changes or external models. See [skill mapping](skill_normalization.md).

## Graph and semantic exploration

A separate explicit ranking endpoint traverses the same validated graph as the Neo4j importer. Optional local Sentence Transformer concept retrieval supplies semantic candidates through a versioned embedding index; graph paths and source rows explain counted contributions. No learned model, external generation, profile storage or fallback. See [semantic graph contract](semantic_graph_recommendations.md).

## Offline learned model research

Public O*NET graph + pinned semantic concept index → graph tensors →
two-layer GCN occupation embeddings. The same fixed encoder yields profile
features for the GCN interaction head and feature-conditioned GMF.
Permissioned explicit judgments and preassigned student-disjoint splits
gate offline training. Validation selects checkpoints and fusion; independent
test evaluation is separate. See [learned model architecture](learned_models.md).
No Torch/PyG import or checkpoint load occurs on API startup.

## Evidence context (RAG retrieval)

Verified occupation facts → deterministic topic passages → local MiniLM
embeddings → career- and topic-filtered persistent Chroma retrieval →
canonical source verification → extractive evidence response with citations.
The optional UI panel runs separately from ranking, and no personal input
is indexed. Independent grounding evaluation remains pending. [Evidence contract and operations](evidence_retrieval.md).

## Consent-based explanation flow

React result → explicit adult consent → POST /recommendations/explain →
recompute the selected preview → join positive reasons with retrieved O*NET
observations → optional Gemini structured generation → exact claim validation →
local personalization and skill comparison → cited response.
The ranker never consumes model output. The SDK loads only on demand.
[Data boundary and failure handling](gemini.md).

## Standalone skill comparison

Recommendation or career detail → validated skills and source generation →
`POST /careers/{occupation_id}/skill-gaps` → verified catalogue and one
occupation's in-memory graph neighborhood → exact canonical skill mapping →
cited comparisons and ordered learning candidate IDs. This path has no
ranking, provider, vector index or storage dependency. See the
[skill comparison contract](skill_gaps.md).

## Personalized roadmap

Career selection → local skill comparison → student confirmation or custom
goals → POST /careers/{occupation_id}/roadmap → recomputed comparison →
reviewed resource matching and prerequisite ordering → cited goals,
practice milestones and optional study estimates. Request processing is
stateless and independent of ranking, vector retrieval and Gemini. Provider
access occurs only in the offline importer or when a student follows a link.
See [contracts and policy](learning_plans.md).
