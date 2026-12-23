# Methodology figures

Historical study design and conventional comparators. The [final report](joint/README.md) supersedes the proposal and documents the implemented joint architecture.

**Subsequent development study.** The [joint GCN–GMF experiment](joint/README.md) implements the one-hop proposal and reports all 39 exploratory fits. The original audit below describes the unchanged application.

These editable Mermaid sources accompany the [audit](README.md). Each title opens a standalone SVG. Solid paths describe inputs or operations. Dotted paths identify comparisons, optional exports or sealed data. Figure 5 is a proposal only.

## [1 · Data lineage and boundaries](01-lineage.svg)

```mermaid
flowchart TD
  O["O*NET 31.0 · nine tables"] --> C["Verified catalogue · 1,016 codes"]
  C --> G["Public graph · 251,592 observations"]
  G -.-> DB["Neo4j inspection copy"]
  G --> F["Scale and relevance filters"]
  G --> V["126 MiniLM name vectors"]
  V --> X["Undirected graph and X"]
  F --> X
  S["SCIBS · 292 records"] --> M["82 ratings and six composites"]
  C --> P["48 provisional codes"]
  M --> P
  P --> D["Collapse one duplicate · 291 units"]
  D --> T["204 train · fit statistics"]
  D --> A["43 validation · selection"]
  D -.-> H["44 original test · sealed"]
  S --> I["60 keyed items · development only"]
  I --> T
  I --> A
  T --> N["Train separate ordinal models"]
  X --> N
  N --> B["Frozen model selection"]
  A --> B
  B --> L["Academic responses to 48 predictions"]
  V --> R["Profile to semantic matches"]
  F --> R
  L --> Q["Optional mean rank on shared codes"]
  R --> Q
```

## [2 · One public observation through the projection](02-graph.svg)

```mermaid
flowchart TD
  subgraph Full["Directed observations with provenance"]
  O["15-2021.00 Mathematicians"]
  O -->|"HAS_ESSENTIAL_SKILL · IM 5.00 · row 2590"| M["Mathematics"]
  O -->|"HAS_ESSENTIAL_SKILL · IM 3.62 · row 2592"| S["Science"]
  D["15-1252.00 Software Developers"] -->|"HAS_TRANSFERABLE_SKILL · IM 4.00 · row 5724"| P["Programming"]
  end
  M --> F["IM at least 3 · keep eligible endpoints"]
  S --> F
  P --> F
  F --> R["Deduplicate and symmetrize · add loops"]
  subgraph Reduced["Reduced graph · selected messages shown"]
  R --> A["Mathematics · degree with loop 238"]
  A <-->|"0.0108034"| B["Mathematicians · degree with loop 36"]
  B -->|"1 / 36"| B
  B <--> Z["Science"]
  end
```

The three observations are from the [live lab record](../neo4j_lab.md) and [fictional trace](trace.md). Graph degrees include other neighbors omitted here. The normalization coefficient is independent of whether the retained IM rating is 3.62 or 5.

## [3 · Frozen seed 42 inference](03-models.svg)

```mermaid
flowchart TD
  A["60 fictional raw answers"] --> K["Reverse 4 and 7 per block"]
  K --> U["6 reordered means to 12 inputs"]
  K --> I["60 keyed values to 120 inputs"]
  U --> P["GCN student MLP · 12 to 64 to 32"]
  U --> C["Concatenate 132"]
  I --> C
  C --> L["GMF student linear · 132 to 32"]
  X["1,142 x 388 node features"] --> H["Linear on SX · 1,142 x 32"]
  H --> J["ReLU then S then linear"]
  H -->|"residual"| R["Add and gather 48 rows"]
  J --> R
  R --> Q["Subtract panel mean and add free factors"]
  P --> G["Hadamard product · B x 48 x 32"]
  Q --> G
  L --> M["Hadamard product · B x 48 x 32"]
  E["GMF factors · 48 x 32"] --> M
  G --> GG["GCN head and bias · 4 thresholds"]
  M --> MM["GMF head and bias · 4 thresholds"]
  GG --> Y["GCN expected ratings"]
  MM --> W["GMF expected ratings"]
  Y -.->|"weight 0"| Z["Fusion equals GMF"]
  W -->|"weight 1"| Z
```

## [4 · Why rankings differ](04-ranking.svg)

```mermaid
flowchart TD
 Q["Fictional Spatial thinker"] --> A["60 responses"]
 Q --> P["writing · mathematics · biology · teaching"]
 A --> G["GCN · Mathematicians first"]
 A --> M["GMF and fusion · Nuclear Engineers first"]
 P --> D["Drop two broad inputs"]
 D --> S["Full semantic · Physicists first"]
 D --> H["Semantic panel before display truncation"]
 H --> I["Intersect and rerank · 27 codes"]
 M --> I
 I --> B["Mathematicians · ranks 2 and 2 · mean 2"]
 I --> N["Nuclear Engineers · ranks 1 and 6 · mean 3.5"]
 B --> F["Lower mean wins · Mathematicians"]
 N --> F
```

## [5 · Proposed controlled experiment only](05-proposal.svg)

```mermaid
flowchart TD
 X["Same allowed academic features"] --> U["Shared student encoder"]
 U --> A["Student-conditioned attention"]
 G["Typed public edges and scaled ratings"] --> A
 A --> V["Occupation context"]
 U --> P["Student x graph context"]
 V --> P
 U --> F["Student x free occupation vector"]
 P --> J["Concatenation and one ordinal head"]
 F --> J
 J --> O["One masked training objective"]
 Z["Identity, degree and permuted controls"] -.-> A
 O -.-> D["Preregistered paired comparison on fresh students"]
```

Selected public observations adapted from [O*NET 31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement implied.
