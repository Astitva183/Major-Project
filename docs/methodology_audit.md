# Career Compass · definitive methodology and execution audit

**Historical record.** For the current default, see [CC-SK4 workflow](skill_model/sk4/README.md) and the [offline SK8 graded comparison](skill_model/sk8/README.md). Descriptions of primary ranking below refer to earlier versions.

**Scope update.** [Profile-first guidance](profile_guidance.md) supersedes the single-ranking workflow below. This audit documents the preserved neural component and the application at its earlier freeze. Its 48 ratings remain directly inspectable under Research comparisons.

**One recommendation pipeline.** The main API serves the existing [CC-KG1 weighted checkpoint](../ml/joint/kg_lock.json), seed 42. It uses Word2Vec-initialized TransE, two student-conditioned Sum layers and equal vector fusion with GMF. [Frozen walkthrough](#4-rehearsal-with-actual-parameters) · [Measured comparisons](methodology/joint/translation/results.md) · [Supervisor script](methodology/joint/supervisor.md) · [Source inventory](file_audit.md)

## Decision for the project guide

Sum preserves the root entity's own representation while incorporating a normalized neighborhood. Its two 32-to-32 layers keep a fixed width. Neighbor discards the root input at each update and Concat doubles the layer input. Fixed equal fusion directly demonstrates the weighted representation operation in [Xu and Gao, Eqs. 6 and 10](https://doi.org/10.1007/s44163-026-00996-9). It gives both interactions a path to one readout without fitting another coefficient on reused development data. Equal coefficients do not guarantee equal influence.

**Selection was retrospective and methodological.** CC-KG1's preregistered contrast used Sum with concatenated products. Its protocol did not promote any model. The subsequent integration decision prioritizes a coherent demonstration of graph learning and weighted fusion. Preserve the [protocol](methodology/joint/translation/protocol.md) and [all results](methodology/joint/translation/results.md). Three-seed development NDCG@10 was **0.63629** for weighted Sum, below concatenated Sum 0.64351, Neighbor 0.64521 and the matched MiniLM reference 0.64423. The actual served seed scored 0.63176. There is no independent test estimate for this model.

## 1. Executed architecture

```mermaid
flowchart TD
    subgraph Public["Offline · public graph representation"]
      Z[O*NET 31.0] --> G[Catalogue and observed graph]
      G --> D[Entity documents]
      D --> W[Word2Vec pooled vectors]
      G --> P[39540 typed edges]
      P --> T[31632 training triples]
      W --> E[TransE entity and relation training]
      T --> E
      T --> N[Sample 8 neighbors per node]
      E --> V[Compact entity features and initial relations]
      N --> V
    end
    subgraph Fit["Offline · supervised learning"]
      SC[SCIBS mapped development data] --> X[Fit transforms on 204 training students]
      SC --> Y[Observed training ratings]
      X --> J[Train shared student projection, relation layers, factors and head]
      V --> J
      Y -->|ordinal plus pair loss| J
      J --> B[Frozen tensors, scales and sampled indices]
    end
    subgraph Serve["Local request · no fitting"]
      A[60 answers] --> U[Key and standardize six scores plus flags]
      B --> U
      U --> S[32-dimensional student]
      B --> H[Two relation-weighted Sum layers]
      S --> H
      H --> C[Student times graph output]
      S --> C
      B --> F[Student times learned occupation factor]
      S --> F
      C --> L[Equal vector fusion]
      F --> L
      L --> R[Ordinal head and 48 ranked interests]
      R --> O[Selected occupation code]
    end
    G -. public mirror .-> DB[Neo4j inspection]
    G --> DOC[Canonical O*NET passages]
    DOC --> IDX[Offline MiniLM vectors in Chroma]
    subgraph Guide["Guidance after ranking"]
      O --> Detail[Career details]
      O --> Gap[Skill comparison]
      G -->|Skill importance| Gap
      Resume[Optional reviewed résumé] --> Skills[Reported skills]
      Skills --> Gap
      Gap --> Plan[Selected goals and learning constraints]
      Resources[Reviewed resources and prerequisites] --> Plan
      Plan --> Road[Roadmap]
      O --> Search[Occupation and topic filter]
      IDX --> Search
      Query[MiniLM query] --> Search
      Search --> Canon[Check source IDs and excerpts]
      Canon --> Inspect[Local evidence browser]
      Profile[Interests, activities, subjects and skills] --> Context[Separate local profile matches]
      Canon --> Gate[Adult consent and verified evidence]
      Context --> Gate
      Gate -->|Public options only| Gemini[Gemini selects up to three facts]
      Gemini --> Validate[Validate each quote, ID and category]
      Validate --> Explain[Local rendering or abstention]
      Skills -->|Local annotations only| Explain
      R -. explicit save .-> Account[Owner dashboard and progress]
      Road -. explicit save .-> Account
    end
```

Public content and typed edges meet at TransE. **Sampling uses observed training adjacency**, independent of embedding distance. It gathers the corresponding frozen TransE rows. No predicted link becomes a fact. The GMF product uses the shared student projection in parallel with graph propagation. The two products meet before prediction. The evidence branch is optional. The API checks adult consent before recomputing explanation context. Ordinary local evidence inspection requires no external call. The training box optimizes this same computation. The frozen bundle contains all fitted parameters, including the final relation vectors.

Submit `profile` and `answers` to `POST /recommendations/learned` without a strategy. [Request schema](../backend/app/schemas/learned.py) selects `joint_kg_weighted`. [Routing](../backend/app/services/ranking/learned.py) verifies the digest, ordered panel and generation, caches fixed states, and returns one ranking. No MiniLM comparison or second service is needed. Incomplete answers yield 422. Missing model weights yield 503. The student can browse independently. Only the explicit Research comparisons control selects baselines. New submissions reset to the main path.

On a consented explanation request, [explanations](../backend/app/services/explanations.py) recomputes membership and may obtain profile matches for occupational evidence. These do not affect ranking. Skill comparison and planning use the selected code and reported skills. No account history, résumé, provider response or validation label enters the frozen scorer. Neo4j is a queryable mirror.

## 2. Source-to-consumer ledger

| Input | Actual operation and output | Producer → consumer |
|---|---|---|
| Pinned US O*NET 31.0 text ZIP | Verify archive and table schemas, join code, element and scale, retain provenance and missing families. Publish content-addressed records for 1,016 occupations. Reimport with the recorded date reproduced the current generation. | [import_release](../scripts/import_onet.py) → [CatalogueRepository](../backend/app/repositories/catalogue.py) |
| Occupation details | 10,050 entities = 1,016 occupations + 126 skill, interest and activity concepts + 8,908 software entities. Each of 251,592 source observations points from an occupation to a concept or software example. Generation-qualified IDs isolate releases. Software identity includes the example hash. | [graph_from_snapshot](../backend/app/services/graph_service.py) → [graph index](../backend/app/services/ranking/graph.py), [optional Neo4j](../scripts/build_graph.py) |
| Interest, skill and activity tables | Discard suppressed or irrelevant rows. Require OI ≥ 4 for interests or IM ≥ 3 otherwise. Exclude software for learned research. In order, career interests 1,958, specific interests 2,129, essential skills 5,909, transferable skills 6,974, work activities 22,570. Independently re-read five TSVs and matched every job, type, concept and normalized value. | [GraphIndex.build](../backend/app/services/ranking/graph.py) → [observations](../ml/joint/model.py) |
| Concept names | Pinned MiniLM comparison unit vectors [126,384], aligned by UID. Query vectors score cosine similarity. Conventional features append four type flags. Occupation semantic coordinates start at zero. | [encode/read_index](../backend/app/services/embeddings.py) → [export_graph](../ml/export_graph.py), Joint, semantic retrieval |
| Filtered graph | Conventional features [1142,388], edge index [2,79080], both directions and 1,142 normalization loops. The MiniLM comparison uses [48,66] ID, type, OI/7 or IM/5 and mask arrays. There are 2,082 valid slots. It aggregates concept → job and never feeds another job back into the historical one-hop layer. | [panel](../ml/joint/model.py) → [frozen.restore_state](../ml/joint/frozen.py) and [verify_joint](../evaluation/verify_joint.py) |
| Entity names and definitions | 1,142 documents, 36,934 tokens, 5,303 word types, 140,884 ordered window pairs. Two [5303,32] tables produce [1142,32] normalized mean input vectors. Only pooled vectors were retained. | [word2vec](../ml/joint/translation.py) → TransE initialization and self-only control |
| 39,540 distinct directed triples | Python seed 907, mask before reciprocal traversal, keep training support for active endpoints and relations. [31632,3] train, [3954,3] validation, [3954,3] graph test. Entity [1142,32] and relation [5,32] vectors. Only training adjacency and fitted vectors enter the primary model. | [split, fit, filtered](../ml/joint/translation.py) → [neighborhood](../ml/joint/kgcn.py) and evaluation |
| Training triples and 48 roots | Fix sampled neighbor indices and signed relations [137,8] and [48,8]. Gather entity rows [573,32]. The pinned MiniLM manifest defines the offline concept ordering. Its semantic coordinates are absent from the weighted computation. | [sample](../ml/joint/kgcn.py) → [supervised fit](../ml/joint/kg_study.py) → [frozen loader](../ml/joint/kg_frozen.py) |
| SCIBS dictionary, comparison workbook and pinned CSV | Resolve variable names explicitly, normalize numeric IDs, reject invalid ranges and treat blanks as missing. 292 × 261 raw shape. Six allowed 1–7 self-concept composites and 82 candidate 1–5 integer interest targets. No stereotypes or demographics as predictors. | [mapping.audit](../ml/scibs/mapping.py), [parse](../ml/scibs/data.py) → [exploratory.panel](../ml/scibs/exploratory.py) |
| Crosswalk and duplicate handling | 34 exclusions, 48 distinct sorted O*NET codes. Collapse one identical vector of six predictors and 48 mapped responses including missingness, retaining lower numeric ID. SHA-256 order of `scibs-v1/42/` plus normalized ID. 291 units → 204/43/44 by rounded boundaries. | [representatives](../ml/scibs/exploratory.py) → [split and partition](../ml/scibs/data.py) → locked [development loader](../ml/scibs_dev/data.py) |
| Training and development matrices | X [204,6] and [43,6], Y [204,48] and [43,48], 9,763 and 2,056 observed. Training population SD and means, unit fallback for zero SD, missing standardized value zero plus six flags → [204,12] and [43,12]. | [fit_encoder, transform](../ml/scibs/models.py) → [joint study](../ml/joint/study.py), [CC-KG1](../ml/joint/kg_study.py), [cold study](../ml/cold_start/study.py) |
| Historical 60 keyed item columns | Predictor-only join, separate training scales and 60 flags. 12 + 60 + 60 = 132 inputs for optimized standalone GMF. No additional item coordinates feed either joint architecture. | [questionnaire/features](../ml/scibs_dev/data.py) → [historical predictor](../ml/scibs_dev/demo.py) |
| Application questionnaire | Require 60 integers 1–7. Reverse positions 4 and 7 of each block once. Compute means and reorder to Math, Spatial, English, Science, ForLang, Athletic. No missing answers accepted. Never double-reverse archived keyed items. | [score_answers](../ml/scibs/scoring.py) → [learned_preview](../backend/app/services/ranking/learned.py) |
| Encoded students and compact graph | Student [B,32], graph stages [B,137,32] and [B,48,32], factor table [48,32], products and equal-weight fusion [B,48,32]. Observed labels supervise four thresholds per score and strict pairs. | [KGJoint.components](../ml/joint/kgcn.py) → [objective](../ml/scibs_dev/network.py) during training, [ratings](../ml/joint/frozen.py) at inference |
| Frozen inference | Scores [B,48], four logits per job [B,48,4], expected interest [B,48]. Descending expected rating then ascending code, without calibration to career success. Verify generation, SHA and 48 code identities. | [learned route](../backend/app/routes/recommendations.py) → [strategy registry](../frontend/src/api/learned.ts) → [results](../frontend/src/pages/LearnedResults.tsx) |

### Evidence actually checked

The [lineage audit](../evaluation/audit_lineage.py) read the original file for checksum and ID ordering. It verified the pinned questionnaire prefix, decoded ratings only for the 248-row development prefix containing the duplicate and exactly reproduced the 247 exported rows and 11,819 observed mapped ratings. No test object or remaining raw outcome rows were decoded. The 44-person partition size and original performance are historical evidence, not a new validation. The identifier split cannot establish that every ID corresponds to a different individual.

All 1,219 observed training composites matched the already-keyed item means. There were 86 missing training items and nine missing development items. Four missing composite cells had some available items, explaining why 1,220 of 1,224 cells matched when missing/missing was counted. The application uses complete fictional inputs. Equality of numerical encoding cannot validate the wording of the demonstration instrument.

Both workbooks reproduced the pinned mapping and the exact serving order. Examples of residual ambiguity include Babysitter → Childcare Workers, Ballet Dancer → Dancers, Geologist → Geoscientists and Company Treasurer → Treasurers and Controllers. The dental-assistant link to hygienists was already excluded. No verified replacement label was available. Source agreement is weaker than independent expert review.

The populated local Neo4j lab was started, verified without import and stopped. [Database verification](../evaluation/verify.py) compared the generation, labels, node properties, directed endpoints and edge properties and exercised three occupation traversals. [Lab checks](../scripts/neo4j_lab.py) verified constraints and indexes. The graph used during fitting is independently reconstructed in memory from that same catalogue. Software and alternate scales explain why the model does not have 251,592 messages. A live database is unnecessary for prediction.

### After ranking · input and evidence boundaries

All rows below consume the **same occupation code**. Only the academic responses enter the primary numerical model. The profile travels with the local request for compatibility. The primary scorer does not read the profile. Holding the fictional questionnaire fixed and changing interests, project text and a reported absence left every suggestion identical.

| Stage and input | Transformation and output | Source → consumer |
|---|---|---|
| Reviewed PDF or DOCX, optional | Local proposals require review. Confirmed skills remain self-reports. Education, qualifications, projects, certifications and general goals do not change the learned ranking. Free-text résumé notes are stripped from the exploration profile | [Parser](../backend/app/services/resume_parser.py), [explore](../frontend/src/App.tsx) → local profile, comparison and optional owner storage |
| Evidence preparation | Group eligible snapshot facts by job and family, up to six facts per passage. SHA-256 binds canonical payload and generation. MiniLM encodes title, topic and excerpt into normalized float32 rows [10908,384] | [Corpus](../backend/app/services/evidence_corpus.py), [index](../backend/app/services/retrieval.py) → local Chroma cosine collection. Separate from the 126-label graph index |
| Local evidence request | Job, one of four topics, optional query and limit. Encode [1,384], filter by occupation and topic, verify IDs and excerpts against freshly reconstructed passages. Return up to six, threshold 0.30 only for explicit free text. Neither ratings nor student traits form this query | [Career route](../backend/app/routes/careers.py) → [retrieve](../backend/app/services/retrieval.py) → evidence browser |
| Consented explanation | Check origin, adult permission, catalogue generation and recomputed membership. Profile interests, preferred activities, subjects and positive skills can identify separate graph matches. For each of overview, interests, activities and skills retrieve up to six passages using fixed prompts. Join by source reference and fact. Limit to 12 options. If none match, allow a verified description alone or abstain | [Route](../backend/app/routes/recommendations.py), [ranking](../backend/app/services/ranking/learned.py), [evidence_for](../backend/app/services/explanations.py) → provider context |
| Extractive RAG | Gemini receives the public career title and options with a category, local reason number, quote and citation ID. It chooses one to three ordered tuples with a focus. Strict schema, completion status and exact local checks reject invented or duplicate selections. The server writes the sentences, including any student wording or skill context locally | [Provider](../backend/app/services/gemini.py) → [validate_claims](../backend/app/services/explanations.py) → [panel](../frontend/src/components/ExplanationPanel.tsx). No free-form answer, rank override, graph write or automatic retry |
| Skill comparison | Join confirmed canonical skills to usable occupation IM observations. Return ordered skill rows with source evidence. Ambiguous reports stay unresolved. Conflicting or omitted possession stays unknown. Only explicit absence with importance ≥ 3 becomes a default need. Proficiency is not inferred | [compare_skills](../backend/app/services/gap_service.py) → [learning_need_ids](../backend/app/schemas/gaps.py) → planner |
| Roadmap | Recompute skills and validate selected objectives. Use the separate learning form’s budget, hours per week, target weeks and preferred types. Check provider, verification dates, prerequisite graph and cumulative cost. Prefer reusable feasible material, deduplicate steps and compute end week from cumulative known hours. Missing coverage is explicit | [Planner form](../frontend/src/pages/LearningPlanPage.tsx) → [resource matcher](../backend/app/services/resource_matcher.py) and [build_plan](../backend/app/services/learning_plan.py) → optional progress |
| Account history | Explicit owner-authorized saves only. Questionnaire values are recomputed locally for recommendations and excluded from stored history. No feedback, progress or saved records flow into training | [Owner routes](../backend/app/routes/accounts.py) → SQLite and dashboard |

RAG uses local MiniLM and ChromaDB vector retrieval over canonical occupational facts. No live Neo4j traversal is part of RAG. The graph, corpus and resource catalogue serve different purposes. Evidence is reconstructed from the public catalogue, never generated from a high TransE score. The contextual profile match can reveal a preference through the public option selected for transmission. External explanation remains optional. The model does not explain its hidden factors through Gemini.

## 3. Mathematics and independent checks

**Word2Vec and TransE.** For one positive dot product $z$ and five noise products $q_i$, skip-gram minimizes $\mathrm{softplus}(-z)+\sum_i\mathrm{softplus}(q_i)$. Positive pairs stay inside a document. Noise uses frequency to power 0.75 with replacement. Input rows start uniform in ±1/64, context zero. A [scalar test](../backend/tests/test_translation.py) checks the likelihood and accumulated gradients when a noise word repeats. The graph records retain entity means and losses, not the final token and context tables. No optimizer was replayed.

TransE uses $d=\|h+r-t\|_1$ and $[1+d^+-d^-]_+$. The active-margin test checks signed gradients. Entity rows are normalized after Adam steps. The relation table starts normalized and is subsequently unconstrained. Seed 909 consumes the same Gaussian draws for both starts. Inference ranks both endpoint directions across all 1,142 candidates. Independent sets of other true endpoints and sequential NumPy float32 L1 sums reproduced every archived Hits@1, Hits@10 and MRR summary to absolute 1e−12. Float64 changed four individual ranks across 31,632 queries, no Hits values, and at most 5.82 × 10⁻⁸ MRR. The original numbers stand.

**Negative exposure matters.** Reconstructing the CPU random stream for 40 permutations and corruptions, without updates, produced 1,265,280 negative draws per real graph fit. None was a training positive. Of those draws 93,880 hit 3,907 distinct validation positives and 95,323 hit 3,896 distinct graph-test positives. These are deterministic sampler reconstructions given the pinned execution order, not saved training logs. Held identities were not supplied to the sampler. It could penalize real links as unknowns. Filtering at evaluation removes other known positives from candidates and cannot undo those training gradients. This is false-negative exposure under a train-only rejection policy, not evidence of positive-label leakage. Do not claim that graph test pairs were wholly unseen or that the link scores validate novel facts.

**Conventional models.** [Original GCN](../ml/models/gcn_ranker.py) uses two PyG layers with 388→64→32. The optimized [development network](../ml/scibs_dev/network.py) uses $S=D^{-1/2}(A+I)D^{-1/2}$, $H_1=SXW_1+b_1$, $H_2=H_1+S\operatorname{Dropout}(\operatorname{ReLU}(H_1))W_2+b_2$. At inference dropout is disabled. Center selected job rows before adding factors. GMF uses $p_i\odot q_j$. Its 132-input served projection differs from the 12-input matched comparison. The [independent dense calculation](../evaluation/audit_frozen.py) does not call PyG normalization or the model forward methods.

**Historical one-hop MiniLM comparator.** With $p=W_xx+b_x$, $m_e=W_vv_e+R_r+w_ea$, attention uses $\operatorname{softmax}_e(p^\top m_e/\sqrt{32})$. Invalid logits become negative infinity before softmax. The [implementation](../ml/joint/model.py) broadcasts [B,32] against [48,32,66] to [48,B,66]. Pooled context transposes to [B,48,32]. Concatenate $p\odot h$ with $p\odot q$ to give [B,48,64]. One linear readout plus shared and job biases gives a scalar. The 14,548 parameters include Gaussian-initialized free factors and job biases initialized from training means through a clipped logit. The head is additive across the two product blocks, without an extra cross-product between them.

**Primary model.** [sample and propagate](../ml/joint/kgcn.py) gather eight slots once per active node with seed 910. Draw without replacement when possible, otherwise with replacement. Reverse relations negate their vector. The first 48 compact indices are always roots. The first layer updates 137 nodes from 573 compact inputs and the second updates 48 roots from those 137. Student times relation transpose is [B,5]. Signed indexing expands this to [B,137,8], then [B,48,8]. Equal relation types receive equal weight. With only a single type the weights are uniform, even though the query changes. Relation vectors start at TransE values and adapt. Entity coordinates remain fixed. Sum, Concat and Neighbor respectively apply a sigmoid affine layer to self plus mean, concatenation, or mean alone. The weighted head uses $0.5(p\odot q)+0.5(p\odot h)$ before readout. Its coefficients are fixed vector weights. The API's null `gcn_weight` means no independent score interpolation.

**Forward and backward computation.** Start with $h_v^0=E_v$. For a signed relation index $r$, set $R^*_r=\mathrm{sign}(r)R_{|r|-1}$. With student $p=W_xx+b_x$, the two stages compute

$$a_{ive}=\mathrm{softmax}_{e\in N(v)}(p_i^\top R^*_{r_e}),\qquad
h_{iv}^{l+1}=\sigma\big(W_l(h_{iv}^l+\sum_{e\in N(v)}a_{ive}h_{i,t(e)}^l)+b_l\big).$$

The second layer uses updated neighbor states. Each layer uses the same signed relation lookup. For job $j$ the [actual readout](../ml/joint/kgcn.py) is

$$z_{ij}=\tfrac12(p_i\odot h^2_{ij})+\tfrac12(p_i\odot q_j),\qquad
s_{ij}=w^\top z_{ij}+b+b_j.$$

There are 4,308 trainable scalars. The student projection contributes 416, relations 160, two affine layers 2,112, occupation factors 1,536, occupation offsets 48, readout 33 and threshold gaps 3. Frozen entities and integer sample buffers do not receive updates. With scalar loss derivative $d$, each product receives $dw/2$. The factor derivative is $dw\odot p/2$. The context receives the same local derivative, then backpropagates through sigmoid, Sum and softmax. For neighbor values $h_e$ with mean $m$, the energy derivative is $a_e(h_e-m)^\top\nabla_m L$. The student receives direct contributions from both products and the relation query path.

[Training](../ml/joint/kg_study.py) used 50 full-batch Adam steps at 0.01 and weight decay 0.0001. [Recorded](methodology/joint/translation/results.json) seed-42 first-step gradient norms were 0.004349 for the student weights, 0.00000786 for relations, 0.000149 and 0.001277 for the two layer weights, 0.001842 for factors and 0.005155 for the head weights. They establish gradient flow, not a performance advantage.

**Generated factors, research extension only.** In CC-KG1 the factor is tanh of an affine map on the first-neighbor mean of entity plus signed relation. The separate [occupation holdout](../ml/cold_start/model.py) generates it from mean typed, value-scaled MiniLM messages and uses no job intercept. Both remove job lookup factors. The former still requires compatible entity embeddings. No sampled-model cold-start evaluation occurred. The one-hop experiment uses [204,40] training labels and [43,8] evaluation labels in each of six folds. Selection precedes pair enumeration. The old cohort construction remains outcome-dependent. No fold weights were retained.

**Loss and gradients.** Four cuts are cumulative sums of three softplus gaps after prepending zero and subtracting the mean. Logits are $s-c_k$ and expected interest is $1+\sum_k\sigma(s-c_k)$. [BCE](../ml/scibs/models.py) averages all observed exceedance labels. [Pairwise loss](../ml/scibs_dev/network.py) averages $\operatorname{softplus}(s_{il}-s_{ij})$ for strict preferences $y_{ij}>y_{il}$. Missing values compare false, ties are omitted. Mean logits differ by the scalar score difference because common cuts cancel. Half of each loss forms the combined objective. The preferred-score pair derivative is $-\sigma(s_{il}-s_{ij})/(2|P|)$. Stable softplus and BCE-with-logits avoid manual log-of-zero. Models use PyTorch affine defaults, normally initialized free factors with SD 0.2, zero raw cut gaps and training-only offsets where applicable.

[New directional checks](../backend/tests/test_translation.py) compared autograd to centered differences of an independent float64 likelihood with missing targets, across every parameter block in Joint, weighted KG and generated KG. The numerical reference uses one logit difference for each strict pair. [Inductive checks](../backend/tests/test_cold_start_joint.py) test the same property on the occupation-holdout model. [Analytical trace](../ml/joint/trace.py) independently checks the attention Jacobian, relation, feature, observation and factor derivatives. These are connectivity and arithmetic checks, not estimates of practical importance.

## 4. Rehearsal with actual parameters

Use [the recorded trace](executed_trace.json) and [its generator](../evaluation/trace_lineage.py). Read coordinate zero below as a worked example. Dot products and the readout use every coordinate. Trace arrays contain both complete student vectors, both interaction vectors and rankings. Only small excerpts of frozen entity and factor rows are reproduced. Each neighbor row gives relationship, element ID, label, source line including header, raw value, normalized value, energy and attention.

The fictional spatial preset uses English, foreign language, athletics, science, spatial and mathematics levels [4,3,4,6,7,6]. For each level L enter ten responses equal to L except positions 4 and 7 set to 8−L. After keying, [6,7,4,6,3,4] in model order becomes [0.967839,2.028041,−1.089589,0.942042,−0.971363,−0.728390,0,0,0,0,0,0]. Select Mathematicians (15-2021.00) and the `joint_kg_weighted` entry in the JSON. The adjacent MiniLM trace is preserved solely for historical comparison.

| Operation | Primary weighted Sum |
|---|---|
| Student projection | 1.6370052 |
| Graph input | Eight sampled slots. Science, Essential Skills line 2592, IM 3.62 passes eligibility. Its value is not multiplied into attention |
| Embeddings | Word2Vec occupation and Science 0.1784052 and 0.2205960 → TransE 0.3357815 and −0.1377269. Essential-skill relation 0.1127265 → −0.0504828 after joint fitting |
| Energy → normalized attention | Science −3.996364 → 0.0003024. Thinking Creatively 3.147505 → 0.382950 |
| Root propagation | Layer one summary −0.094217 → output 0.540215. Updated neighbors yield layer two summary 0.494631 → output 0.4869379 |
| Factor and two products | q = 0.2797429. Graph 0.7971199. GMF 0.4579406 |
| Fusion and scalar | 32 coordinates starting with (0.7971199 + 0.4579406)/2 = 0.6275302. 2.065369 − 1.950159 = 0.115210 |
| Four exceedance logits | 1.514013, 0.554210, −0.337022, −1.270361 |
| Sigmoids | 0.819655, 0.635112, 0.416533, 0.219195 |
| One plus sum, rank | 3.090495, second. Aerospace Engineers lead at 3.189918 |

The tails are nested events, so they need not sum to one. Attention indicates how a message is pooled. Its weight alone cannot explain a favorable score. The 48 ordered codes and float ratings agreed exactly with the in-process HTTP endpoint `POST /recommendations/learned`. The [independent NumPy verifier](../evaluation/verify_translation.py) checks raw keying, each layer’s energies, weights, means and outputs, both products, fusion, scores, logits and ordered ratings on all three presets. This example has no ground-truth ratings.

## 5. Correspondence to the base paper

Source for the equation and section references below is [Xu and Gao, Discover Artificial Intelligence, §§2–4](https://link.springer.com/article/10.1007/s44163-026-00996-9). Classification applies to the closest implemented path. Faithfulness of an operation does not imply replication of the full method. CC-KG1 is the closest mathematical comparison.

| Component | Classification | Decision and justification |
|---|---|---|
| §2.1 sources, entities and acquisition | Deliberately adapted | Curated occupational observations and separately permissioned ratings give measurable labels. There is no asserted student node in O*NET |
| §2.2 NLP extraction, clustering, expansion and expert review | Missing | Source IDs replace automatic parsing. Independent review of the crosswalk remains necessary for construct validity |
| §2.2 directed triples and Neo4j | Faithfully implemented | Typed endpoints preserve occupational provenance. Computation uses aligned arrays |
| §2.2 Word2Vec plus TransE | Deliberately adapted | Explicit skip-gram, pooling, L1 and corruption choices. Relationship recovery ends at evaluation to protect verified facts |
| §3.1 separate branch pretraining | Missing | Only public representations are pretrained. Both recommender branches learn under one supervised objective |
| §3.2 Eqs. 1–2 student–relation dot and weighted neighbor sum | Faithfully implemented | Signed relation lookup implements direction. Dot product follows the stated inner product |
| Eq. 3 normalization | Deliberately adapted | Ordinary neighbor softmax resolves ambiguous function notation |
| Eq. 4 fixed samples and receptive fields | Faithfully implemented | k = 8, H = 2, explicit replacement for small degree and fixed draws |
| Eq. 5 student/job representation | Deliberately adapted | Projected student interacts with propagated root through multiplication |
| Eqs. 6–8 Sum, Concat, Neighbor | Faithfully implemented | Follow displayed equations where prose differs. Sigmoid after shared affine transformation per layer |
| §3.3 Eq. 9 GMF | Faithfully implemented | Elementwise latent interaction. Student representation comes from features |
| §3.4 Eq. 10 weighted fusion | Deliberately adapted | Fixed equal coefficients on vectors before readout. Concatenation comparison permits separate block coefficients |
| Eqs. 11–12 output, sampling and regularization | Deliberately adapted | Ordered responses give four binary thresholds and within-student pairs. Adam weight decay. No fictitious negative student labels |
| Typed value attention, generated factors, controls | Extended beyond the paper | Separate tests of observed values, semantic context, endpoint identity and transfer across occupations |
| §4.1 datasets, environment and settings | Deliberately adapted | Torch CPU and width 32 on O*NET and SCIBS. No claim of matching TF, JD or TREC data or hardware |
| §4.1 paper comparator suite | Missing | Ten external systems were not reproduced. Internal controls address narrower attribution questions |
| §4.2 neighborhood sensitivity and aggregator comparison | Deliberately adapted | One/two hops and all three operators, no broad parameter or binary ACC/AUC sweep |
| §4.2 completion comparison | Deliberately adapted | Both initializations, filtered ranks and explicit split. Negative exposure qualifies interpretation |
| §4.3 performance, repeated runs and statistics | Deliberately adapted | Observed ratings, graded NDCG and errors, paired student bootstrap. No 100-run Wilcoxon or equivalent significance claim |
| §4.3 timing and complexity | Deliberately adapted | Local fit time, warm forward latency and trainable counts. End-to-end deployment latency remains unknown |
| §4.3 withheld-user cold start | Missing | Existing student-disjoint development comparison and occupation holdout answer different questions from the paper's withheld-user experiments |
| §4.4 scaling study | Missing | One fixed catalogue size supports no scaling conclusion |
| §4.5 module ablations | Extended beyond the paper | Objective-matched endpoint, degree and graph-free comparisons in addition to component removal |
| §4.6 t-SNE examples | Missing | Trace actual operations instead. Neither visualization nor attention establishes causal explanation |

No displayed equation was found to be **incorrectly implemented** under the specified interpretations. The training and evaluation differences prevent a claim of exact reproduction. Additional benchmark systems and dimensionality plots are unnecessary for the stated research question.

## 6. What the experiments establish

* [Original student test](../evaluation/scibs_results.md) concerns earlier models only. [Optimized standalone models](scibs_dev/README.md) and the joint work use the reused 43-person validation cohort. The historical independent score blend selected zero GCN, so skipping that branch preserves its result.
* [Matched combined-loss comparison](methodology/joint/supplement.md) gives 0.65055 vs 0.64427 NDCG@10 for true vs rewired edges, paired difference +0.00628 [0.00154, 0.01137]. The lower bound does not clear +0.020. Degree alone reached 0.64778 and the difference was inconclusive. Free job effects could absorb much of the signal. That mechanism remains a hypothesis.
* [CC-KG1](methodology/joint/translation/results.md) uses 50 final-step updates per arm and seeds 42, 73, 101. Sum 0.64351 minus its same-budget Joint reference 0.64423 gives −0.00072 [−0.00929, 0.00750]. Neighbor 0.64521, GCN 0.64516, rewired 0.64471, text 0.64347, weighted 0.63629 and generated 0.48872 did not establish a performance case for promotion. The reference here differs from the earlier selected epochs. Matched objectives do not equalize 2,036–18,036 parameters or full versus masked public adjacency. Equal parameter counts can also hide inactive paths in self-only controls. Graph-test MRR changed from 0.074591 to 0.082883 with text initialization. Link recovery and student ranking are different outcomes.
* [Occupation holdout](cold_start/results.md) gives NDCG@5 of 0.62443 vs 0.57195 rewired. Title and description alone reached 0.66463 and 0.66889. This six-fold result is archived. It cannot establish accuracy for the remaining catalogue.

Recomputed the two NDCGs (linear gain rating minus one, log base two discount, stable code order), MAE and mean within-student RMSE on observed validation entries for six saved Joint states and five seed-42 CC-KG1 states. All 44 estimates agreed with the records within 8.87 × 10⁻⁸. The other seeds for the sampled variants, unsaved controls, historical training curves and bootstrap replicates were not independently refitted or reconstructed. Intervals condition on these models and occupations and do not correct repeated development decisions.

## 7. Strategy boundaries and findings

[Lexical](../backend/app/services/ranking/baseline.py) matches explicit, positive, deduplicated terms against source facts. [Graph and semantic graph](../backend/app/services/ranking/graph.py) share traversal. For each term retain up to five candidate concepts, scoring exact as 1, lexical as 0.85 or cosine ≥ 0.55 for eligible non-skill inputs. Ambiguous skills require resolution. Retain the maximum strength times normalized observation per occupation per term. Discard terms matching more than half the catalogue. Sort summed alignment before preparation, then title and code. Full-catalogue output collapses specializations. There is no trainable graph convolution in this path.

[Learned routing](../backend/app/services/ranking/learned.py) chooses one frozen family. The research selector's `combined` uses mean ranks of semantic matches and legacy GMF on their intersection. `joint_combined` instead denotes a loss choice, `joint_kg_concat` a neighborhood operator, and `joint_kg_weighted` an interaction readout. The historical lab is a separate simulator. The new strategies run through the main API. The cold-start study, diagnostics and model ablations are deliberately offline. No service writes TransE ranks to the fact graph. Catalogue evidence can describe a career but cannot reveal why the neural head chose it.

Severity describes impact on interpretation or operation. A high research limitation restricts the conclusion even when implementation follows protocol.

| Severity | Source and issue | Disposition |
|---|---|---|
| High | [corrupt](../ml/joint/translation.py) rejects training positives only. Many withheld links occur as negative draws | §3 quantifies exposure. Preserve the declared design. Future work must specify unknown versus negative semantics and report exposure before interpreting recovery as untouched-pair performance |
| High | [exploratory grouping](../ml/scibs/exploratory.py) uses response vectors. No verified person-level duplicate adjudication | Hold cohort fixed. Occupation outcomes are excluded from fold fitting but strict outcome-independent cohort selection cannot be claimed |
| High | [mapping](../ml/scibs/mapping.py) and [scoring](../ml/scibs/scoring.py) map approximate titles and substitute demonstration wording | Retain provisional, fictional scope. No instrument validation or independent mapping approval inferred from owner-confirmed analysis access |
| High | [development studies](../ml/scibs_dev/experiment.py) reuse 43 students and multiple contrasts | Report development comparisons. Independent claims require the [fresh study](methodology/joint/independent.md) |
| Medium | [sampled loader](../ml/joint/kg_frozen.py) previously accepted a different sorted 48-code manifest alongside valid weights | Fixed. Pin ordered codes independently and require matching generation on every read. [Regression](../backend/tests/test_translation.py) rejects substitution. Current predictions were aligned before correction |
| Medium | [CC-KG1 study](../ml/joint/kg_study.py) matches objective and updates but varies capacity and graph visibility | Compare matched controls first. Cross-family differences cannot isolate a single change |
| Medium | [cold study](../ml/cold_start/study.py) and [public training](../ml/joint/translation.py) retain partial traces or pooled representations | No independent replay of unavailable tensors. The submission omits private data and weights by design |
| Low | [frozen CLI](../ml/joint/frozen.py) described an in-memory refit as read-only verification | Corrected help and error. Use `evaluation.verify_joint` for no-training checks |
| Low | [foundation test](../backend/tests/test_foundation.py) inherited an isolated database path | Cleared the relevant environment override in the defaults test and checked precedence. Production configuration unchanged |
| Low | [graph ranks](../ml/joint/translation.py) near ties depend on accumulator precision | Report native and double precision sensitivity. No changed table entries at published precision |
| Low | [strategy names](../frontend/src/api/learned.ts) and staged reports can conflate score blending, joint loss and weighted fusion | Added explicit execution diagram, selector glossary and paired trace. Preserve compatibility keys |
| Low | [installation](../pyproject.toml) backend-only package discovery and optional workbook dependency | Run from a full checkout using the documented complete environment. Declared defusedxml directly in the training extra for workbook parsing. Previously only the résumé extra supplied it |

No source inconsistency justified refitting, changing labels, replacing models or invalidating archived estimates under their original protocols. No files were removed. Extracted the unchanged skip-gram expression into one directly testable function. The [inventory decision](file_audit.md) explains retained comparisons. See [verification](verification.md) for the commands and limits of the run.
