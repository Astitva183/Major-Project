# Career Compass · end-to-end methodology audit

**Audited baseline** [876b4ce](https://github.com/navadeep-17/Major-Project/tree/876b4ce). The corrections packaged with this report preserve the release, training schedules, archived measurements and checkpoint bytes. [Numerical record](executed_trace.json) · [Joint study](methodology/joint/README.md) · [Translation comparison](methodology/joint/translation/README.md) · [File classification](file_audit.md)

## Decision for the project guide

The research question is whether the **correct typed occupational neighbors** add useful information beyond student features and learned occupation effects. Keep **Joint with combined ordinal and ranking loss**, implemented in [Joint.components](../ml/joint/model.py) and served as `joint_combined`, as the primary research candidate. It is the candidate in the [prospective design](methodology/joint/independent.md), has an objective-matched randomized comparison, and supports a numerical audit of both branches. This choice does not assert a leaderboard win. The ordinary application opens on `semantic_graph`. Neither is a validated suitability model.

The sampled TransE family is an implemented comparison inside the same recommendation service. Use `joint_kg_weighted` to demonstrate the paper's relation function, second hop and weighted fusion. The one-hop primary model does **not** run Word2Vec or TransE. A single chain containing every milestone would be a false account of execution. The two paths below use the same fictional student, job, output scale and endpoint.

**Readiness.** No further model development is needed for a supervised demonstration of this bounded exploratory study. Correctness of the executed computations is supported. Independent superiority, transport to a fresh cohort, permission to distribute participant material, and career suitability are outside this conclusion.

## 1. Executed architecture

```mermaid
flowchart TD
    Z[O*NET 31.0 ZIP] --> I[Validated catalogue generation]
    I --> G[Typed public graph in memory]
    G --> DB[Neo4j mirror and integrity checks]
    G --> M[126 MiniLM concept vectors]
    I --> L[Lexical facts]
    G --> S[Source-backed graph matching]
    M --> S
    G --> P[39540 eligible triples]
    M --> C[Conventional symmetric GCN]
    P --> C
    M --> A[Primary one-hop attention]
    P --> A
    I --> W[Word2Vec on entity text]
    W --> T[TransE]
    P -->|31632 public training edges| T
    T --> D[Filtered link evaluation only]
    T --> K[Sampled two-hop comparison]
    P -->|training adjacency only| K
    B[SCIBS plus codebook and crosswalk] --> U[204 train and 43 development students]
    U -->|observed training labels only| O[Ordinal and strict pair objective]
    U -->|fit scales on training rows| X[12 features]
    X --> Q[Shared student projection per fit]
    Q --> A
    Q --> K
    Q --> F[GMF product with occupation factor]
    A --> H[Graph product]
    K --> H
    H --> J[Within-model concatenation or weighted addition]
    F --> J
    J --> O
    O --> R[Separate frozen states]
    V[Fictional 60 answers] --> E[Key and encode with frozen scales]
    E --> R
    R --> Y[48 expected interests sorted descending]
    S --> Y2[Separate semantic context and optional legacy rank comparison]
    L --> UX[Career exploration]
    Y2 --> UX
    Y --> UX
    C --> UX
    I --> EV[Verified evidence for explanations only]
```

Arrows into shared boxes denote alternatives or training dependencies. Each trained joint variant has its own projection and weights. No validation outcomes, account data, résumé, LLM output, user feedback or inferred triple enters the frozen scorer. Neo4j is an optional queryable mirror. Disconnecting Bolt does not disconnect the graph computation.

## 2. Source-to-consumer ledger

| Input | Actual operation and output | Producer → consumer |
|---|---|---|
| Pinned US O*NET 31.0 text ZIP | Verify archive and table schemas, join code, element and scale, retain provenance and missing families. Publish content-addressed records for 1,016 occupations. Reimport with the recorded date reproduced the current generation. | [import_release](../scripts/import_onet.py) → [CatalogueRepository](../backend/app/repositories/catalogue.py) |
| Occupation details | 10,050 entities = 1,016 occupations + 126 skill, interest and activity concepts + 8,908 software entities. Each of 251,592 source observations points from an occupation to a concept or software example. Generation-qualified IDs isolate releases. Software identity includes the example hash. | [graph_from_snapshot](../backend/app/services/graph_service.py) → [graph index](../backend/app/services/ranking/graph.py), [optional Neo4j](../scripts/build_graph.py) |
| Interest, skill and activity tables | Discard suppressed or irrelevant rows. Require OI ≥ 4 for interests or IM ≥ 3 otherwise. Exclude software for learned research. In order, career interests 1,958, specific interests 2,129, essential skills 5,909, transferable skills 6,974, work activities 22,570. Independently re-read five TSVs and matched every job, type, concept and normalized value. | [GraphIndex.build](../backend/app/services/ranking/graph.py) → [observations](../ml/joint/model.py) |
| Concept names | Pinned MiniLM unit vectors [126,384], aligned by UID. Query vectors score cosine similarity. Conventional features append four type flags. Occupation semantic coordinates start at zero. | [encode/read_index](../backend/app/services/embeddings.py) → [export_graph](../ml/export_graph.py), Joint, semantic retrieval |
| Filtered graph | Conventional features [1142,388], edge index [2,79080], both directions and 1,142 normalization loops. Joint uses [48,66] ID, type, OI/7 or IM/5 and mask arrays. There are 2,082 valid slots. It aggregates concept → job and never feeds another job back into the primary layer. | [panel](../ml/joint/model.py) → [frozen.restore_state](../ml/joint/frozen.py) and [verify_joint](../evaluation/verify_joint.py) |
| Entity names and definitions | 1,142 documents, 36,934 tokens, 5,303 word types, 140,884 ordered window pairs. Two [5303,32] tables produce [1142,32] normalized mean input vectors. Only pooled vectors were retained. | [word2vec](../ml/joint/translation.py) → TransE initialization and self-only control |
| 39,540 distinct directed triples | Python seed 907, mask before reciprocal traversal, keep training support for active endpoints and relations. [31632,3] train, [3954,3] validation, [3954,3] graph test. Entity [1142,32] and relation [5,32] vectors. Only training adjacency and fitted vectors enter the sampled recommendation arm. | [split, fit, filtered](../ml/joint/translation.py) → [neighborhood](../ml/joint/kgcn.py) and evaluation |
| SCIBS dictionary, comparison workbook and pinned CSV | Resolve variable names explicitly, normalize numeric IDs, reject invalid ranges and treat blanks as missing. 292 × 261 raw shape. Six allowed 1–7 self-concept composites and 82 candidate 1–5 integer interest targets. No stereotypes or demographics as predictors. | [mapping.audit](../ml/scibs/mapping.py), [parse](../ml/scibs/data.py) → [exploratory.panel](../ml/scibs/exploratory.py) |
| Crosswalk and duplicate handling | 34 exclusions, 48 distinct sorted O*NET codes. Collapse one identical vector of six predictors and 48 mapped responses including missingness, retaining lower numeric ID. SHA-256 order of `scibs-v1/42/` plus normalized ID. 291 units → 204/43/44 by rounded boundaries. | [representatives](../ml/scibs/exploratory.py) → [split and partition](../ml/scibs/data.py) → locked [development loader](../ml/scibs_dev/data.py) |
| Training and development matrices | X [204,6] and [43,6], Y [204,48] and [43,48], 9,763 and 2,056 observed. Training population SD and means, unit fallback for zero SD, missing standardized value zero plus six flags → [204,12] and [43,12]. | [fit_encoder, transform](../ml/scibs/models.py) → [joint study](../ml/joint/study.py), [CC-KG1](../ml/joint/kg_study.py), [cold study](../ml/cold_start/study.py) |
| Historical 60 keyed item columns | Predictor-only join, separate training scales and 60 flags. 12 + 60 + 60 = 132 inputs for optimized standalone GMF. No additional item coordinates feed either joint architecture. | [questionnaire/features](../ml/scibs_dev/data.py) → [historical predictor](../ml/scibs_dev/demo.py) |
| Application questionnaire | Require 60 integers 1–7. Reverse positions 4 and 7 of each block once. Compute means and reorder to Math, Spatial, English, Science, ForLang, Athletic. No missing answers accepted. Never double-reverse archived keyed items. | [score_answers](../ml/scibs/scoring.py) → [learned_preview](../backend/app/services/ranking/learned.py) |
| Frozen inference | Scores [B,48], four logits per job [B,48,4], expected interest [B,48]. Descending expected rating then ascending code, without calibration to career success. Verify generation, SHA and 48 code identities. | [learned route](../backend/app/routes/recommendations.py) → [strategy registry](../frontend/src/api/learned.ts) → [results](../frontend/src/pages/LearnedResults.tsx) |

### Evidence actually checked

The [lineage audit](../evaluation/audit_lineage.py) read the original file for checksum and ID ordering. It verified the pinned questionnaire prefix, decoded ratings only for the 248-row development prefix containing the duplicate and exactly reproduced the 247 exported rows and 11,819 observed mapped ratings. No test object or remaining raw outcome rows were decoded. The 44-person partition size and original performance are historical evidence, not a new validation. The identifier split cannot establish that every ID corresponds to a different individual.

All 1,219 observed training composites matched the already-keyed item means. There were 86 missing training items and nine missing development items. Four missing composite cells had some available items, explaining why 1,220 of 1,224 cells matched when missing/missing was counted. The application uses complete fictional inputs. Equality of numerical encoding cannot validate the wording of the demonstration instrument.

Both workbooks reproduced the pinned mapping and the exact serving order. Examples of residual ambiguity include Babysitter → Childcare Workers, Ballet Dancer → Dancers, Geologist → Geoscientists and Company Treasurer → Treasurers and Controllers. The dental-assistant link to hygienists was already excluded. No verified replacement label was available. Source agreement is weaker than independent expert review.

The populated local Neo4j lab was started, verified without import and stopped. [Database verification](../evaluation/verify.py) compared the generation, labels, node properties, directed endpoints and edge properties and exercised three occupation traversals. [Lab checks](../scripts/neo4j_lab.py) verified constraints and indexes. The graph used during fitting is independently reconstructed in memory from that same catalogue. Software and alternate scales explain why the model does not have 251,592 messages. A live database is unnecessary for prediction.

## 3. Mathematics and independent checks

**Word2Vec and TransE.** For one positive dot product $z$ and five noise products $q_i$, skip-gram minimizes $\mathrm{softplus}(-z)+\sum_i\mathrm{softplus}(q_i)$. Positive pairs stay inside a document. Noise uses frequency to power 0.75 with replacement. Input rows start uniform in ±1/64, context zero. A [scalar test](../backend/tests/test_translation.py) checks the likelihood and accumulated gradients when a noise word repeats. The graph records retain entity means and losses, not the final token and context tables. No optimizer was replayed.

TransE uses $d=\|h+r-t\|_1$ and $[1+d^+-d^-]_+$. The active-margin test checks signed gradients. Entity rows are normalized after Adam steps. The relation table starts normalized and is subsequently unconstrained. Seed 909 consumes the same Gaussian draws for both starts. Inference ranks both endpoint directions across all 1,142 candidates. Independent sets of other true endpoints and sequential NumPy float32 L1 sums reproduced every archived Hits@1, Hits@10 and MRR summary to absolute 1e−12. Float64 changed four individual ranks across 31,632 queries, no Hits values, and at most 5.82 × 10⁻⁸ MRR. The original numbers stand.

**Negative exposure matters.** Reconstructing the CPU random stream for 40 permutations and corruptions, without updates, produced 1,265,280 negative draws per real graph fit. None was a training positive. Of those draws 93,880 hit 3,907 distinct validation positives and 95,323 hit 3,896 distinct graph-test positives. These are deterministic sampler reconstructions given the pinned execution order, not saved training logs. Held identities were not supplied to the sampler. It could penalize real links as unknowns. Filtering at evaluation removes other known positives from candidates and cannot undo those training gradients. This is false-negative exposure under a train-only rejection policy, not evidence of positive-label leakage. Do not claim that graph test pairs were wholly unseen or that the link scores validate novel facts.

**Conventional models.** [Original GCN](../ml/models/gcn_ranker.py) uses two PyG layers with 388→64→32. The optimized [development network](../ml/scibs_dev/network.py) uses $S=D^{-1/2}(A+I)D^{-1/2}$, $H_1=SXW_1+b_1$, $H_2=H_1+S\operatorname{Dropout}(\operatorname{ReLU}(H_1))W_2+b_2$. At inference dropout is disabled. Center selected job rows before adding factors. GMF uses $p_i\odot q_j$. Its 132-input served projection differs from the 12-input matched comparison. The [independent dense calculation](../evaluation/audit_frozen.py) does not call PyG normalization or the model forward methods.

**Primary joint model.** With $p=W_xx+b_x$, $m_e=W_vv_e+R_r+w_ea$, attention uses $\operatorname{softmax}_e(p^\top m_e/\sqrt{32})$. Invalid logits become negative infinity before softmax. The [implementation](../ml/joint/model.py) broadcasts [B,32] against [48,32,66] to [48,B,66]. Pooled context transposes to [B,48,32]. Concatenate $p\odot h$ with $p\odot q$ to give [B,48,64]. One linear readout plus shared and job biases gives a scalar. The 14,548 parameters include Gaussian-initialized free factors and job biases initialized from training means through a clipped logit. The head is additive across the two product blocks, without an extra cross-product between them.

**Sampled variant.** [sample and propagate](../ml/joint/kgcn.py) gather eight slots once per active node with seed 910. Draw without replacement when possible, otherwise with replacement. Reverse relations negate their vector. The first 48 compact indices are always roots. The first layer updates 137 nodes from 573 compact inputs and the second updates 48 roots from those 137. Student times relation transpose is [B,5]. Signed indexing expands this to [B,137,8], then [B,48,8]. Equal relation types receive equal weight. With only a single type the weights are uniform, even though the query changes. Relation vectors start at TransE values and adapt. Entity coordinates remain fixed. Sum, Concat and Neighbor respectively apply a sigmoid affine layer to self plus mean, concatenation, or mean alone. The weighted head uses $0.5(p\odot q)+0.5(p\odot h)$ before readout. Its coefficients are fixed vector weights. The API's null `gcn_weight` means no independent score interpolation.

**Generated factors.** In CC-KG1 the factor is tanh of an affine map on the first-neighbor mean of entity plus signed relation. The separate [occupation holdout](../ml/cold_start/model.py) generates it from mean typed, value-scaled MiniLM messages and uses no job intercept. Both remove job lookup factors. The former still requires compatible entity embeddings. No sampled-model cold-start evaluation occurred. The one-hop experiment uses [204,40] training labels and [43,8] evaluation labels in each of six folds. Selection precedes pair enumeration. The old cohort construction remains outcome-dependent. No fold weights were retained.

**Loss and gradients.** Four cuts are cumulative sums of three softplus gaps after prepending zero and subtracting the mean. Logits are $s-c_k$ and expected interest is $1+\sum_k\sigma(s-c_k)$. [BCE](../ml/scibs/models.py) averages all observed exceedance labels. [Pairwise loss](../ml/scibs_dev/network.py) averages $\operatorname{softplus}(s_{il}-s_{ij})$ for strict preferences $y_{ij}>y_{il}$. Missing values compare false, ties are omitted. Mean logits differ by the scalar score difference because common cuts cancel. Half of each loss forms the combined objective. The preferred-score pair derivative is $-\sigma(s_{il}-s_{ij})/(2|P|)$. Stable softplus and BCE-with-logits avoid manual log-of-zero. Models use PyTorch affine defaults, normally initialized free factors with SD 0.2, zero raw cut gaps and training-only offsets where applicable.

[New directional checks](../backend/tests/test_translation.py) compared autograd to centered differences of an independent float64 likelihood with missing targets, across every parameter block in Joint, weighted KG and generated KG. The numerical reference uses one logit difference for each strict pair. [Inductive checks](../backend/tests/test_cold_start_joint.py) test the same property on the occupation-holdout model. [Analytical trace](../ml/joint/trace.py) independently checks the attention Jacobian, relation, feature, observation and factor derivatives. These are connectivity and arithmetic checks, not estimates of practical importance.

## 4. Rehearsal with actual parameters

Use [the recorded trace](executed_trace.json) and [its generator](../evaluation/trace_lineage.py). Read coordinate zero below as a worked example. Dot products and the readout use every coordinate. Trace arrays contain both complete student vectors, both interaction vectors and rankings. Only small excerpts of frozen entity and factor rows are reproduced. Each neighbor row gives relationship, element ID, label, source line including header, raw value, normalized value, energy and attention.

The fictional spatial preset uses English, foreign language, athletics, science, spatial and mathematics levels [4,3,4,6,7,6]. For each level L enter ten responses equal to L except positions 4 and 7 set to 8−L. After keying, [6,7,4,6,3,4] in model order becomes [0.967839,2.028041,−1.089589,0.942042,−0.971363,−0.728390,0,0,0,0,0,0]. Use seed 42 in both paths. Select Mathematicians (15-2021.00) to see how two independently fitted encoders use the same input.

| Operation | Primary `joint_combined` | Comparison `joint_kg_weighted` |
|---|---|---|
| Student projection | 1.2116832 | 1.6370052 |
| Graph input | 35 valid messages. Conventional, Career Interest Types line 1195, OI 5.03/7 = 0.718571 | Eight sampled slots. Science, Essential Skills line 2592, IM 3.62 passes eligibility. Its value is not multiplied into attention |
| Embeddings | MiniLM projection plus type and scaled observation | Word2Vec occupation and Science 0.1784052 and 0.2205960 → TransE 0.3357815 and −0.1377269. Essential-skill relation 0.1127265 → −0.0504828 after joint fitting |
| Energy → normalized attention | Conventional 1.424730 → 0.152998 | Science −3.996364 → 0.0003024. Thinking Creatively 3.147505 → 0.382950 |
| Root propagation | One pooled context 0.1761162 | Layer one summary −0.094217 → output 0.540215. Updated neighbors yield layer two summary 0.494631 → output 0.4869379 |
| Factor and two products | q = −0.0627853. Graph 1.2116832 × 0.1761162 = 0.2133971. GMF −0.0760759 | q = 0.2797429. Graph 0.7971199. GMF 0.4579406 |
| Fusion and scalar | 64 coordinates. 1.93663788 − 2.18304229 ≈ −0.246405 | 32 coordinates starting with (0.7971199 + 0.4579406)/2 = 0.6275302. 2.065369 − 1.950159 = 0.115210 |
| Four exceedance logits | 1.234010, 0.203177, −0.712985, −1.709819 | 1.514013, 0.554210, −0.337022, −1.270361 |
| Sigmoids | 0.774520, 0.550620, 0.328940, 0.153187 | 0.819655, 0.635112, 0.416533, 0.219195 |
| One plus sum, rank | 2.807266, fourth. Architects lead at 2.898709 | 3.090495, second. Aerospace Engineers lead at 3.189918 |

The tails are nested events, so they need not sum to one. Attention indicates how a message is pooled. Its weight alone cannot explain a favorable score. Both lists of 48 ordered codes and float ratings agreed exactly with the in-process HTTP endpoint `POST /recommendations/learned`. This example has no ground-truth ratings.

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
* [CC-KG1](methodology/joint/translation/results.md) uses 50 final-step updates per arm and seeds 42, 73, 101. Sum 0.64351 minus its same-budget Joint reference 0.64423 gives −0.00072 [−0.00929, 0.00750]. Neighbor 0.64521, GCN 0.64516, rewired 0.64471, text 0.64347, weighted 0.63629 and generated 0.48872 give no reason to promote Sum. The reference here differs from the earlier selected epochs. Matched objectives do not equalize 2,036–18,036 parameters or full versus masked public adjacency. Equal parameter counts can also hide inactive paths in self-only controls. Graph-test MRR changed from 0.074591 to 0.082883 with text initialization. Link recovery and student ranking are different outcomes.
* [Occupation holdout](cold_start/results.md) gives NDCG@5 of 0.62443 vs 0.57195 rewired. Title and description alone reached 0.66463 and 0.66889. This six-fold result is archived. It cannot establish accuracy for the remaining catalogue.

Recomputed the two NDCGs (linear gain rating minus one, log base two discount, stable code order), MAE and mean within-student RMSE on observed validation entries for six saved Joint states and five seed-42 CC-KG1 states. All 44 estimates agreed with the records within 8.87 × 10⁻⁸. The other seeds for the sampled variants, unsaved controls, historical training curves and bootstrap replicates were not independently refitted or reconstructed. Intervals condition on these models and occupations and do not correct repeated development decisions.

## 7. Strategy boundaries and findings

[Lexical](../backend/app/services/ranking/baseline.py) matches explicit, positive, deduplicated terms against source facts. [Graph and semantic graph](../backend/app/services/ranking/graph.py) share traversal. For each term retain up to five candidate concepts, scoring exact as 1, lexical as 0.85 or cosine ≥ 0.55 for eligible non-skill inputs. Ambiguous skills require resolution. Retain the maximum strength times normalized observation per occupation per term. Discard terms matching more than half the catalogue. Sort summed alignment before preparation, then title and code. Full-catalogue output collapses specializations. There is no trainable graph convolution in this path.

[Learned routing](../backend/app/services/ranking/learned.py) chooses one frozen family. The selector's `combined` uses mean ranks of semantic matches and legacy GMF on their intersection. `joint_combined` instead denotes a loss choice, `joint_kg_concat` a neighborhood operator, and `joint_kg_weighted` an interaction readout. The historical lab is a separate simulator. The new strategies run through the main API. The cold-start study, diagnostics and model ablations are deliberately offline. No service writes TransE ranks to the fact graph. Catalogue evidence can describe a career but cannot reveal why the neural head chose it.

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
