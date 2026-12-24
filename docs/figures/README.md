# Academic figure register

Use the CC-SK4 diagrams for submission. The [SK9 comparison](../architecture.md#relevance-comparison-boundary) is offline. The [interface captures](../frontend_audit.md) show earlier revisions.

[Deployed CC-SK4 training and serving diagrams](../primary_methodology.md#two-stages-of-one-system) · [Full fictional score decomposition](../skill_model/primary_trace.json)

[SK8 data flow](../skill_model/sk8/README.md#architecture-and-objective) · [Loss histories](../skill_model/sk8/loss.svg) · [Graded and masked comparisons](../skill_model/sk8/tables.md) · [Fictional traces](../skill_model/sk8/walk.json)

[CC-SK7 architecture](../skill_model/sk7/README.md#architecture-and-objective) · [Strict retrieval and curves](../skill_model/sk7/study.svg) · [Methods and SOC tables](../skill_model/sk7/tables.md) · [Six attribute-only traces](../skill_model/sk7/walk.json)

[CC-SK6 architecture](../skill_model/sk6/README.md#architecture) · [Seen and cold recovery and training curves](../skill_model/sk6/study.svg) · [Comparisons and functional probes](../skill_model/sk6/tables.md) · [Numerical walkthrough](../skill_model/sk6/README.md#numerical-walkthrough)

[CC-SK5 offline architecture](../skill_model/sk5/README.md#architecture-and-mathematics) · [Training losses and MRR](../skill_model/sk5/study.svg) · [Ablations, SOC and fictional pairs](../skill_model/sk5/tables.md)

[CC-SK4 system and graph](../skill_model/sk4/README.md#architecture-and-equations) · [Method and SOC tables](../skill_model/sk4/tables.md) · [Numerical traces](../skill_model/sk4/results.json) · [Citations and roadmap](../skill_model/sk4/workflow.json)

[Historical CC-SK3 architecture](../skill_model/sk3/README.md#data-flow) · [Numerical walkthrough](../skill_model/sk3/trace.json) · [Experimental tables](../skill_model/sk3/tables.md)

[CC-SK2 experimental architecture](../skill_model/sk2/README.md#mathematical-implementation) · [Training curves and masked comparisons](../skill_model/sk2/comparison.svg) · [Locked comparison and fictional cases](../skill_model/sk2/tables.md). The experimental architecture did not enter the application.

[Earlier full workflow including normalization, technical comparison and roadmap](../skill_model/objective_audit.md#demonstration-from-a-fictional-adult-profile).

**Original neural model** · [CC-SK1 graph and prediction data flow](../skill_model/README.md#data-flow) · [Training, validation and retrieval](../skill_model/comparison.svg) · [Numerical trace](../skill_model/trace.json)

## Historical figures

**Previous figures** · [Application architecture](../architecture.md#profile-first-application) · [Data flow and example](../profile_guidance.md#data-flow) · [Desktop](hybrid-desktop.png) · [Mobile](hybrid-mobile.png). Earlier UI plates predate profile-first guidance.

[Student workflow, verification and before/after captures](../frontend_audit.md). The guided questionnaire and current research dashboard supersede earlier interface screenshots. Frozen scoring is unchanged.

**Historical weighted-model reference.** [Executed methodology diagram](../methodology_audit.md#1-executed-architecture) and [primary frozen calculation](../methodology_audit.md#4-rehearsal-with-actual-parameters). Read earlier diagrams within their individual study boundaries.

**CC-KG1.** [Graph completion, propagation and fusion data flow](../methodology/joint/translation/README.md#relation-to-the-paper) and [Word2Vec, TransE and 12 student model loss curves](../methodology/joint/translation/loss.svg) accompany [public link and student results](../methodology/joint/translation/results.md). Graph test ranks and student validation rankings measure different tasks.

**Inductive research plates.** [Branch and head comparison](../architecture.md#occupation-cold-start-research-only), [fold isolation and tensor flow](../cold_start/README.md#design-and-information-boundary) and [paired NDCG@5 intervals and training curves](../cold_start/comparison.svg) accompany the [six-fold tables](../cold_start/results.md). These figures use eight unseen occupations per fold and 43 reused validation students. They are separate from the deployed local model diagrams below.

**Supplement after v1.0.0.** [Combined-loss means](../methodology/joint/supplement-scores.svg) and [paired contrasts](../methodology/joint/supplement-paired.svg) show exploratory validation only, with [tables and intervals](../methodology/joint/supplement.md).

**Historical MiniLM research plates.** Use the joint computation, forward-path comparison, gradients, curves and ablation contrasts linked below with the [technical captions and measurements](../methodology/joint/README.md). Curves and contrasts use the reused 43-person validation split. Figures 1–4 and 8–15 document application context and historical studies before joint integration. Figure 9 alone shows the original 44-person held-out results. Screenshots illustrate software behavior only.

[Conventional and joint paths](../methodology/joint/paths.svg) · [Gradient flow](../methodology/joint/backward.svg) · [Editable sources](../methodology/joint/supervisor.md#editable-diagram-sources)

[Joint model architecture](../methodology/joint/joint.svg) · [Training curves](../methodology/joint/curves.svg) · [Ablation contrasts](../methodology/joint/ablations.svg)

[Methodology supplement](../methodology/diagrams.md) includes five figures covering data lineage, edge projection, frozen inference, rank changes and a proposed joint experiment.

Use the numbered SVGs as scalable figures. Captions and editable Mermaid sources follow the index. Figures 1–8 describe the implementation. Figures 9–11 report measurements. Figures 12–15 are screenshots from local Chrome. No participant examples are shown.

| Figure | File | Suggested chapter |
|---|---|---|
| 1 | [Application architecture](01-stack.svg) | System design |
| 2 | [Student activity workflow](02-journey.svg) | Requirements |
| 3 | [UML sequence for grounded explanations](03-evidence.svg) | Implementation |
| 4 | [UML domain classes](04-classes.svg) | Design |
| 5 | [UML state machine for opt-in storage](05-consent.svg) | Privacy |
| 6 | [SQLite relationships](06-data.svg) and [exact migration DDL](schema.sql) | Database design |
| 7 | [O*NET graph schema](07-graph.svg) and [property definitions](../knowledge_graph.md#schema) | Knowledge representation |
| 8 | [Research workflow and split boundaries](08-study.svg) | Methodology |
| 9 | [Original test NDCG@10 with student intervals](09-held.svg) | Results, [source table](../../evaluation/scibs_results.md#held-out-comparison) |
| 10 | [Architecture comparison](../scibs_dev/comparison.svg) | Development validation |
| 11 | [Training and validation curves](../scibs_dev/curves.svg) | Optimization, [measurement definitions](../scibs_dev/README.md) |
| 12 | [Student landing page](home.png) | Interface |
| 13 | [Research dashboard](research.png) | Interface |
| 14 | [GCN explanation](gcn.png) | Demonstration |
| 15 | [Fictional shared-panel comparison](integration.png) | Integrated interface |

## 1. Process and data boundaries

Only an explicit Research lab simulation contacts port 8011. The main API serves the weighted checkpoint independently. The following archive diagram documents comparison paths. The optional Neo4j lab receives occupational data through an offline importer.

```mermaid
flowchart LR
 UI[React browser] --> API[FastAPI on 8000]
 API --> Parse[Isolated resume worker]
 API --> Rank[Research semantic or graph or lexical]
 API -->|Optional 60 answers| Models[Frozen interest models]
 Models --> Frozen
 Models --> Panel[48 supported occupations]
 Rank -->|Restricted semantic order| Shared[Shared matches only]
 Panel --> Shared
 Shared --> Average[Mean of ranks]
 Rank --> Cat[Verified O*NET files]
 API -->|Opt-in account| DB[(SQLite)]
 API --> Retrieve[Evidence checks]
 Retrieve --> Index[(Local Chroma)]
 Retrieve -->|Adult opt-in| Gemini[Gemini]
 UI -->|Fictional inputs| Sim[Research on 8011]
 Sim --> Frozen[Private checkpoints]
 Sim --> Cat
 Cat -->|Offline export| Neo[(Neo4j lab)]
```

## 2. Student activity workflow

An unmatched input leads to revision or browsing. Optional storage is available after consent.

```mermaid
flowchart TD
 Start([Open guide]) --> Choice{Start with}
 Choice -->|Browse| Detail[Occupation details]
 Choice -->|Manual| Form[Edit profile]
 Choice -->|Optional file| Parse[Local parsing and review]
 Parse -->|Confirm or discard| Form
 Form --> Validate{Valid profile}
 Validate -->|No| Form
 Validate -->|Yes| Method{Choose strategy}
 Method -->|Catalogue| Rank{Enough evidence}
 Method -->|Experimental| Complete{60 answers and frozen bundle}
 Complete -->|No| Form
 Complete -->|Yes| Panel[Rank 48 occupations]
 Panel --> Matches
 Panel -->|Optional| Both[Average ranks on shared matches]
 Both --> Rank
 Rank -->|No| Choice
 Rank -->|Yes| Matches[Review matches and sources]
 Matches --> Detail
 Detail --> Compare[Compare reported and unknown skills]
 Compare --> Plan[Choose goals and prepare roadmap]
 Plan -->|Account and storage consent| Track[Save and track progress]
```

## 3. Explanation sequence

Gemini selects among supported reasons. The server resolves the source and preserves the existing ordering. Questionnaire values, model scores and ranks stay local.

```mermaid
sequenceDiagram
 actor Student
 participant UI as Browser
 participant API as FastAPI
 participant Index as Local evidence
 participant LLM as Gemini
 Student->>UI: Opt in for one result
 UI->>API: Profile, code, strategy, version and consent
 API->>API: Recompute strategy and check occupation
 opt Learned strategy
 API->>API: Separate semantic paths from neural rating
 API->>API: Permit a supported public description alone
 end
 API->>Index: Retrieve canonical passages
 Index-->>API: Source references
 alt No usable evidence
 API-->>UI: Abstain
 else Evidence supported
 API->>LLM: Bounded public facts and categories
 LLM-->>API: Structured selection
 API->>API: Validate reason, quote, citation and focus
 API-->>UI: Cited explanation or safe error
 end
 UI-->>Student: Keep original matches available
```

## 4. Domain classes

Selected logical dependencies. Ownership in the graph refers to public source records only.

```mermaid
classDiagram
 class CatalogueRepository {
   snapshot()
   detail()
 }
 class Snapshot {
   generation
   summaries
   facts
   skill_concepts
 }
 class OccupationalGraph {
   nodes
   relationships
   report()
 }
 class StudentProfile {
   education
   interests
   skills
   preferences
 }
 class LearnedRequest {
   answers
   strategy
 }
 class LearnedPreview {
   checkpoint
   generation
   seed
   panel_size
 }
 class LearnedRow {
   rating
   rank
   model_rank
   semantic_rank
   mean_rank
 }
 LearnedRequest *-- StudentProfile
 LearnedRequest ..> LearnedPreview : frozen inference
 LearnedPreview *-- LearnedRow
 LearnedRow ..> Snapshot : occupation ID
 class ExplanationRequest {
   occupation_id
   generation
   strategy
   adult_consent
 }
 class Explanation {
   claims
   source
   index_generation
 }
 CatalogueRepository --> Snapshot : loads
 Snapshot ..> OccupationalGraph : projects
 ExplanationRequest *-- StudentProfile
 ExplanationRequest ..> Explanation : validated service
 Explanation ..> Snapshot : cites
```

## 5. Storage consent states

This models account policy. Signing out ends the session and leaves the selected storage policy in place.

```mermaid
stateDiagram-v2
 [*] --> Anonymous
 Anonymous --> Account: Register
 Account --> Storage: Consent
 Storage --> Storage: Save or update
 Storage --> Feedback: Separate permission
 Feedback --> Storage: Withdraw feedback
 Feedback --> Account: Withdraw storage
 Storage --> Account: Withdraw storage
 Account --> Deleted: Delete account
 Storage --> Deleted: Delete account
 Feedback --> Deleted: Delete account
 Deleted --> [*]
```

## 6. Account database

The standalone throttle table tracks request buckets. Composite owner and item keys bind progress and feedback to an owned snapshot. The SQL appendix contains the three migration bodies from the student repository, without any rows.

```mermaid
erDiagram
 students ||--o{ sessions : authenticates
 students ||--o{ consents : records
 students ||--o| profiles : owns
 profiles ||--o{ skills : declares
 profiles ||--o| preferences : includes
 students ||--o{ saved : saves
 saved ||--o{ progress : tracks
 saved ||--o{ feedback : receives
 students {
   int id PK
   text username UK
   text password_hash
 }
 saved {
   int id PK
   int owner FK
   text kind
   text generation
 }
 throttle {
   text bucket PK
   int until
   int attempts
 }
```

## 7. Occupational property graph

The full generation contains 10,050 entities and 251,592 observations. Each typed relationship retains its source locator. The research projection removes software and collapses duplicate endpoints.

```mermaid
flowchart LR
 O[Occupation] -->|HAS_CAREER_INTEREST| I[Interest]
 O -->|HAS_SPECIFIC_INTEREST| I
 O -->|HAS_ESSENTIAL_SKILL| S[Skill]
 O -->|HAS_TRANSFERABLE_SKILL| S
 O -->|HAS_WORK_ACTIVITY| A[Activity]
 O -->|USES_SOFTWARE| W[Software]
```

## 8. Study design

Only the original frozen comparison used the 44-person test group. It has no path back into development selection or inference. Account events never become training labels.

```mermaid
flowchart TD
 S[292 source records] --> D[291 after duplicate handling]
 D --> T[204 training]
 D --> V[43 validation]
 D --> H[44 original test]
 T --> O[Original models]
 V --> O
 O --> R[Archived original evaluation]
 H --> R
 T --> Dev[Development sweep]
 V --> Dev
 Dev --> Freeze[Three frozen configurations]
 Freeze --> Demo[Fictional simulation]
 Freeze --> Main[Opt-in interest ranking]
 Main --> Review[Exploration and saved history]
 Freeze -.-> Future[Future independent study]
```

## 9. Original held-out ranking

Dots show equal-student mean graded NDCG@10 and whiskers show 95% percentile bootstrap intervals from 1,000 student resamples. A zero graph weight explains the identical GMF and fusion rows.

![Original held-out comparison](09-held.svg)
