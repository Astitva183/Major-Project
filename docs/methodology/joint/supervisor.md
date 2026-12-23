# Supervisor demonstration · eight minutes, no web application

Prepare the [technical report](README.md), [architecture comparison](paths.svg), [joint computation](joint.svg), [gradient record](gradients.json) and [paired intervals](ablations.svg). Use the repository root on the authorized machine. The prepared private bundle is sufficient for inference. Keep the original data and credential files closed. Use only fictional examples. No model training during this presentation.

## 0:00–1:00 · State the research question

“Can a student-conditioned graph add ranking information beyond learned occupation factors? The target is self-reported job interest, scored one through five. We modeled 48 provisional mappings. The 204 training students and 43 validation students come from the existing development split. The previous test cohort was left sealed.”

Show [the four computation paths](paths.svg). Explain that a fixed normalized neighborhood cannot respond to a student. Score mixing happens too late to train the graph and factor branches together. Point out where joint gradients now meet.

## 1:00–2:15 · Follow a source row

Open [Section 2.1](README.md#21-trace-a-neo4j-relationship-into-a-tensor). If the authorized lab is already running, execute the generation-scoped queries. Otherwise use the checked source table and identify it as a recorded example.

“Mathematicians connects to Complex Problem Solving through a transferable skill. Row 6464 has importance 4. Divide by 5. Slot 14 now carries concept index 66, relation 3 and value .8. The graph provides 35 valid neighbors here. The other 31 slots receive zero attention.”

## 2:15–4:15 · Demonstrate a forward pass

```sh
.venv/bin/python -m ml.joint.frozen predict --profile spatial --objective ordinal --seed 42
.venv/bin/python -m ml.joint.frozen trace --profile spatial --objective ordinal --seed 42
```

Follow the [recorded trace](spatial.json) from the 12 inputs to the 32-dimensional query. Point out `projection_first`, `typed_first`, `message_first` and `normalizer`. Show how 0.249709 becomes attention 0.068376. Show the two 32-dimensional products and eight groups of weighted head terms. Sum the four threshold probabilities and add one to recover 2.944436 for Mathematicians, fifth on the fictional panel.

## 4:15–5:30 · Demonstrate learning

“An actual respondent's rating supplies four cumulative targets. The fictional student has no observed rating. We can still compute the loss as a function of any possible response.”

Show the [conditional loss table](README.md#62-numerical-loss-and-backward-pass). Point to the signed derivative for one edge and both head blocks in the actual training diagnostics. Explain why gradients with respect to the source values measure sensitivity while the source itself stays fixed.

## 5:30–6:15 · Change one experimental condition

```sh
.venv/bin/python -m ml.joint.frozen predict --profile spatial --objective combined --seed 42
.venv/bin/python -m ml.joint.frozen predict --profile language --objective combined --seed 42
```

First change training objective with the same profile and seed. Then change the fictional profile with the checkpoint held fixed. Neither comparison is an accuracy measurement.

## 6:15–8:00 · Interpret the controls

Show the [training curves](curves.svg) and [paired differences](ablations.svg). “Real edges led randomized endpoints by .00477 in mean validation NDCG@10. The interval includes zero. The stronger combined-loss variant has no same-loss randomized comparator in this study. The optimized conventional GCN still leads at K=10 under matched inputs.”

Close with the [fresh-cohort design](independent.md). Ask the supervisor to review the proposed .020 margin, questionnaire rights, job mapping and same-objective controls before any new collection.

**Fallback.** If the private bundle is unavailable, present the recorded numerical trace as such. Never display a mock output as a live prediction or regenerate the research models during the meeting.

## Editable diagram sources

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
