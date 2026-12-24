# From occupational triples to joint recommendations

**Audit qualification.** [Negative exposure reconstruction](../../../methodology_audit.md#3-mathematics-and-independent-checks) found 3,896 graph-test links among the corruptions. The split excludes held positives from training adjacency and positive loss examples. It cannot guarantee that those pairs never appear as negatives.

**CC-KG1 · exploratory development study in Career Compass**

[Protocol locked before training](protocol.md) · [All estimates, costs and paired intervals](results.md) · [Link record](links.json) · [Student record and traces](results.json) · [Existing joint architecture](../README.md)

**Study decision at the time.** The original comparison left defaults unchanged. The later [integration decision](../../../methodology_audit.md) selects weighted Sum as the main methodology. The concatenated Sum example below remains the original experimental reference. Word2Vec initialization improved link recovery in this run. It did not give the prespecified Sum model an advantage on the student task. The 43 validation students have informed earlier development. Only the link recovery task used a new public graph test split. The 44-student test remained sealed.

## Relation to the paper

[Xu and Gao, A knowledge graph-integrated recommendation method for college student career planning, sections 2–3](https://link.springer.com/article/10.1007/s44163-026-00996-9) motivate Word2Vec with TransE, relation importance, sampled receptive fields and weighted fusion. This is a domain adaptation. The paper does not uniquely specify every training or inference choice. We use the inner product specified under Eq. 1, ordinary softmax for the ambiguous exponential in Eq. 3 and the actual Concat equation in Eq. 7. We interpret Eq. 5 as a student and updated job pair and multiply them elementwise to preserve the existing interaction head. Eq. 10 specifies a weighted vector combination while the surrounding discussion also describes concatenation. Both are implemented. The sigmoid in Eq. 11 becomes four sigmoid exceedance probabilities. We retain the project's supervised ordinal and ranking objective, without paper-specific interaction samples, binary response assumptions or separate branch pretraining.

```mermaid
flowchart TD
  O[Verified O*NET catalogue] --> E[Five typed observation families]
  O --> T[Titles and definitions]
  T --> W[Word2Vec entity means]
  E --> S[Split unique directed triples]
  S -->|31632 training| K[TransE]
  W --> K
  K --> D[Filtered distance ranks]
  S -->|known positives for filtering| D
  K --> V[Frozen entity vectors and initial relation table]
  S -->|training adjacency only| P[Eight sampled neighbors at each hop]
  P --> H[Two layers of relation weighted aggregation]
  V --> H
  X[Six standardized features and flags] --> U[Shared student vector]
  U --> H
  U --> F[GMF product]
  U --> G[Graph product]
  H --> G
  Q[Learned or generated factors] --> F
  V -->|generated variant only| Q
  P -->|first-hop indices for generated variant| Q
  F --> J[Concatenation or weighted addition]
  G --> J
  J --> C[Ordinal head and pairwise training]
  C --> A[Existing learned API for 48 jobs]
  O --> B[Evidence and explanations]
```

The distance ranks terminate at evaluation. There is no inference-to-fact write path. Existing Neo4j export, semantic ranking, citation validation and MiniLM attention continue to use verified observations.

## 1. Public representation learning

[Implementation](../../../../ml/joint/translation.py). Use O*NET 31.0 and the project's [typed filter](../../../../ml/joint/model.py). The full observation graph has 10,050 nodes and 251,592 relationships. We model 39,540 unique (occupation, relation, concept) triples. Career and specific interests use OI ≥ 4, essential and transferable skills and activities use IM ≥ 3. Suppressed, irrelevant and software observations are excluded. Relation counts in that order are 1,958, 2,129, 5,909, 6,974 and 22,570. The scores gate edges. The sampled model does not additionally weight them by OI or IM. The existing MiniLM model retains the value channel.

Index the 1,016 occupations by sorted code, then the 126 concepts in pinned label order. The [protocol](protocol.md) gives the constrained shuffle. Split before adding reverse edges. Train on 31,632 triples. Validation and test each contain 3,954. Every active endpoint and relation remains represented. This is transductive missing-link recovery. Public definitions and titles remain visible for every entity.

**Word2Vec.** Tokenize lowercase Unicode alphanumeric runs within each title plus description or concept name plus definition. The 1,142 documents supply 36,934 tokens, 5,303 distinct words and 140,884 positive ordered pairs. The [skip-gram negative sampling objective](https://arxiv.org/abs/1310.4546) minimizes, for center $i$, context $j$ and five draws from unigram frequency raised to 0.75,

$$
\operatorname{softplus}(-u_i^\top v_j)+\sum_{k=1}^5\operatorname{softplus}(u_i^\top v_{n_k}).
$$

Both tables have shape 5,303 × 32. Context starts at zero and input rows are uniform in ±1/64. Unit-normalize the mean input vector per document. The model learns from text within documents, without appending graph neighbor names or student answers.

**TransE.** For $E\in\mathbb R^{1142\times32}$ and $R\in\mathbb R^{5\times32}$, minimize the minibatch mean of

$$
[1+d(h,r,t)-d(h',r,t')]_+,\quad d(h,r,t)=\|E_h+R_r-E_t\|_1 .
$$

Replace one endpoint within its occupation or concept pool. Reject train positives and switch sides if needed. Missing links can be true, so these are noisy corruptions. Compare unit-normalized random Gaussian entity rows with Word2Vec means. Use identical initial normalized Gaussian relation rows, minibatch order and corruption stream. Normalize entities after each update. The 40-epoch final states are fixed. For example, training triple (36,4,1140) links Food Service Managers through work activity to Staffing Organizational Units. For the text-initialized fit the first residual coordinate is −0.080453 − 0.090182 + 0.072366 ≈ −0.098269. L1 distance over 32 coordinates is 5.66808, compared with 6.74892 for random initialization. An individual distance is not a calibrated probability.

**Filtered results.** Rank all 1,142 replacements in each direction, remove other observed positives across splits and retain the target. Rank is one plus the count of strictly smaller distances plus half the other ties. Hits@K averages the rank ≤ K indicator and MRR averages reciprocal rank. On 7,908 graph test queries, random initialization gave Hits@1 **0.028326**, Hits@10 **0.146687**, MRR **0.074591**. Word2Vec gave **0.037430**, **0.156677**, **0.082883**. Head MRR remained low (0.024337 versus tail 0.141430). Many occupations share the same concept under a relation. One split and one representation seed cannot establish dependable superiority. The result concerns observed endpoint recovery, without factual verification of missing links.

## 2. Joint propagation and optimization

[Layer implementation](../../../../ml/joint/kgcn.py) · [Matched training](../../../../ml/joint/kg_study.py)

Fit means and population scales on 204 development training students, impute missing standardized cells with zero and append six flags. The same six SCIBS academic predictors feed all 12 arms. The enhanced shared projection is $p_i=W_x x_i+b_x$ with shape $B\times32$. Each occupation samples eight neighbors, without replacement for degree ≥ 8 and with replacement otherwise. Fixed draws per active node are shared across students, layers and epochs. Reverse traversal uses the negative of the forward relation vector. The TransE entity matrix stays fixed, while all five relation rows can adapt. With $h^0_v=E_v$ and signed relation $r_{ve}$, compute

$$
s_{ive}=p_i^\top r_{ve},\qquad
a_{ive}=\frac{\exp(s_{ive})}{\sum_{q\in H_v}\exp(s_{ivq})},\qquad
m_{iv}^\ell=\sum_{e\in H_v}a_{ive}h^{\ell-1}_{ie}.
$$

Softmax is over sampled slots, including repetitions. Equal relation types get equal slot weights. A neighborhood with only one relation cannot express student-specific weighting at that step. Each layer applies $\sigma(W_\ell z+b_\ell)$ to the following inputs.

| Aggregator | Input $z$ | Weight shape |
|---|---|---|
| Sum | previous self plus $m$ | 32 × 32 |
| Concat | previous self followed by $m$ | 32 × 64 |
| Neighbor | $m$ only | 32 × 32 |

The two-hop real sample compacts to 573 × 32 input rows. Layer one updates the 48 roots and 89 distinct neighboring concepts with index and relation arrays 137 × 8. Attention is $B\times137\times8$. Layer two updates 48 roots using the first-layer vectors, yielding $B\times48\times32$. There is no detached hidden state between layers. One-hop uses just the root neighborhood. The existing attention option instead scores content, relation and observation value jointly across all eligible one-hop neighbors.

Graph interaction $A_{ij}=p_i\odot h_{ij}^H$ and GMF interaction $F_{ij}=p_i\odot q_j$ each have width 32. The normal head consumes $[A;F]$ of width 64. Weighted Sum consumes $0.5F+0.5A$ of width 32, before the scalar head. These are vector coefficients, distinct from the historical interpolation of independent model scores. The API's legacy scalar score-weight field remains null on all joint options.

Free factors occupy 48 × 32, plus 48 offsets initialized from training means. The generated alternative removes both and computes $q_j=\tanh(W_g\,\mathrm{mean}_{e\in H_j}(E_e+r_{je})+b_g)$. It accepts new compatible neighborhoods. TransE itself requires embeddings for the input entities. This experiment neither holds out occupations nor solves embedding an entirely new O*NET entity. The [earlier inductive study](../../../cold_start/README.md) tests a different question.

Decode $s=w^\top\phi+b+b_j$ using centered cumulative softplus cuts $c$ and expected interest $1+\sum_{k=1}^4\sigma(s-c_k)$. The generated arm sets $b_j=0$. Share the [combined loss](../../../../ml/scibs_dev/network.py) across arms, half mean ordinal BCE over four cuts for observed cells plus half mean $\operatorname{softplus}(s_{il}-s_{ij})$ over strict preferences $y_{ij}>y_{il}$. There are 9,763 observed training cells. A preferred score receives a negative pair derivative. The common cut terms cancel in score differences. Both interaction blocks update the student encoder. Weighted fusion passes half of its upstream vector gradient into each product. Concatenation uses the corresponding halves of the readout weights. Softmax routes gradients through relative relation scores and sigmoid updates propagate them through both layers. No SCIBS gradient enters the frozen entity table.

**Numerical check.** For seed 42 Sum and the fictional spatial preset, the standardized inputs begin [0.967839, 2.028041, −1.089589, 0.942042, −0.971363, −0.728390] with zero flags. Projection starts [2.179365, 0.263396, −1.943334, 0.074251]. For Mathematicians, signed one-based relation slots are [3,5,3,1,5,4,4,2]. Softmax over [−1.76442, 2.42624, −1.76442, −2.15374, 2.42624, 1.32347, 1.32347, 0.60010] gives [0.00528, 0.34898, 0.00528, 0.00358, 0.34898, 0.11585, 0.11585, 0.05620]. The first coordinate of the weighted neighbor mean changes from −0.053135 to 0.518408 across layers. The corresponding sigmoid outputs are 0.536205 and 0.495471. Multiplication by 2.179365 gives graph coordinate 1.079813. The factor product starts at −0.921280. All head terms sum to 2.394784 before offsets of −1.999419. The four exceedance estimates [0.859633, 0.699885, 0.483350, 0.266801] give **3.309670, rank 1 of 48**. In the separately fitted weighted arm the first products are 0.797120 and 0.457941, yielding 0.627530.

At the first Sum update, gradient norms were 0.005134 for the shared student matrix, 0.0000110 for relations, 0.000210 and 0.001796 for the two message layers and 0.002783 for GMF factors. Nonzero gradients verify participation only. [Full traces and norms](results.json) use fictional inference and aggregate training diagnostics.

## 3. Interpretation and selection

The [tables](results.md) give all methods, 95% intervals, timings and trainable parameter counts. Each of three seeds trained each arm for 50 updates without validation selection. Average graded NDCG (gain rating minus one), MAE and within-student RMSE over seeds within student, then average 43 students. Rank observed jobs only, breaking ties by code. All 2,056 observed validation ratings were available after predictions were fixed. Bootstrap whole students jointly across methods 10,000 times. Intervals exclude model and sample selection uncertainty.

* **Primary contrast.** Sum minus MiniLM Joint was −0.00072 NDCG@10 [−0.00929, 0.00750]. The +0.020 lower-bound criterion failed. The 0.64423 Joint reference is a new 50-update comparison. The earlier 0.65055 used other training durations. Neither is a joint student test score.
* **Controls.** Sum scored 0.64351 versus 0.64471 for switched endpoints and 0.64347 for self-only text. The switched fit retained 18,256 of 31,632 training triples, preserving typed degrees. Its TransE was fitted afresh on the switched training graph. Chance matches with other true edges are possible. Text uses Word2Vec job vectors with identical self neighbors and a zero initial relation table. Effective capacity differs even at equal parameter counts.
* **Other findings.** Neighbor led NDCG@10 numerically at 0.64521, close to conventional GCN at 0.64516. Weighted fusion scored 0.63629. The generated arm fell to 0.48872. Removing job offsets as well as free factors confounds attribution. One hop and standard TransE both slightly exceeded two-hop text-initialized Sum. The historical graph comparators use the complete public projection, whereas TransE arms use the graph training subset. Matched objectives and steps do not equalize information, parameter counts or preprocessing cost. Repeated relation types, small relation gradients and dominant job offsets are plausible explanations for small contrasts, not identified causes.

![Measured loss curves](loss.svg)

## 4. Reproduction and serving

Use the [prepared environment](../../../../README.md#installation) with training and embedding dependencies, pinned O*NET generation, matching concept index and the authorized development object only. No new Python dependency is needed. The study uses PyTorch skip-gram directly. See [protocol commit d4661d9](protocol.md) and digests in the two records.

```sh
# Authorized replication only, in a separate checkout without the two CC-KG1 bundles
export HF_HUB_OFFLINE=1 LLM_API_KEY='' LLM_MODEL=''
.venv/bin/python -m ml.joint.translation
.venv/bin/python -m ml.joint.kg_study
.venv/bin/python -m ml.joint.kg_report
# Read-only checks on a prepared machine
.venv/bin/python -m evaluation.verify_translation
.venv/bin/python -m ml.joint.kg_frozen spatial
```

The first two commands refuse existing output bundles. Replicate away from the release because they emit new reports and a lock. The report command needs only aggregate files. The first public run failed at an unsupported file-opener argument and the first student run at a bootstrap mask type error. Both schedules were rerun unchanged after fixing output handling. The records contain one completed schedule each, without counting retries as independent evidence.

The existing `/recommendations/learned` route offers `joint_kg_sum`, `joint_kg_concat`, `joint_kg_neighbor`, `joint_kg_weighted` and `joint_kg_generated`. Completing the questionnaire and exploring now runs the weighted model automatically. Select other variants only in Research comparisons. The [read-only loader](../../../../ml/joint/kg_frozen.py) uses the owner-only `private/scibs-kg1.safetensors`, [digest and panel](../../../../ml/joint/kg_lock.json), cache checks and existing training normalization. The public-stage bundle `private/cc-kg1-public.safetensors` is required for the full audit, never for serving. Missing or mismatched weights return the existing unavailable response. Neither file is distributed. No new service, retraining at startup, Neo4j changes, provider requests or generated evidence are required.
