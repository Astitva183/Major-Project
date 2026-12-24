# Supervisor demonstration · weighted GCN–GMF in six minutes

**Start with the [profile demonstration](../../profile_guidance.md#numerical-walkthrough).** Enter mathematics, validate and select Find career matches. Confirm Programming from a fictional résumé and rerun. Add Spatial thinker, inspect the 24 common candidates and compare the wider view. Inspect occupational sources, skill status and roadmap. Then open Research comparisons to isolate the neural computation below.

Use the [one primary diagram](../../methodology_audit.md#1-executed-architecture), [numerical walkthrough](../../methodology_audit.md#4-rehearsal-with-actual-parameters) and the `joint_kg_weighted` block of the [recorded fictional trace](../../executed_trace.json). Keep raw records, environment files and weights closed.

**Minute 1 · Source.** Mathematicians (15-2021.00) points to Science (2.A.1.f) in Essential Skills line 2592. Importance 3.62 clears the threshold of 3. The source value determines eligibility. No predicted relation becomes evidence.

**Minute 2 · Offline preparation.** Word2Vec pooled text vectors initialize TransE on 31,632 training triples. The Science vector starts at 0.220596 in coordinate zero and reaches −0.137727. Sample eight observed neighbors with signed relations per node. Explain the compact 573 → 137 → 48 computation. These stages were prepared before the demonstration.

**Minute 3 · Student.** On the authorized machine use `.venv/bin/python -m scripts.start`. In Your profile enter writing and mathematics and select Spatial thinker. Validate and explore. Open Research comparisons. The isolated neural prediction requires all 60 responses. Positions 4 and 7 reverse in each block. Domain means in model order are 6, 7, 4, 6, 3, 4. Training statistics produce six standardized coordinates and six zero missingness flags. The first projected coordinate is 1.637005.

**Minute 4 · Personalized propagation.** Dot the student with each signed relation, normalize across the eight slots and sum the neighboring states. Add the current state, apply an affine sigmoid and repeat on updated states. Science receives weight 0.0003024. The root’s first coordinate becomes 0.540215 and then 0.486938. This is relation attention, distinct from conventional symmetric GCN normalization.

**Minute 5 · Fusion and learning.** The first graph product is 0.797120. The learned job factor starts with 0.279743, giving a GMF product of 0.457941. Their mean is 0.627530. The readout uses all 32 coordinates. Its scalar 0.115210 gives four exceedance probabilities. Adding their sum to one yields 3.090495. Confirm Mathematicians appears second, under Aerospace Engineers. Open Aerospace Engineers, retrieve skills and show Writing at importance 4.00. In the fictional profile report Writing as absent, revalidate and confirm the same ranking. Open the roadmap. The [audited example](../../system_audit.md) explains why a three-hour weekly budget gives a first-week step. Explain how Gemini can select public extracts only after consent. Keep generation off for an ordinary demonstration. Neither changes predicted interest. The [first-step gradients](../../methodology_audit.md#3-mathematics-and-independent-checks) show that both branches learned under the same loss.

**Minute 6 · Honest comparison.** Weighted fusion illustrates the base paper directly. Its three-seed validation NDCG@10 of 0.63629 trailed the matched MiniLM reference at 0.64423. The 43 respondents were reused. The historical 44-person test says nothing about this checkpoint. Mention false-negative graph exposure and provisional mappings. The job factors restrict predictions to the panel.

On the fully prepared audit machine run `HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.verify_translation` for independent numerical checks. Without authorized artifacts present the recorded trace as archival evidence. Do not fit models during review.

## Editable diagram sources

The current Mermaid source is in the [authoritative report](../../methodology_audit.md#1-executed-architecture). The following sources preserve the earlier MiniLM comparison plates only.

[Forward paths](paths.svg)

```mermaid
flowchart TB
  subgraph OLD["Conventional graph and score fusion"]
    direction TB
    A["Fixed symmetric graph"] --> C["GCNConv · static career vectors"]
    C --> G["GCN student product and head"]
    X["Student features"] --> G
    X --> F["Separate GMF projection and head"]
    J["Free job vectors"] --> F
    G -. "GCN coefficient 0" .-> M["Mix outputs after separate fits"]
    F -->|"GMF coefficient 1"| M
  end
  subgraph NEW["Proposed representation fusion"]
    direction TB
    E["Typed labels and IM/OI values"] --> T["Projected messages"]
    U["12 student inputs"] --> P["Shared 32-vector"]
    P --> Q["Attention over observed neighbors"]
    T --> Q
    Q --> H["Weighted graph context"]
    T --> H
    H --> V["Student × context"]
    P --> V
    P --> Z["Student × free factors"]
    K["48 × 32 factors"] --> Z
    V --> D["Concatenate · 64 inputs"]
    Z --> D
    D --> L["One ordinal head · joint loss"]
  end
```

[Backward paths](backward.svg)

```mermaid
flowchart TD
  L["Observed labels · ordinal or combined loss"] --> B["Threshold gap gradients"]
  L --> S["Latent score gradient"]
  S --> W["Head weights and job biases"]
  S --> F["Factor product"]
  S --> G["Graph product"]
  F --> J["Free job factors"]
  F --> P["Shared student gradient"]
  G --> P
  G --> H["Context gradient"]
  H --> A["Softmax energy path"]
  H --> D["Weighted value path"]
  A --> P
  P --> X["Student projection weights"]
  A --> M["Message gradients"]
  D --> M
  M --> R["Relation vectors"]
  M --> U["Semantic projection"]
  M --> V["Observation scale vector"]
  M -. "Sensitivity only" .-> T["Frozen edge values and concept vectors"]
```
