# Career Compass · deployed CC-SK4 methodology

**Relevance decision.** [CC-SK9](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk9/README.md) tested a bounded preparation term, separate confirmed direction and graph diversification on the same frozen backbone. Hidden activity retrieval improved, while preparation support and pathway variety fell beyond the [prespecified limits](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk9/protocol.md). The deployed equation below remains unchanged. A preferred activity is a soft signal. There is no mandatory filter in the application.

**Scope for academic review.** A student confirms self-reported preparation. The system retrieves eight occupations from a fixed 920-code panel using a shared GCN–GMF encoder, direct occupational evidence and optional context. The target is compatibility with documented attributes. Neither success, student preference nor eligibility has been independently established. The historical questionnaire and SCIBS experiments have no role in this path.

[Measured trace](skill_model/primary_trace.json) · [Source licence](reuse.md) · [Graph manifest](skill_model/sk4/graph.json) · [Restoration](skill_model/restore.md) · [Verification](verification.md)

## Two stages of one system

~~~mermaid
flowchart LR
  A[O*NET 31.0 archive] --> B[Catalogue and base graph]
  B --> C[Screen and reserve links]
  C --> D[Ordered labels and triples]
  D --> E[Skip-gram then TransE]
  E --> F[Entity rows and two-hop means]
  F --> G[SK1 joint training on constructed origins]
  B --> H[Direct observations]
  H --> I[SK3 fit evidence head only]
  G --> I
  A --> J[Public context overlay]
  J --> K[SK4 select context cap]
  I --> K
  B --> L[Source passages]
  J --> L
  L --> M[MiniLM and Chroma]
  B -. optional inspection .-> N[Neo4j]
  J -. optional inspection .-> N
~~~

~~~mermaid
flowchart TD
  R[Optional PDF or DOCX] --> P[Local review]
  S[Manual claims] --> P
  P --> U[Canonical IDs and confirmed possession]
  P <-->|optional candidates| V[Local MiniLM]
  U --> A[Shared student vector]
  A --> G[Relation-conditioned messages and root]
  A --> M[GMF occupation factor interaction]
  G --> H[Joint 64-dimensional readout]
  M --> H
  H --> Z[Standardize across 920]
  U --> E[Seven evidence features]
  A --> T[Gate]
  E --> T
  T --> F[Add once]
  Z --> F
  C[Confirmed context and overlay] --> F
  F --> O[Stable top eight]
  O --> X[Optional score inspection]
  O --> Q[Public occupation evidence and preparation]
  Q --> Y[Consent and schema-constrained Gemini selection]
  Y --> J[Local quote, citation, focus and reason checks]
  J -->|accepted| K[Cited explanation]
  J -->|invalid| L[Discard and retain original results]
  Y -->|provider failure| L
  O --> W[Compare claims and choose roadmap goals]
~~~

## Graph lineage

The [import guide](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/occupation_import.md) defines the licensed source, archive hash and acquisition date. Generation 9cbedaf6… is the original 2026-12-23 import. Preserve the full generation in the manifest, mapping and responses. A newly dated import requires compatible assets. The online join key is the O*NET-SOC code, including decimal suffix. A concept UID combines graph generation and typed identity. Software examples additionally distinguish individual terms. Never join by display name alone across channels.

| Representation | Contents and purpose |
|---|---|
| [In-memory graph](../backend/app/services/graph_service.py) | 1,016 occupations among 10,050 nodes. 251,592 source observations include different scales. The [index](../backend/app/services/ranking/graph.py) excludes suppression and irrelevance, requires interest OI ≥4, other rated IM ≥3, or observed software. |
| [Neural projection](../ml/skills/data.py) | Unique normalized names up to 120 characters. Require 12 distinct attributes and at least one skill or software observation. Sort codes and UIDs separately. For each job keep the first qualifying observation per UID. Of 68,308 links, 5,520 were reserved and 62,788 used for graph learning. |
| [Enrichment](../ml/sk4/build.py) | 20,995 additional nodes and 102,450 edges. Knowledge 30,030, tasks 18,838, task→detailed work activity (DWA) 24,087, education 9,096, zone 923, directed related jobs 18,460 and derived SOC family 1,016. Preserve source file, row, date and scale where supplied. Only knowledge and task→DWA support enter the context term. |
| [Neo4j](../ml/sk4/neo.py) | Optional graph inspection and import validation. Combined counts 31,045 and 354,042. The running API uses digest-checked local assets and a catalogue snapshot. It needs no Bolt connection. |
| [Retrieval](../backend/app/services/evidence_corpus.py) | 30,782 canonical passages over 1,016 codes. Identity includes schema, catalogue generation, content and references. Chroma stores searchable copies. It never supplies a scoring edge. |

