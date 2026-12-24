# What does the graph contribute to occupation-interest prediction?

**Historical record.** For the current default, see [CC-SK4 workflow](../skill_model/sk4/README.md) and the [offline SK8 graded comparison](../skill_model/sk8/README.md). Descriptions of primary ranking below refer to earlier versions.

[Current methodology audit](../methodology_audit.md) maps each alternative to its actual inputs, outputs and use in the application.

**KGIMCS implementation.** [Word2Vec and TransE through weighted joint prediction](joint/translation/README.md) documents the existing application's additional research strategies, graph split, equation choices, negative findings and independent numerical checks.

**Separate inductive question.** The [cold-start study](../cold_start/README.md) removed all occupation parameters. The graph ranked unseen jobs better than rewiring by 0.05248 NDCG@5, with a lower bound of 0.01253 below the 0.020 criterion. Both text controls ranked higher. See [audit scope](../verification.md#targeted-corrective-audit).

**Submission summary.** The earlier MiniLM model shares a student encoder across typed graph attention and GMF, then concatenates their interactions before one ordinal head. In the [combined-loss supplement](joint/README.md#10-objective-matched-supplement), real edges led rewired edges by 0.00628 NDCG@10 [0.00154, 0.01137] on 43 reused validation students. This fell below the proposed 0.020 margin. The [paired comparisons](joint/supplement.md) leave the added value beyond degree uncertain.

**Historical audit.** The [joint GCN–GMF experiment](joint/README.md) implements the one-hop proposal and reports all 39 exploratory fits. The original audit below describes historical comparators. See the linked final report for the proposed methodology and joint API integration.

**Methodology audit of Career Compass · main at `4118c15`**
[Measured numerical appendix](trace.md) · [Five editable figures](diagrams.md) · [KGIMCS comparison and study proposal](research.md)

**Answer for the project guide.** Career Compass uses the graph in two different ways. Semantic exploration follows public occupational observations and can show a source path. Learned ranking estimates the interest a respondent might report for each of 48 previously seen occupations. Its GCN branch already combines a graph vector with a learned occupation vector. Its separately trained GMF branch has no message passing. The selected fusion returns GMF alone. The optional shared ranking brings semantic evidence back in through rank aggregation. Calling that a jointly trained KGIMCS model would be inaccurate.

The key comparison is **0.6527 versus 0.6517 validation NDCG@10** for the centered GCN and its matched identity control. The unrounded mean difference is +0.001062. The effect changes sign across seeds. The study establishes a working graph pipeline and a meaningful control, with little evidence for an incremental ranking benefit from propagation. It does not estimate employability, aptitude, satisfaction or career suitability.

**Evidence boundary.** I inspected source and archived aggregates, reconstructed the public graph and ran the locked seed-42 predictor on one fictional input. I did not access SCIBS records, training partitions or original test data, refit models, change the lock or query an external generation service. New numerical results below describe execution. Historical results are labeled separately. The Cypher examples are read-only recipes for the [previously verified lab](../neo4j_lab.md), with observations checked against the local public catalogue.

![Data lineage](01-lineage.svg)

## 1. From O*NET to two different graph representations

### 1.1 Input contract and full graph

[`scripts/import_onet.py`](../../scripts/import_onet.py) pins the O*NET 31.0 text archive by SHA-256. It validates headers, identifiers, referenced elements, scales and ratings. Three reference tables supply 1,016 occupation records, 3,006 content elements and 33 scale definitions. The other six supply the observations below. [Import details](../occupation_import.md) document source scope and omissions.

The processed generation contains `catalogue.jsonl`, `elements.json`, `scales.json`, `coverage.json` and `manifest.json`, selected by `CURRENT.json`. [`CatalogueRepository`](../../backend/app/repositories/catalogue.py) serves a snapshot with summaries and occupation details. A detail comprises a code, title, description and optional observation families. Missing observations stay unknown. The catalogue has no survey respondents.

[`graph_from_snapshot`](../../backend/app/services/graph_service.py) builds sorted tuples of node and edge dictionaries. Each node has a generation-qualified UID and kind. Occupations use SOC codes. Skill, activity and interest keys use element IDs. A software key includes its category element ID and the hash of the exact workplace example. Edge identity includes occupation, family, source row and target. A dictionary stores source and target UIDs, relationship type and properties including source row, file, scale, value and flags where supplied. This retains parallel observations.

The same snapshot feeds both the in-memory graph and optional Neo4j export. The latter uses a `CareerGraphEntity` label plus a domain label, properties on directed relationships and a separate `CareerGraphGeneration` metadata record. **10,050 domain entities** = 1,016 Occupation + 35 Skill + 50 Interest + 41 Activity + 8,908 Software. Counting all Neo4j nodes without a generation and label filter can give a different answer.

| O*NET source → directed edge | Source observations | Eligible for graph matching | GCN endpoint pairs |
|---|---:|---:|---:|
| Career Interest Types → HAS_CAREER_INTEREST | 8,307 | 1,958 | 1,958 |
| Specific Interest Areas → HAS_SPECIFIC_INTEREST | 73,062 | 2,129 | 2,129 |
| Essential Skills → HAS_ESSENTIAL_SKILL | 18,200 | 5,909 | 5,909 |
| Transferable Skills → HAS_TRANSFERABLE_SKILL | 45,500 | 6,974 | 6,974 |
| Work Activities → HAS_WORK_ACTIVITY | 74,702 | 22,570 | 22,570 |
| Software Skills → USES_SOFTWARE | 31,821 | 31,821 | 0 |
| **Total** | **251,592** | **71,361** | **39,540** |

[`GraphIndex.build`](../../backend/app/services/ranking/graph.py) builds an incoming adjacency list indexed by target UID. It rejects explicit suppression or irrelevance, keeps OI ≥ 4 for interests and IM ≥ 3 for skills and activities, and admits software without a numeric rating. This drops IH, DS and LV observations. [`export_graph`](../../ml/export_graph.py) drops software and collapses repeated eligible endpoint pairs. Here the remaining count already equals the unique pair count. It adds reverse arcs. No SQL, Cypher, student interactions or survey outcomes participate in message passing.

![Observation projection](02-graph.svg)

### 1.2 Reproduce representative observations in Neo4j

Use the local [lab setup](../neo4j_lab.md). In Neo4j Browser set the generation first. Run each query separately.

```cypher
:param g => 'onet-graph-v1:9cbedaf6d58a7e1df82a9f61e0416ccbfb9197aaf99f3dbad4695c2ac515b5bd'
```

```cypher
MATCH (n:CareerGraphEntity {generation:$g})
RETURN n.kind AS kind, count(*) AS entities ORDER BY kind
```

```cypher
MATCH (:Occupation {generation:$g})-[r {generation:$g}]->(c:CareerGraphEntity {generation:$g})
RETURN type(r) AS family, count(*) AS observations, count(DISTINCT c) AS concepts
ORDER BY family
```

```cypher
MATCH (o:Occupation {generation:$g})-[r:HAS_ESSENTIAL_SKILL|HAS_TRANSFERABLE_SKILL]->(s:Skill {generation:$g})
WHERE r.generation=$g AND
 ((o.occupation_id='15-1252.00' AND s.name='Programming') OR
  (o.occupation_id='15-2021.00' AND s.name IN ['Mathematics','Science']))
RETURN o.title, s.name, type(r), r.scale_id, r.value, r.source_file, r.source_row
ORDER BY o.title, r.source_row
```

For Software Developers, Programming has IM 4.00 (Transferable Skills row 5724) and LV 4.12 (5725). Only IM passes. For Mathematicians, Mathematics has IM 5.00 (Essential Skills row 2590) and Science has IM 3.62 (2592). Both survive. The semantic scorer distinguishes their ratings. The reduced adjacency treats each retained pair as one connection before degree normalization.

```cypher
MATCH (o:Occupation {generation:$g})-[r {generation:$g}]->(c:CareerGraphEntity {generation:$g})
WHERE NOT coalesce(r.recommend_suppress,false) AND NOT coalesce(r.not_relevant,false)
  AND ((c:Interest AND r.scale_id='OI' AND r.value>=4)
    OR ((c:Skill OR c:Activity) AND r.scale_id='IM' AND r.value>=3))
WITH DISTINCT o.uid AS occupation, c.uid AS concept
RETURN count(*) AS pairs, count(DISTINCT occupation) AS connectedJobs,
       count(DISTINCT concept) AS connectedConcepts
```

The in-memory projection implies 39,540 pairs, 923 connected occupations and 123 connected concepts. Its 96 isolated vertices include 93 occupations, **none in the 48-code panel**. [`inputs`](../../ml/scibs/models.py) checks panel connectivity. The full graph is larger even when the underlying release is identical.

### 1.3 Semantic vectors and tensor export

[`embeddings.py`](../../backend/app/services/embeddings.py) encodes **names** of 35 + 50 + 41 concepts with the pinned sentence-transformers/all-MiniLM-L6-v2 revision in [`freeze.json`](../../ml/scibs_dev/freeze.json). A UID list aligns normalized 384-vectors with rows. Occupation titles, software and SCIBS records are absent from this embedding matrix. The evidence retrieval index is a different artifact.

| Object | Shape and interpretation |
|---|---|
| Label embeddings E | 126 × 384 normalized floats. A batch of T non-skill queries forms T × 384 and similarities QEᵀ of shape T × 126 |
| `GraphTensors.x` | float32 [1142,388]. First 384 coordinates are zero for occupations and the label vector otherwise. Last four are a one-hot kind in Occupation, Skill, Interest, Activity order |
| `edge_index` | int64 [2,79080]. Sorted source and destination indices for both directions, no loops yet |
| `occupation_ids`, `occupation_indices` | 1,016 sorted codes and int64 [1016] row lookup. A second int64 [48] lookup selects panel positions, then graph rows |
| `career_centroids` | [1016,384] normalized sums of concept vectors. Zero rows can occur. These comparison features do not feed the selected GCN or GMF |
| S | sparse [1142,1142] with 80,222 entries after 1,142 unit self-loops. All retained edge types share the same transformation |

The GCN can infer a neighbor's kind from the type bit. It cannot recover the original importance value, source row or relation label from the adjacency. All occupations start with exactly the same feature vector. This matters when interpreting the graph-free control.

## 2. From SCIBS to supervised tensors

Source trail — [SCIBS study](https://www.mdpi.com/2079-3200/12/7/63), [dataset decision](../../evaluation/acquisition.md), [archived aggregate audit](../../evaluation/scibs_results.md), [development audit](../scibs_dev/README.md). Owner-confirmed exploratory reuse and provisional crosswalk only. Independent review and institutional approval are not established here.

1. **Parse.** [`data.parse`](../../ml/scibs/data.py) checks unique headers, numeric respondent keys, finite 1–7 composites and integer 1–5 job ratings. The pinned source has 261 columns. The parser projects 292 distinct IDs to tuples of key, six values and a rating dictionary over 82 fields. The 292 × 82 grid had 23,876 observed and 68 blank ratings. Five composite cells were blank. Empty strings were treated as missing. The separate job-skill-rating sample contributes no students to this matrix.
2. **Map.** [`mapping.audit`](../../ml/scibs/mapping.py) joins the dictionary and comparison workbook by normalized title with explicit aliases and overrides. It checks against the pinned catalogue and excludes ambiguous, missing or shared codes. [`exploratory.panel`](../../ml/scibs/exploratory.py) verifies the mapping digest and retains 48 distinct codes. The join is on occupations only. No student-to-O*NET graph edge is created.
3. **Group and split.** Keep the lowest numeric ID per identical six-composite plus 48-rating vector, missing positions included. One vector repeated across different IDs. This grouping uses outcomes before splitting to prevent exact-vector leakage, so potentially distinct people can be collapsed. Identity cannot be established from equal responses. Sort representatives by SHA-256 of `scibs-v1/42/` plus canonical ID, split at round(0.70 × 291) and round(0.85 × 291), order columns by code, drop identifiers from model inputs.
4. **Recover items for development only.** [`scibs_dev/data.py`](../../ml/scibs_dev/data.py) verifies source and dictionary digests and matches the known composite sequence in the sorted 248-row prefix after skipping one duplicate. Alternative skips must give identical item responses. The historical helper reads the source bytes and orders by IDs, extracting predictors from the prefix. It is not a physically segregated input store. This audit did not invoke it. Future studies should export partition-specific predictor files at collection time.
5. **Encode.** The questionnaire order is English, foreign languages, athletics, science, spatial, mathematics. Each has ten items. Historical items already carry keyed anchors. Reversing them again would be an error. All 1,219 observed training composites matched available-item means. Original missing composite flags were retained. Fictional prompts uniformly run false to true, so [`score_answers`](../../ml/scibs/scoring.py) converts positions 4 and 7 to 8 − response once, averages each block and scatters by zero-based indices (2,4,5,3,1,0). The six stored columns are Math_SVI, Spatial_SVI, English_SVI, Science_SVI, ForLang_SVI and Athletic_SVI. The 60 keyed items stay in questionnaire order.
6. **Train-only preprocessing.** For each feature use the observed training mean μ and population SD σ, with unit fallback for zero spread. Store (x−μ)/σ for observed values, zero for missing, then append binary missing flags. The item and composite encoders have separate statistics. Raw missing training/validation item counts were 86/9. Exclude IDs, demographics, stereotypes, separate ability tests and job-derived predictors. The 60 items and their six summaries are correlated measurements.

| Historical partition | Six raw → encoded | Items raw → encoded | Both | Rating matrix, observed | Threshold targets after masking |
|---|---|---|---|---|---|
| Train | 204×6 → 204×12 | 204×60 → 204×120 | 204×132 | 204×48, 9,763 | 9,763×4 |
| Validation | 43×6 → 43×12 | 43×60 → 43×120 | 43×132 | 43×48, 2,056 | 2,056×4 |
| Original sealed test, archived counts only | 44×6 → 44×12 | Not used | Not used | 44×48, 2,109 | Original evaluation used ratings |
| Fictional inference | 1×6 → 1×12 | 1×60 → 1×120 | 1×132 | No labels | No loss |

The 132 columns are [six z-scores, six flags, 60 z-scores, 60 flags]. The six summaries are recalculated from complete fictional answers. This wording has no established psychometric equivalence. The separate [binary study](../learned_models.md) uses a different feature contract and supplies no trained model here.

## 3. Model mathematics and training

![Model paths](03-models.svg)

### 3.1 Frozen development architectures

Notation follows [`network.Model`](../../ml/scibs_dev/network.py), [`demo.build`](../../ml/scibs_dev/demo.py) and the [frozen configurations](../../ml/scibs_dev/freeze.json). Matrices below multiply row vectors on the right. PyTorch stores Linear weights transposed relative to this notation. B is the student batch size. The models share a class definition and have independently learned parameters.

**GCN (`combined_center`).** Let A denote the unweighted symmetric adjacency, D the row-degree diagonal of A + I, and J the 48 selected rows. PyG `gcn_norm` yields

$$
S=D^{-1/2}(A+I)D^{-1/2},\qquad H_1=(SX)W_1+b_1,\qquad
H_2=H_1+(S\,\mathrm{Dropout}_{0.1}(\mathrm{ReLU}(H_1)))W_2+b_2.
$$

SX is fixed [1142,388]. W₁ is [388,32], W₂ [32,32]. Each H is [1142,32]. The second layer adds the first as a residual. There is no final ReLU. Training uses dropout, evaluation disables it. For each surveyed code j,

$$
q_j=H_{2,J_j}-\frac1{48}\sum_{k=1}^{48}H_{2,J_k}+f_j,\qquad
p_u=\mathrm{Dropout}_{0.1}(\mathrm{ReLU}(x_u W_a+b_a)) W_b+b_b.
$$

The free factor table F has shape [48,32]. The profile path is [B,12] → [B,64] → [B,32]. The model uses all 1,142 graph rows but has observed losses only for 48 jobs. The occupation table can be cached across students because no student conditions message passing. The **identity control** sets S = I. Every occupation then passes identical inputs through shared layers. At evaluation the centered graph contribution vanishes up to rounding. During training independent dropout masks can still introduce variation. The control retains the student MLP, factors, bias and head.

**GMF (`gmf_both`).** With zero graph layers, `careers()` returns its own learned [48,32] table directly. Its student vector is $p_u=x_u W_m+b_m$ with $W_m$ of shape [132,32]. There is no activation or dropout on this path even though the generic configuration lists dropout. A fixed job therefore has an affine latent score in the encoded features. The nonlinearity appears when converting scores to expected ratings. There are no learned student ID embeddings.

**Interaction in both models.** Broadcast [B,1,32] × [48,32] elementwise to [B,48,32]. A learned linear head maps the last axis to one, then adds an occupation intercept.

$$
s_{uj}=w^\top(p_u\odot q_j)+b+b_j,\qquad
b_j^{(0)}=\operatorname{logit}(\operatorname{clip}((\bar y_j-1)/4,0.01,0.99)).
$$

The bias starts from each job's training mean and is trainable. The head and factor table also change during fitting. No assumption that the bias equals a final empirical probability is required.

### 3.2 Ordinal output, loss and selection

[`scibs/models.py`](../../ml/scibs/models.py) and [`scibs_dev/network.py`](../../ml/scibs_dev/network.py) use three unconstrained gap parameters initially zero. Form four positions $t=(0,d_1,d_1+d_2,d_1+d_2+d_3)$ where $d_i=\log(1+\exp(g_i))$. Subtract their mean to give strictly ordered cut points $c_k$. Each branch has one global set.

$$
\ell_{ujk}=s_{uj}-c_k,\qquad
P(Y_{uj}>k)=\sigma(\ell_{ujk}),\qquad
\hat y_{uj}=1+\sum_{k=1}^{4}\sigma(\ell_{ujk}).
$$

Logits have shape [B,48,4]. The final [B,48] expectation follows from summing the upper-tail probabilities of an integer 1–5 outcome. These cumulative events overlap. They are not a four-class softmax. Within a branch ranking by latent score is equivalent to ranking by expected rating in exact arithmetic.

For observed entries Ω with binary targets $z_{ujk}=\mathbf1[y_{uj}>k]$,

$$
L_{\rm ord}=\frac1{4|\Omega|}\sum_{(u,j)\in\Omega}\sum_{k=1}^4
[\operatorname{softplus}(\ell_{ujk})-z_{ujk}\ell_{ujk}].
$$

For $P=\{(u,j,h):y_{uj}>y_{uh}\}$, a [B,48,48] comparison includes every strict ordering once. NaN comparisons and ties are false. With $a_{uj}=\frac14\sum_k\ell_{ujk}=s_{uj}$,

$$
L_{\rm pair}=\frac1{|P|}\sum_{(u,j,h)\in P}\operatorname{softplus}(a_{uh}-a_{uj}).
$$

The optimized GCN minimizes $(L_{\rm ord}+L_{\rm pair})/2$ and GMF minimizes $L_{\rm ord}$. Pairwise loss gives more total influence to students with more strict pairs. It cancels common offsets and cannot identify threshold gaps on its own. Missing jobs never become sampled negatives.

[Development runner](../../ml/scibs_dev/experiment.py) — full-batch CPU Adam, selected learning rate 0.01, weight decay 0.0001, cap 140, patience 30. Save the earliest best validation NDCG@10 per seed and select families by three-seed mean. Seed 42 in the demo uses GCN epoch 52, control 36 and GMF 30. The other locked seeds are 73 and 101. The app does not average their predictions.

**Baselines.** Occupation means repeat the observed training column means. For each occupation use observed training rows, center design Z and target y and solve $(Z^\top Z+\lambda I)\beta=Z^\top y$. Restore an unpenalized intercept and clip to [1,5]. Six-domain ridge stores [13,48] coefficients including intercept. The demo uses λ = 0.1. The original study selected λ = 1 by validation MSE.

**Original experiment versus optimization.** The original [GCN](../../ml/models/gcn_ranker.py) uses two GCNConv layers 388 → 64 → 32 with ReLU and dropout between them, a 12 → 64 → 32 student path, and no free job factors, centering or explicit job biases. Original [GMF](../../ml/models/gmf.py) uses 12 → 32 and a catalogue-sized [1016,32] occupation embedding indexed on the panel. Its unused rows have no supervised estimate. Both used the [ordinal wrapper](../../ml/scibs/models.py), validation BCE, seed 42 and a 60-epoch budget. The published original test estimates do not describe the optimized models.

### 3.3 Fusion and final ranking

With α the **GCN** weight and $E(l)=1+\sum_k\sigma(l_k)$, the two development rules are

$$
F_{\rm logit}=E(\alpha\ell_G+(1-\alpha)\ell_M),\qquad
F_{\rm rating}=\alpha E(\ell_G)+(1-\alpha)E(\ell_M).
$$

These differ inside the grid. Both select α = 0. [`predictor`](../../ml/scibs_dev/demo.py) assigns `fusion=gmf` exactly. [`blend`](../../ml/scibs_dev/network.py) can skip unused endpoint branches. **Runtime caveat:** the main [learned service](../../backend/app/services/ranking/learned.py) calls the multi-output predictor, which also computes GCN, control, ridge and means. A zero coefficient removes GCN influence from fusion, without eliminating the multi-output computation. Branch-only microbenchmarks cannot be cited as end-to-end request latency.

[`profile_inputs`](../../backend/app/services/ranking/baseline.py) constructs separate alignment and preparation terms, checks negation and aliases and deduplicates alternatives within axes. Interests and preferred activities supply alignment. Subjects and positively reported skills supply preparation. Missing skills are unknown. Education, résumé text, other account data and free-form goals never enter the numerical vectors. Reviewed résumé skills can enter matching as self-reports.

[`graph_order`](../../backend/app/services/ranking/graph.py) uses at most five concepts per term, ordered by descending strength, exact priority and UID. Exact labels score 1. For non-skills, a token-subset match including explicit aliases gets 0.85 before semantic lookup. Otherwise a non-software concept qualifies at cosine ≥ 0.55 with strength min(1, cosine) rounded to six places. Software supports exact matching only. Reported skills require an unambiguous exact skill/software match or matching canonical skill ID and label. Graph-only mode omits semantic expansion. Lexical ranking instead matches [eligible occupation facts](../../backend/app/repositories/occupation_facts.py) directly.

For each term t and occupation j keep the maximum rounded contribution over paths,

$$
m(t,j)=\max_{c\to j}\operatorname{round}_6\left(a(t,c)\,w(j,c)\right),
\quad w=\min(1,\mathrm{OI}/7)\ \text{or}\ \min(1,\mathrm{IM}/5)
$$

where the path follows incoming observations in reverse and software weight is one. A term with no matches or more than 508 matching occupations is discarded before any panel filter. Sum the remaining contributions per axis and sort by descending alignment, descending preparation, case-folded title and code. The default view retains the first specialization per base SOC and up to eight distinct results.

[`compare`](../../backend/app/services/ranking/learned.py) sorts pure model predictions by descending unrounded estimate then ascending code. Semantic comparison on the panel happens **before** specialization collapse and top-eight truncation. For combined results restrict both lists to the intersection C of mapped jobs and eligible matches. Recompute positions from 1 and sort by ascending $(r_{F,C}+r_{S,C})/2$, then code. Equal rank weights are a design choice. They are unrelated to α. An empty intersection yields no shared results. [Explanation generation](../../backend/app/services/explanations.py) can retrieve public context after ranking. A cited path cannot reveal the cause of a neural score.

## 4. Numerical walkthrough for the supervisor

![How four ranking outcomes arise](04-ranking.svg)

All values below come from the [executable appendix](trace.md). Read it alongside the equations. Rounding individual terms can change the last decimal.

1. **Encode the fictional Spatial thinker.** Interests are writing, mathematics, biology and teaching. Ten foreign-language answers are 3 except items 4 and 7 at 5. Keying gives ten 3s. The six keyed blocks have levels (4,3,4,6,7,6). Reorder to (6,7,4,6,3,4). The six z-scores are (0.967839, 2.028041, −1.089589, 0.942042, −0.971363, −0.728390), followed by six zeros. GMF adds the 60 standardized items shown in the appendix and 60 zero flags.
2. **Follow one graph message.** Mathematicians is panel index 6 and graph row 264, zero-based. Its 35 neighbors and the Mathematics skill's 237 neighbors yield $1/\sqrt{36\times238}=0.0108034$ after loops. The first feature −0.0162077 contributes −0.0001751 to that coordinate. Summing all messages yields 0.005360. The first H₁ coordinate is 0.065099, H₂ is 0.074987 and centered H₂ is −0.006525. The learned factor is added afterward.
3. **GCN.** Group the 32 weighted interaction terms into consecutive blocks of eight. Their sums 0.323670 + 0.374933 + 0.442662 + 1.524054 plus combined intercept −2.081652 give approximately 0.583668. Subtract cuts (−1.443351, −0.446241, 0.463737, 1.425855). The sigmoid outputs yield 1 + 0.883605 + 0.736898 + 0.529947 + 0.301074 = **3.451524**, first in GCN.
4. **GMF.** The four sums 0.604309 + 0.760886 + 0.948570 + 1.073727 minus 2.099477 give 1.288015. Its own cuts give logits (2.586647, 1.725507, 0.854783, −0.014879). The expectation is 1 + 0.929997 + 0.848837 + 0.701570 + 0.496280 = **3.976684**, second. Both fusion rules give exactly this GMF result at α = 0. Nuclear Engineers leads at **4.207321**.
5. **Semantic.** Writing and teaching are too broad. Mathematics → Mathematics yields 1 × 5/5. Biology → Science yields 0.672012 × 3.62/5 ≈ 0.486537. Alignment totals **1.486537** and preparation is zero. The full semantic leader is Physicists (1.555884).
6. **Shared ranking.** Among 27 shared codes Mathematicians averages (2 + 2)/2 = **2**, ahead of Nuclear Engineers at (1 + 6)/2 = **3.5**. GCN also puts Mathematicians first, but contributes zero to this fused ordering. Neither the shared winner nor any rating has an observed correctness label.

### Reproduction without participant files

Use the [prepared local environment](../../README.md) with the authorized private demonstration bundle and exact catalogue, encoder and vector index. From the repository root run

```sh
HF_HUB_OFFLINE=1 .venv/bin/python -m scripts.audit_methodology > /tmp/compass-trace.md
diff -u docs/methodology/trace.md /tmp/compass-trace.md
```

The [script](../../scripts/audit_methodology.py) takes no participant inputs. It checks the lock, invokes the main learned service, reconstructs each branch in evaluation mode from the same frozen tensors, verifies all 48 ratings per branch within PyTorch tolerances, checks exact fusion equality and prints selected intermediates. It never calls replay or optimization. Two local executions produced byte-identical Markdown. All 48 pure positions and 27 shared positions passed ordering and arithmetic checks. Ruff passed, along with 39 targeted tests across graph construction, matching, learned integration and demonstration scoring. Other numerical environments may differ in low-order digits. Shared code means agreement is an implementation check, not an independent quality evaluation.

**Continue with** [Experimental interpretation, paper comparison and proposed joint study](research.md).

Public observations adapted from [O*NET 31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O*NET® is a USDOL/ETA trademark. No endorsement implied.
