# Academic figure register

Use the numbered SVGs as scalable figures. Captions and editable Mermaid sources follow the index. Figures 1–8 describe the implementation. Figures 9–11 report measurements. Figures 12–14 are screenshots from local Chrome. No participant examples are shown.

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

## 1. Process and data boundaries

Only an explicit research simulation contacts port 8011. The optional Neo4j lab receives occupational data through an offline importer.

```mermaid
flowchart LR
 UI[React browser] --> API[FastAPI on 8000]
 API --> Parse[Isolated resume worker]
 API --> Rank[Three exploration strategies]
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
 Validate -->|Yes| Rank{Enough evidence}
 Rank -->|No| Choice
 Rank -->|Yes| Matches[Review matches and sources]
 Matches --> Detail
 Detail --> Compare[Compare reported and unknown skills]
 Compare --> Plan[Choose goals and prepare roadmap]
 Plan -->|Account and storage consent| Track[Save and track progress]
```

## 3. Explanation sequence

Gemini selects among supported reasons. The server resolves the source and preserves the existing ordering.

```mermaid
sequenceDiagram
 actor Student
 participant UI as Browser
 participant API as FastAPI
 participant Index as Local evidence
 participant LLM as Gemini
 Student->>UI: Opt in for one result
 UI->>API: Profile, code, strategy, version and consent
 API->>API: Recompute ranking and check membership
 API->>Index: Retrieve canonical passages
 Index-->>API: Source references
 alt No supporting match
 API-->>UI: Abstain
 else Positive reason supported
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

Only the original frozen comparison used the 44-person test group. No arrow connects it to development selection.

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
 Freeze -.-> Future[Future independent study]
```

## 9. Original held-out ranking

Dots show equal-student mean graded NDCG@10 and whiskers show 95% percentile bootstrap intervals from 1,000 student resamples. A zero graph weight explains the identical GMF and fusion rows.

![Original held-out comparison](09-held.svg)