The graph-learning relation order is career interest, specific interest, essential skill, transferable skill, work activity, software. Training counts are 1,740 / 1,925 / 5,302 / 6,276 / 20,262 / 27,283. A DWA in the overlay is distinct from a base work activity. The SK3 evidence head uses the full public observation panel, including links reserved from SK1 pretraining. Visible recovery cannot be interpreted as a fully masked graph experiment.

To inspect a real path in the dedicated local lab, supply the full overlay generation as $version.

~~~cypher
MATCH (o:Occupation {occupation_id:'17-2071.00'})-[t:PERFORMS_TASK]->(:Task)-[a:MAPS_TO_DWA]->(d:DWA)
WHERE t.generation=$version AND a.generation=$version
RETURN o.title,d.name,t.source_row,a.source_row ORDER BY t.source_row,a.source_row LIMIT 2
~~~

Electrical Engineers linked through task row 3231 to activity rows 4101 and 4103 in the live lab. The latter describes maintaining electronic equipment. Both imports of the same overlay preserved counts and every checked endpoint, relationship type, source file and row.

## Training lineage and mathematics

**Initialization.** [SK1 encode](../ml/skills/study.py) concatenates each job's retained concept names in training-edge order, then appends one document per concept in UID order. No résumé or job title corpus enters this fit. Entity rows 0–919 are jobs, row 920+i is concept i. [Word2Vec](../ml/representations.py) case-folds and extracts Unicode alphanumeric runs excluding underscores. Lexically sorted vocabulary 10,288, tokens 231,486, directed pairs 869,834 within two positions on either side, excluding self and crossing no document boundary.

For center w and context c minimize softplus(−w·c) + Σ softplus(w·n) with five replacement samples proportional to frequency^0.75. Seed 908, Adam .01, batches 2,048, five epochs. Normalize each mean input-word vector to unit length, giving 9,644×32. This is a custom skip-gram implementation. It does not use MiniLM for initialization.

**Translation.** With seed 909 initialize six independent 32-wide relation vectors from 0.1 times standard normal. For each observed triple (j,r,i), draw a uniform replacement job until the tail is unobserved there. The rejection mask includes reserved links. No reserved link is a positive training triple. Minimize max(0, 1 + ‖eⱼ+r−eᵢ‖₁ − ‖eⱼ′+r−eᵢ‖₁). Adam .005, batch 1,024, 12 epochs. Normalize entity rows after each update. The relation table continues learning during joint training. No predicted edge is promoted to a source fact.

**Supervision.** Seed 2826 reserves disjoint six-concept queries for 460 validation and 460 test origins in the historical [SK1 split](skill_model/audit.json). Retained links supplied 2,753 training sets from 919 origins. Training and assessment can share occupations. With one recorded origin y, minimize logsumexp of 920 logits minus the logit of y. Every alternate code competes, even a plausible alternative. Adam .005, batches 128, 20 epochs, seeds 42–44, highest validation MRR. [Joint seed 44, epoch 7](skill_model/lock.json) supplies the exact backbone. This is source retrieval without student interaction labels.

**Student and graph.** For B profiles and L padded terms, gather B×L×32 frozen entity rows. Mask padding before softmax. With a learned scalar projection a, p = tanh(Wₚ Σᵢ softmax(a·eᵢ)eᵢ + bₚ) has width 32. [Projection and readout](../ml/skills/model.py) first average all incoming job roots at each concept. Average concept vectors and those reverse means separately within each job and relation. The cache is 920×6×64 with presence mask 920×6. Write its halves as b and d.

