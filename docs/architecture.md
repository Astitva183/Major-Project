# Application architecture

## Relevance comparison boundary

~~~mermaid
flowchart TD
  P[Confirmed skills and tools] --> J[Shared encoder and joint GCN–GMF]
  P --> H[Verified direct links]
  J --> Z[Standardized joint score]
  H --> E[Gated SK4 evidence]
  Z --> A[SK4 serving score]
  E --> A
  C[Reviewed context] --> A
  A --> R[One ranked list and inspection]
  R --> G[Retrieval, validated explanation, preparation and plans]
  H -.-> B[Offline bounded preparation]
  C -.-> D[Separate knowledge and direction]
  Z -.-> S[Offline candidate score]
  B --> S
  D --> S
  S --> M[Related occupation and SOC reranking]
  M --> T[Grouped evaluation only]
~~~

The [SK9 decision](skill_model/sk9/README.md) leaves the dashed research paths outside application imports. Explanations have no return edge to either score.

[Reliability audit](verification.md) · [Current data-flow diagrams](primary_methodology.md#two-stages-of-one-system). The backend constrains provider choices to the retrieved evidence set and verifies each complete selection locally. A rejected explanation or upstream outage leaves recommendations, preparation and learning plans available.

**Active architecture.** [Training and inference diagrams](primary_methodology.md#two-stages-of-one-system) show the skills path. The optional POST /recommendations/skills/inspect reuses the ordinary profile, origin check and scoring function. It verifies each displayed total and returns no-store mathematical diagnostics. The career context endpoint adds source-linked group education, training, experience and related jobs outside scoring.

[SK8 research architecture](skill_model/sk8/README.md#architecture-and-objective) uses typed graph means to generate both occupation vectors and combines normalized GCN and GMF interactions with scaled evidence. This offline experiment has no API route, startup dependency or effect on the SK4 ranking, explanations or plans.

[SK7 offline diagram and tensor equations](skill_model/sk7/README.md#architecture-and-objective) describe dynamic candidate construction, two shared occupation projections and a strict training split. The application continues to use the verified SK4 pipeline below.

[CC-SK6 offline architecture and tensor shapes](skill_model/sk6/README.md#architecture) show the shared 256-to-32 factor generator and supervised-only training panel. Only the GMF factor generator supports compatible unseen IDs. The complete GCN requires a known root. SK6 stays outside the application.

[CC-SK5 research architecture](skill_model/sk5/README.md#architecture-and-mathematics) moves context into both neural paths. It failed the adoption comparison and stays outside application imports.

## Primary route · CC-SK4

[Architecture diagram, graph projection and tensor operations](skill_model/sk4/README.md#architecture-and-equations). POST /recommendations/context performs optional local concept search. The student confirms the role, key and canonical text. POST /recommendations/skills computes the unchanged SK3 skill score plus a bounded context adjustment and returns one order. GET /careers/{occupation_id}/context supplies occupational preparation and tasks. A separate, generation-scoped v3 evidence index supports local citations. Gemini remains downstream. The deployed checkpoint is unchanged, the method identifier is cc-sk4-context.

## Earlier application · CC-SK3

[Data flow and tensors](skill_model/sk3/README.md#data-flow). Confirmed canonical inputs drive both neural branches and a lookup over 68,308 public observations. POST /recommendations/skills returns one stable order from a standardized joint score plus gated evidence. The SHA-256 checked model includes the frozen neural layers, learned evidence head and graph observations. The mapping and catalogue generation must match. No candidate filter, separate ranker service or automatic fallback is used. The concept-review API version stays unchanged. Source citations, account history and learning controls share the same occupation IDs. Previously saved scores may be on a different scale.

## Earlier candidate study

[CC-SK2 training diagram and tensors](skill_model/sk2/README.md#mathematical-implementation) describe the isolated development candidate. Its offline API exercise injected a local checkpoint for comparison only. CC-SK1 stayed deployed at that milestone.

[Historical SK1 end-to-end diagram](skill_model/objective_audit.md#demonstration-from-a-fictional-adult-profile). The optional supported lookup sends a single label to the local API. Candidates never enter CC-SK1 until the student supplies a canonical choice and positive possession. Source comparisons expose separate general and software evidence. Only explicit choices add software goals to the same planner.

## Historical CC-SK1 application

[Original model and data-flow diagram](skill_model/README.md#data-flow). ProfilePage → ResultsPage → SkillResults → POST /recommendations/skills → [verified local inference](../backend/app/services/ranking/skills.py). The payload is the validated profile with résumé notes removed. The output names the encoded and omitted terms, catalogue generation and checkpoint digest. The API sorts raw logits before joining independent O*NET overlaps. History and optional explanation recompute the selected strategy. No simulator, academic response, semantic mapping or provider is needed to rank. Only a user choosing a comparison can invoke the older endpoints.

## Historical ranking designs

The diagrams and API descriptions below preserve prior versions. The research registry default only applies inside comparisons.

## Profile-first application

```mermaid
flowchart LR
  A[Review résumé or enter profile] --> B[Canonical skills and study context]
  B --> C[Semantic O*NET paths]
  C --> D[Profile ranking]
  D --> E[Wider results]
  D --> H[Intersection and midrank fusion]
  Q[Complete optional questionnaire] --> G[Frozen GCN–GMF]
  G --> H
  E --> R[Career details]
  H --> R
  R --> T[Verified evidence and optional Gemini]
  R --> S[Skills and roadmap]
```

[Policy, data flow and verified numbers](profile_guidance.md). The ordinary endpoint accepts a profile without answers. The catalogue and local semantic index are required for ranking. Use the wider view if the optional checkpoint is missing.

## Frozen interest component

The [neural execution ledger](methodology_audit.md#1-executed-architecture) describes the optional interest component. Fixed Word2Vec-initialized TransE features and sampled indices feed two layers sharing a student projection with GMF. No predicted link enters the fact store.

## Occupation cold start research only

```mermaid
flowchart LR
  A[Six scores and six flags] --> P[32 student coordinates]
  O[Typed public observations] --> M[32 coordinates per message]
  P --> H[Student conditioned attention]
  M --> H
  M --> G[Valid mean then shared affine and tanh]
  G --> I[Inductive factor product]
  P --> I
  P --> C[Context product]
  H --> C
  C --> J[64 coordinates]
  I --> J
  J --> S[Shared scalar head and four ordinal cuts]
  S --> R[Rank eight unseen occupations]
```

The [inductive experiment](cold_start/README.md) derives both products from available content and student features. It has no occupation lookup or per-job intercept. The released application below uses the 48-job factor table and job intercepts for the main model. It never calls the inductive runner. The recorded coverage check does not expand the application's learned panel.

## Research comparison registry

Only the weighted row below contributes optional neural predictions to guidance. Other methods require an explicit comparison request. The offline cold-start experiment has no API route.

| Request strategy | Frozen computation at seed 42 |
|---|---|
| `joint_kg_sum`, `joint_kg_concat`, `joint_kg_neighbor` | Word2Vec-initialized TransE, two sampled layers, concatenated products |
| **`joint_kg_weighted` (default)** | Sum with equal vector weights before the head |
| `joint_kg_generated` | Sum with generated GMF factors and shared bias |
| `joint_ordinal` | Joint typed attention and GMF, single ordinal head, epoch 45 |
| `joint_combined` | Same architecture, equal ordinal and ranking **training loss**, epoch 61 |
| `gcn` and `gmf` | Historical optimized conventional GCN and independently trained GMF |
| `fusion` | Legacy score interpolation at its GMF-only endpoint |
| `combined` | Mean rank of legacy fusion and semantic evidence on their intersection |

## Unified career exploration

[Process diagram](figures/01-stack.svg) · [Student workflow](figures/02-journey.svg) · [Explanation sequence](figures/03-evidence.svg) · [Domain classes](figures/04-classes.svg)

Submit `profile` to `POST /recommendations/guidance` for profile matching. Adding a complete `answers` array selects hybrid mode. Partial arrays are omitted by the UI and rejected if sent directly. Both views return the top eight, counts, traceable reasons, method and generation. History and explanations recompute the relevant mode. Research comparisons retain the original `POST /recommendations/learned` contract described below.

The learned comparison API requires 60 integers in 1–7. Missing or invalid input returns 422. On demand it checks the private bundle digest and catalogue generation, loads the locked seed-42 predictor and verifies its graph and vectors. The joint checkpoint includes graph tensors and frozen training statistics. Each process caches fixed states. Student-conditioned contexts and attention are recomputed from each request. Each request checks the checkpoint digest, panel membership, 48 distinct codes, finite bounded predictions and, for the historical bundle, equality of fusion and GMF. Joint models expose a null scalar fusion coefficient. Incompatible artifacts return 503. The UI offers retry and browsing without substituting scores. Port 8011 serves the independent lab interface only.

Pure rankings use descending unrounded predicted interest with occupation code as tie-break. The semantic comparison uses full-catalogue specificity filtering, then restricts to supported codes before display limits and specialization grouping. Unmatched entries carry no semantic rank. A missing local text encoder can disable semantic comparisons while the frozen graph vectors remain usable. Among learned comparison strategies only `combined` requires semantic matching. It reranks the intersection in both orders and sorts by ascending mean position then code. An empty intersection yields no combined suggestions.

The response identifies method, seed, checkpoint digest, generation, panel and catalogue sizes, fusion coefficient, attribution and experimental status. Occupation IDs connect to existing details, skill comparison, plan, resources, bookmarks and progress. The server recomputes the selected result on explicit history saves and explanation requests. Only the latter can invoke Gemini after consent. [Storage boundaries](accounts.md) and [provider contract](gemini.md) apply.

## Research lab simulator

```mermaid
flowchart LR
  Reports[Published aggregates and SVGs] --> Lab[Research lab in React]
  Lab -->|Fictional simulation only| Local[Loopback service on 8011]
  Bundle[Private frozen safetensors] --> Local
  Graph[Public O*NET and MiniLM index] --> Local
  Local --> Encode[Key 60 items and compute six means]
  Encode --> GMF[GMF with both inputs]
  Encode --> GCN[GCN and graph-free control]
  Encode --> Base[Ridge and occupation means]
  GMF --> Fusion[Selected fusion equals GMF]
  Fusion --> View[48 occupation comparisons]
  GMF --> View
  GCN --> View
  Base --> View
```

Run `python -m scripts.start --research` to enable 8011. Without it the archived lab charts still work. The lab is lazy-loaded at `#research`. Its separate inference process loads its own copy of the historical frozen models used by the main API. The simulator has no connection to accounts, résumé parsing, the primary API, Gemini or participant records. Joint ranking runs in the primary API and standalone verification code. The [freeze and demonstration guide](research_demo.md) documents the offline replay boundary and the limits of the questionnaire.

## Student journey and trust boundaries

```mermaid
flowchart LR
  UI[React in tab memory] -->|Optional consent| Worker[Local PDF or DOCX worker]
  Worker --> Review[Student review]
  Review -->|Selected self-reports| UI
  UI -->|Validate and explore| API[FastAPI]
  API -->|60 answers| Model[Frozen weighted Sum]
  Model --> Results[48 ranked interests]
  API -->|Explicit research mode| Baselines[Comparison methods]
  Results --> Compare[Skill comparison]
  Compare --> Plan[Reviewed learning resources]

  UI -->|Sign in and opt in| Account[Private owner routes]
  Account --> DB[(SQLite)]
  Results -->|Optional adult consent| Check[Local evidence selection]
  Check -->|Public facts and categories| Gemini
  Gemini --> Validate[Validate selection and citations]
  Validate -->|Grounded text or abstention| UI
```

## Offline inputs and research separation

```mermaid
flowchart TD
  Archive[O*NET 31.0 ZIP] --> Catalogue[Verified generation]
  Catalogue --> Graph[Graph projection]
  Graph --> Neo[Optional Neo4j lab]
  Graph --> Emb[MiniLM label vectors]
  Catalogue --> Corpus[Evidence passages]
  Corpus --> Chroma[Local Chroma index]
  Catalogue --> Skills[Canonical skills]
  Skills --> Eval[Offline extraction evaluator]
  Private[Permissioned documents and independent annotations] --> Eval
  Eval --> Reports[Aggregate private reports]
  Study[Separate approved career judgments] --> Splits[Student-disjoint splits]
  Splits -. approval and evidence required .-> Training[GCN and GMF blocked]
```

No account, upload or dashboard feedback feeds either study automatically.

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

## Scope

Graph ranking, evidence retrieval, grounded explanations, comparisons and roadmaps
are independently invoked. A provider outage leaves ranking available. Profile matching is primary. The frozen weighted model is optional.

## Implemented offline data boundary

`scripts/import_onet.py` reads the pinned official O*NET 31.0 archive and validates nine selected tables into a local, versioned catalogue, element/scale references, manifest and coverage report. It is never imported by application startup. It performs no downloads, student processing, graph writes or ranking. [Import contract](occupation_import.md).

React browse/detail -> typed GET client -> career routes -> lazy `CatalogueRepository` -> CURRENT manifest/checksums/schema -> cached sorted summaries and byte offsets -> one-record detail seek. List searches inspect only cached title/code summaries. Full relationships are validated once when indexing; the MVP also retains eligible text facts for preview matching, without retaining all relationship statistics. Each process builds its own index; generation/file changes invalidate it. Health is liveness, not catalogue readiness. [Read-only contracts and errors](career_browsing.md).

## Implemented exploration boundary — 2026-10-12

Validated React profile in tab memory -> explicit exploration action -> typed POST `/recommendations/preview` -> existing StudentProfile validation -> deterministic lexical baseline -> cached source facts from the verified catalogue snapshot -> structured matches -> results -> existing career detail. Interest/activity and preparation factors remain separate. No student cache/storage, provider or model. Source-only feature/token indexing adds memory/initial-load work but avoids relationship-file scans on warm preview requests. [Full policy and contract](recommendation_preview.md).

## Occupational graph construction

The offline graph builder consumes a verified catalogue snapshot and preserves source observations in versioned occupation–skill/interest/activity/software edges. The separate [live Neo4j lab](neo4j_lab.md) verified the import. Application ranking uses the in-memory graph or lexical matching. See [graph guide](knowledge_graph.md).

## Canonical skill mapping

The verified catalogue index also retains unique canonical skill labels and IDs. The stateless skill lookup API returns exact mappings or unresolved candidate suggestions; no student profile storage, ranking changes or external models. See [skill mapping](skill_normalization.md).

## Graph and semantic exploration

A separate explicit ranking endpoint traverses the same validated graph as the Neo4j importer. Optional local Sentence Transformer concept retrieval supplies semantic candidates through a versioned embedding index; graph paths and source rows explain counted contributions. No learned model, external generation, profile storage or fallback. See [semantic graph contract](semantic_graph_recommendations.md).

## Historical binary study and conventional baselines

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
recompute the selected preview and any separate contextual matches → join positive reasons with retrieved O*NET
observations or an exact public description for a learned result with no supported match → optional Gemini structured generation → exact claim validation →
local personalization and skill comparison → cited response.
Without either form of support, the explanation abstains. The ranker never consumes Gemini output. The SDK loads only on demand.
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