- Message hⱼᵣ = maskⱼᵣ F(tanh(bⱼᵣ + R(dⱼᵣ))), with learned affine F and R.
- Attention αⱼᵣ = maskⱼᵣ exp(p·r) / Σₖ maskⱼₖ exp(p·k). Here k denotes a relation vector. The implementation computes a six-way softmax then renormalizes over present relations.
- Gⱼ = p ⊙ (eⱼ + Σᵣ αⱼᵣ hⱼᵣ). Mⱼ = p ⊙ Qⱼ, where Q is a learned 920×32 job table. Both receive the graph-pretrained student input. GMF factors themselves are ID parameters.
- Concatenation gives 64 coordinates. Raw logit ℓⱼ = wG·Gⱼ + wM·Mⱼ. Equivalent matrix contractions avoid allocating all interactions in ordinary scoring. Both branches backpropagate into p. SK1 has 32,896 trainable parameters excluding buffers.

**Evidence head.** [SK3](../ml/sk3/fit.py) freezes SK1, caches logits, p and evidence, and fits 40 parameters on 3,025 constructed profiles. Compare additive and gated heads by validation MRR on six-term and two-term versions of 165 profiles. Adam .05, 30 epochs, batch 128, seeds 42–44. [Gate seed 42](skill_model/sk3/lock.json) was selected. For J=920, normalize ℓ using its per-query population mean μ and σ floored at 10⁻⁶. The [features](../ml/sk3/model.py) in order are

1. Share of valid query terms observed at the job.
2. Weighted share, with IDF = 1 + ln((J+1)/(document frequency+1)).
3. Matched skill count divided by total terms.
4. Matched software count divided by total terms.
5. Other matched count divided by total terms.
6. Sum of supported IM/5 divided by total terms. Software presence carries no fabricated importance.
7. First share multiplied by min(1, √(median job degree / max(1, job degree))).

Features 3–5 sum to feature 1. This redundancy limits coefficient interpretation. Removing a channel would change the frozen model. Let f denote this vector, θ the raw coefficients and g = sigmoid(v·p+b). The score is

**Sⱼ = (ℓⱼ−μ)/σ + g softplus(θ)·fⱼ + 8Cⱼ.**

**Context.** [SK4](../backend/app/services/context_rank.py) averages verified (IM−1)/4 for knowledge and binary task-path support for DWA over distinct keys within each role. Missing support contributes zero. Average active roles with weights .5 for field and subject, 1 for knowledge and 2 for each direction or goal role. No choices gives zero. Caps 0, 4 and 8 were compared on 399 constructed development queries. Eight was locked before scoring 408 evaluation queries. SK4 adds no trained parameters. Sort descending stably, resolving ties by sorted code.

## Comparison with Xu and Gao

Source for the equation numbers and published experiment design is [Xu and Gao, Discover Artificial Intelligence, DOI 10.1007/s44163-026-00996-9, §§2–4](https://link.springer.com/article/10.1007/s44163-026-00996-9). The comparison concerns the deployed skills path. Earlier research variants cannot establish fidelity of that path.

| Paper component | Status in SK4 | Implementation consequence |
|---|---|---|
| Graph construction, §2 | Adapted | Structured occupational files replace extracted planning material and student-interest clustering. No personal graph nodes. |
| Word2Vec and TransE, §2 | Adapted | Same translation principle. Token window, sampling, margin and normalization above are local choices. Automatic completion into the served graph is absent. |
| Encodings | Adapted | Confirmed set encoder replaces dependence on student IDs. Job roots and factors require a known code. |
| Eq. 1 | Implemented specialization | Dot product of student and relation. |
| Eqs. 2–3 | Adapted | Attention mass is normalized over present types after averaging neighbors within type. Individual high-degree types do not gain mass by count alone. |
| Eq. 4 | Absent | No fixed-k sampling. All retained neighbors enter deterministic means. |
| Eq. 5 | Adapted | Student interacts with a conditioned occupation by element-wise multiplication. |
| Eq. 6 | Adapted | Residual sum of root and transformed two-hop messages. Transform placement differs. |
| Eqs. 7–8 | Absent | No selectable concatenating or neighbor-only propagation in SK4. Concatenating final interactions is a separate operation. |
| Eq. 9 | Faithful operation | GMF uses the Hadamard product with a learned job factor. Its student vector comes from confirmed terms. |
| Eq. 10 | Adapted | Separate learned weights per coordinate after concatenation. The paper's scalar branch mixing is absent. |
| Eq. 11 | Adapted | Rank an uncalibrated standardized logit with explicit residuals. Only the evidence gate uses a sigmoid. |
| Eq. 12 | Adapted | Full-panel categorical cross-entropy replaces sampled binary interactions and explicit regularization. No human negative labels. |
| §4 | Adapted | Paper uses TF, JD and TREC, a 70/30 setting, ACC and AUC, dimension 15 and Adam .001. Here evaluate ranking, visible support and masking with different units and splits. No numerical head-to-head claim. |
| Evidence, context, qualification and RAG | Extended | Source-linked review and guidance serve students without an interaction history. |

## Numerical review

Run the [terminal verifier](../evaluation/primary_trace.py) from the source root. The [fictional trace](skill_model/primary_trace.json) contains the full vectors. It uses the same saved public demonstration input as [the workflow](skill_model/sk4/workflow.json).

1. Confirm Programming, Python and SQL. Confirm preferred activity “Design software applications.” and field “Computers and Electronics”. The exact canonical order is Programming, Structured query language SQL, Python. Pool weights .386677, .285168 and .328155 produce p starting (−.083705, −.760415, .036336, .731727).
2. Blockchain Engineers, 15-1299.07, has training triple (128,3,988) for Programming, Transferable Skills.txt row 6274, IM 3.38. The first four skip-gram root coordinates (.290361, −.112005, −.161019, .185692) became (−.053168, .194549, −.311085, .264645) after TransE. Relation mass on software is .903014. This is a routing weight with no causal interpretation.
3. GCN 16.099493 plus GMF −.705941 yields raw 15.393552. With μ .320751 and σ 7.165819, z = 2.103430. The direct feature vector (1,1,.333333,.666667,0,.225333,.851631) dotted with positive coefficients (6.583137,7.823680,6.772009,6.527819,6.881505,.066845,10.782994) and multiplied by gate .995226 gives 30.069971.
4. Activity row 3532 supplies unit support. Knowledge row 8268 has IM 4.53. The adjustment is 8 × (2 + .5 × .8825) / 2.5 = 7.812. Add **2.103430 + 30.069971 + 7.812 = 39.985401**. The raw branch values have already entered z. All 920 scores were finite and ordering identical with and without tracing. Float32 tensor reduction versus Python scalar reconstruction differed by at most 3.36×10⁻⁶. The inspection guard allows absolute error 10⁻⁵.
5. For this score, ∂Sⱼ/∂ℓₖ = (δⱼₖ − 1/J − zⱼzₖ/J)/σ for unfloored σ. The diagonal derivative was .138729. Multiplying this derivative row by the stacked interactions reproduced the autograd readout gradient. GCN and GMF head gradient norms were .252844 and .087997, factor .337089, message map .194485, student projection .453256 and relation .065817. This is differentiation of the displayed score, with no parameter update. Original training used the cross-entropy derivative softmax(ℓ)−onehot(y). Participation does not establish predictive benefit.

## Student workflow, grounding and qualifications

- The [worker](../backend/app/services/resume_worker.py) processes optional bounded PDF/DOCX uploads locally. [Extraction](../backend/app/services/resume_parser.py) produces review proposals. Confirmed résumé-derived skills remain self-reports and require canonical identity. [Concept review](../backend/app/services/concept_review.py) tries exact and alias handling first. Optional local MiniLM cosine search returns up to five candidates at .55. It neither infers possession nor supplies the 32-dimensional model vectors.
- [Scoring](../backend/app/services/ranking/skills.py) requires a recognized positive skill or software term. Conflicting statuses are blocked. Exact supported interests and activities can also enter the encoder. Free-text education, résumé notes, subjects and goals alone do not alter rank. Confirm context separately. No academic questionnaire is required. Use **Inspect score calculation** for mathematical components or POST the same profile to /recommendations/skills/inspect. Traces stay out of ordinary responses and account history. Treat them as profile-derived private data.
- [Retrieval](../backend/app/services/retrieval.py) embeds titles, topics and excerpts using local all-MiniLM-L6-v2 (384 dimensions). Cosine search filters by occupation and topic. Recheck IDs and excerpts against canonical facts before use. [Explanation](../backend/app/services/explanations.py) reranks locally and checks generation and membership. The skills flow requests software, overview, interests, activities and skills. Confirmed context adds knowledge, detailed activities and preparation. Some matches can be absent after retrieval. A public description can stand alone. This is vector retrieval over source facts, independent of Neo4j query execution.
- Adult consent and backend configuration are required for [Gemini](../backend/app/services/gemini.py). Only career title and candidate public quotes, category, local reason number and citation ID leave the machine. Categories and selected matches can still signal interests. No raw résumé, profile, score vector or account is sent. Reject unknown or repeated reasons, mismatched quote, focus or citation and unsupported output. Construct wording locally. Failure leaves the list accessible. Generation is constrained to candidate quotes and citation IDs. Local checks still reject mismatched combinations. See [verification](verification.md) for the historical 502 and subsequent upstream outage.
- [Preparation](../frontend/src/components/Preparation.tsx) joins an occupation's zone to the source reference and shows education, training, experience and related occupations. Zone 5 commonly involves postgraduate study. The largest unsuppressed positive education share describes respondents. Job Zone statements describe groups. Neither establishes legal entry, Indian licensing or individual readiness. No training history is inferred. The separate occupational training distribution file remains outside scoring and display.
- [Skill comparison](../backend/app/services/gap_service.py) keeps unknown, disputed, explicitly absent and reported-present observations distinct. Software examples are not mandatory requirements. [Plans](../backend/app/services/learning_plan.py) match selected objectives to reviewed resources, prerequisite chains and preferences. Missing coverage can yield no plan. Neither explanations nor learning choices change compatibility.

## Evidence and limits

The [multidisciplinary diagnostic](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/behavior.md) independently recomputed all components in float64 across 20 fictional cases. Inspection preserved every serving rank. A gate near one and full fractional overlap on sparse inputs can amplify isolated observations. All ten crop-interest results lacked the requested activity. Mathematical parity and source traceability alone do not validate relevance.

[SK4 results](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk4/README.md#controlled-comparison) show four-skill source MRR .93268 versus .77386 for SK3. Context support rose .39354→.67836 and skill support fell .77010→.76777. Visible evidence overlaps construction. Excluding the origin and withholding the DWA input yielded activity hit .40931 versus .36029. These are constructed occupational probes. They cannot establish individual career utility. The example above is dominated by direct evidence.

| Preserved offline experiment | Finding and boundary |
|---|---|
| [SK5](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk5/README.md) | Neural context lowered source MRR by .05409 on 206 queries. |
| [SK6](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk6/README.md) | Generated factors helped standalone cold GMF but hurt seen retrieval. No adequate joint gain. |
| [SK7](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk7/README.md) | Both generated vectors worked for unseen jobs. Strict MRR .61840 versus .61961 for GCN with evidence. |
| [SK8](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk8/README.md) | Graded alternatives on 904 masked queries reached .25446 NDCG@5 versus .28298 for matched SK7. |
| [SK9](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/skill_model/sk9/README.md) | Across 848 origins hidden activity NDCG@5 rose from .1689 to .2317. Skill overlap and family diversity missed the adoption gates. |

These tasks and denominators differ. The ordinary model retains job-specific factors. No inference is forced for the 96 outside-panel codes. The historical SCIBS questionnaire, ordinal checkpoints and score-fusion controls remain separate research artifacts.

## Rehearsal

Use the [installation instructions](../README.md) and [verified asset bundle](skill_model/restore.md). Run without Python optimization so verifier assertions execute.

~~~sh
export HF_HUB_OFFLINE=1
.venv/bin/python -m evaluation.primary_trace
# Prepared research machine with SK1 masked files and raw archive
.venv/bin/python -m evaluation.primary_trace --audit
# Prepared catalogue, local MiniLM and v3 Chroma
.venv/bin/python -m evaluation.primary_index
.venv/bin/python -m evaluation.primary_workflow
~~~

The extended trace verifies all training edge identities and source rows, corpus statistics, initial vector norms, reconstructed means and masks, frozen backbone equality, direct observations and all 923 zone joins. It cannot independently regenerate Word2Vec training from historical weights alone. The initial-file digest is an observation from this audit. No re-fit was performed. The workflow verifier uses real retrieval and a simulated provider transport with temporary output files. Never publish private checkpoints, credentials, profile databases or personal traces.
