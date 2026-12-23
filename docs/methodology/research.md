# Research interpretation and proposed experiment

Historical study design and conventional comparators. The [final report](joint/README.md) supersedes the proposal and documents the implemented joint architecture.

**Subsequent development study.** The [joint GCN–GMF experiment](joint/README.md) implements the one-hop proposal and reports all 39 exploratory fits. The original audit below describes the unchanged application.

[Implementation audit](README.md) · [Fictional numerical walkthrough](trace.md) · [Development runs](../scibs_dev/parameters.csv) · [Archived test report](../../evaluation/scibs_results.md)

## 1. How closely does this implement KGIMCS?

The motivating study is [Xu and Gao, *A knowledge graph-integrated recommendation method for college student career planning*, sections 2–4](https://link.springer.com/article/10.1007/s44163-026-00996-9). The comparison below uses the published method description. We have no verified author implementation or original interaction datasets. **This project is an adaptation.** Paper-specific estimates should not share a leaderboard with SCIBS.

| Component | KGIMCS as described | Actual Career Compass experiment |
|---|---|---|
| Data and target | TF and JD interactions and TREC ratings on career-related items (section 4.1) | Self-reported 1–5 occupation interest. No clicks, job offers or hiring labels. See [dataset comparison](../../evaluation/acquisition.md) |
| Graph construction | Text extraction, relation triplets, TransE completion and Neo4j (section 2) | Deterministic joins on standardized O*NET codes and elements. No new facts inferred. Neo4j stores source observations |
| Embeddings | Entity and relation representations | Fixed MiniLM concept-name vectors and four type bits. No trainable relation embedding in the current GCN |
| Neighborhood | Student-conditioned relation scoring, normalized neighbor weights, sampled receptive fields and multiple aggregation alternatives (section 3.2, Eqs. 1–8) | All eligible neighbors, static symmetric degree normalization, residual linear layers. Student information enters after propagation |
| GMF | Student/item latent vectors and elementwise interaction (section 3.3, Eq. 9) | Feature-based student projection and item factors permit a new student with no interaction history |
| Combination | Weighted representations and sigmoid in Eqs. 10–11. Sections 3.1 and 3.4 also describe concatenation and a dot product | Separate ordinal predictors, scalar mixing of logits or expectations chosen on validation. No learned cross-branch interactions |
| Objective | Cross-entropy with negative sampling (section 3.4) | Masked cumulative binary loss and optional pairwise logistic comparisons among observed ratings |
| Experimental setup | Reports dimension 15, Adam at 0.001 and a 70/30 evaluation in the parameter analysis. Includes AUC and ACC (section 4) | Selected width 32, full-batch Adam at 0.01. Student-disjoint 70/15/15 and graded ranking and rating error |
| Coverage | Career planning knowledge items on the paper's own datasets | Fixed 48-code panel with provisional mappings. The 1,016-code operational ranking is a different task |

A literal reconstruction would need clarification of vector dimensions at fusion, the role of concatenation relative to Eq. 10, how binary targets are derived, and the exposure and sampling policies in each release. We should not silently resolve the paper's ambiguous combination prose by claiming an identical implementation. We also should not assume the reported 70/30 design guarantees a person-disjoint split.

**Defensible project contributions.** The work links two previously separate data sources in this repository through an auditable provisional occupation mapping, converts the problem to cold-student ordinal prediction, compares propagation with a matched control, and exposes the consequences of endpoint selection and limited coverage. It provides a reproducible numerical trace linking a specific O*NET observation to a normalized message and a separate semantic match. These are adaptation, empirical and reproducibility contributions. No priority claim is justified for GCN, GMF, ordinal regression, pairwise loss, rank aggregation or the proposed attention mechanism. A field-wide novelty claim would require a systematic prior-art review.

## 2. Which results can we defend?

For each qualifying student, rank observed jobs by descending prediction, breaking ties in ascending code order. With observed ratings y and ranking π,

$$
DCG@K=\sum_{i=1}^K\frac{y_{\pi_i}-1}{\log_2(i+1)},\qquad NDCG@K=\frac{DCG@K}{IDCG@K}.
$$

IDCG orders the same observed labels ideally. Require at least K observations and positive ideal gain. The linear gain gives a rating of 1 zero relevance. Compute MAE and the square root of MSE separately within each student, then average students equally. The graph deals with a fixed known catalogue. This is an inductive student test, with no evidence of generalization to entirely new occupations.

| Scope and selection | Method | NDCG@5 | NDCG@10 | MAE | RMSE |
|---|---|---:|---:|---:|---:|
| Original test, 44 students | Occupation mean | .5503 | .5583 | .8787 | 1.1034 |
| Original test | Ridge | .5609 | .5830 | .8604 | 1.0887 |
| Original test | GCN | .1906 | .2467 | .9044 | 1.1416 |
| Original test | GMF = fusion | .5139 | .5582 | .8776 | 1.0978 |
| Development validation, 43 students | Ridge, six | .6170 | .6410 | .7812 | 1.0000 |
| Development validation, three seeds | Centered combined GCN | .6318 | .6527 | .7661 | .9945 |
| Development validation, three seeds | Matched identity | .6372 | .6517 | .7697 | .9970 |
| Development validation, three seeds | GMF both = selected fusion | .6260 | .6572 | .7763 | .9960 |

The [archived estimates](../../evaluation/scibs_results.md#held-out-comparison) use 1,000 student bootstrap resamples. The paired original fusion-minus-ridge difference at K=10 was −0.0248 (95% interval −0.0491 to −0.0009). It is exploratory, one split with multiple contrasts. No current test recomputation occurred. The [development comparison](../scibs_dev/README.md) reused the same 43 validation students to select epochs, architectures and weights across 48 configurations. It cannot establish a gain on a fresh cohort. Three training seeds do not constitute three independent student samples.

### 2.1 What did propagation add?

**Observed evidence** from the [archived diagnostics](../scibs_dev/README.md#why-the-original-gcn-struggled), [sweep](../scibs_dev/sweep.md) and [per-seed table](../scibs_dev/parameters.csv).

| Seed | GCN | Matched identity | GCN minus identity | GMF both |
|---|---:|---:|---:|---:|
| 42, served | .651863 | .654716 | −.002853 | .646947 |
| 73 | .654492 | .652496 | +.001996 | .662571 |
| 101 | .651819 | .647775 | +.004044 | .662155 |

The three-seed mean favors GCN by .001062 at K=10 using the unrounded per-seed records. The identity control leads at K=5. **The served seed is also the one where GMF trails both alternatives at K=10.** The interface runs one checkpoint per model. It cannot inherit the three-seed mean as its own measured score.

* All 48 panel neighborhoods are distinct and connected, with 7–66 neighbors and mean pairwise Jaccard overlap .4410. Label vectors have near-unit norms and mean cosine .2377 within types versus .1924 across types. These diagnostics do not measure relevance.
* Mean occupation-centroid cosine was already .9167. The original GCN reached .9992 after first-layer ReLU and .9996 after the second layer. Original within-student rating SD averaged .0701. Its job-mean estimates correlated −.9853 with degree and −.3040 with training job means. Low global signed error (+.0036) masked a .3358 mean absolute job bias.
* On development, plain one-, two- and three-layer NDCG@10 values were .5702, .2877 and .2037. Adding occupation factors alone to the plain two-layer configuration gave .6408. Removing those factors from the full ordinal configuration changed .6418 to .6043. These comparisons concern specific configurations. They do not attribute the whole difference between original and optimized models to a single intervention.
* For the centered combined branch, removing MiniLM coordinates gave .6512, shuffling those coordinates within concept types gave .6515 and permuting the assignment of entire job neighborhoods gave .6515. [`public_inputs`](../../ml/scibs_dev/network.py) uses one fixed permutation seed. The last manipulation reassigns selected rows rather than performing degree-preserving random edge swaps.
* In the [fictional forward pass](trace.md), the centered graph component of the Mathematicians latent score was +.001152. Across the 48 jobs the standard deviations of the graph and free-factor score terms were .221776 and 1.119628. These follow the exact additive decomposition $w^\top(p\odot q)=w^\top(p\odot \tilde h)+w^\top(p\odot f)$. The terms may covary, so the ratio of SDs is **not** variance explained. Retraining without the graph could change both terms.

**Interpretation and alternative explanations.** The public graph measures occupational requirements, whereas SCIBS measures interest. Common neighbors and identical initial occupation rows may cause nearly parallel representations. The original cosine collapse is consistent with oversmoothing, but the first layer was already highly compressed. Magnitudes and degrees may still distinguish directions that look similar under cosine. The projection discards relation labels, ordinal edge strength after filtering and software examples. Static messages cannot express different neighbor preferences by student. A free 48×32 table and job biases can absorb shared job popularity and interactions. These mechanisms are plausible explanations, not established causal effects. Control differences may also reflect selection noise and the small validation sample.

### 2.2 Why did the GCN weight become zero?

There were **two different searches**. Both allowed endpoints.

| GCN weight | Original validation BCE ↓ | Development logit NDCG@10 ↑ | Development rating NDCG@10 ↑ |
|---:|---:|---:|---:|
| 0 | .39581 | .6572 | .6572 |
| .1 | — | .6538 | .6538 |
| .25 | .39768 | — | — |
| .5 | .40739 | .6473 | .6470 |
| .75 | .42564 | — | — |
| .9 | — | .6542 | .6536 |
| 1 | .45305 | .6527 | .6527 |

Dashes indicate weights outside the relevant grid. [Original selection](../../ml/scibs/models.py) minimized validation threshold loss over increments of .25. [Development selection](../../ml/scibs_dev/experiment.py) paired branches by seed and maximized mean validation NDCG@10 over increments of .1, testing logits and ratings. The best interior setting was .9 GCN on logits, still .0030 below pure GMF. This is a discrete grid outcome. It rules out neither finer weights nor a better result for another metric. The GCN actually has lower mean development MAE than GMF.

The original weak job ordering explains why adding it was risky. For development, a strong second model helps only if it corrects valuable ordering errors more often than it creates them. Two branches can share mistakes because they use the same supervision, overlapping predictors and learned job factors. The selected GMF also receives item-level responses that the selected GCN lacks. Exact error complementarity is **unmeasured** in these aggregate records. Test it prospectively with paired residuals, changes in top-ten membership, gains and losses on discordant pairs, and performance by job degree. Never retune on the archived test.

## 3. Should the next model be jointly trained?

**Recommendation.** Only if the research question is whether typed, student-conditioned public information adds value beyond equally trained factors. The current GCN already trains message passing and free factors jointly inside one branch. Combining two independent outputs again would not answer that question. Given 204 original training units and the weak signal in the ablations, a small one-hop model is a more interpretable first experiment than a deep multi-task system. Keep the existing models frozen.

![Original proposed design](05-proposal.svg)

### Candidate specification, entirely prospective

Use a common input width d for every arm. Choose six composites (d = 12) for the primary comparison and preregister a separate replicated comparison using both inputs (d = 132) only if the instrument permits it. Exclude résumé text, demographics, explicit demographic proxies and target-derived student inputs. Keep the same panel and eligible edges for the main comparison. Restore the five non-software relation types and normalized IM/OI magnitudes without simultaneously changing coverage.

Let student $p_u=W_x x_u$ and free occupation factor $f_j$ each have 32 coordinates. For eligible edge e from job j to concept c with relation r and scaled source observation $v_e$, project its 384-dimensional name embedding $E_c$ via one shared map U, add a 32-dimensional relation vector and a scaled direction a,

$$
m_e=U E_c+t_r+a v_e,\quad
\alpha_{uje}=\operatorname{softmax}_{e\in N(j)}(p_u^\top m_e/\sqrt{32}),\quad
h_{uj}=\sum_{e\in N(j)}\alpha_{uje}m_e .
$$

Cache static messages during inference, then compute student-conditioned pooling only for selected jobs. Form a [B,48,64] representation and **one** ordinal head

$$
s_{uj}=w^\top[\,p_u\odot f_j\,;\,p_u\odot h_{uj}\,]+b+b_j .
$$

Train all parameters together with masked ordinal loss in the primary design. Keep the same gap parameterization. Use a prespecified combined-loss sensitivity arm only if the budget permits. Constrain capacity with shared projection, regularization and equal search budgets. Measure actual cost because per-student messages invalidate the current fixed occupation cache. A learned attention weight would be a model operation, not a validated explanation.

### Controlled protocol before any implementation

1. **Freeze the claim.** Primary estimand is the paired student-level NDCG@10 difference between true edges and the same joint model with randomized edges. Define the smallest meaningful gain δ with the guide before seeing new outcomes. Include an unconditioned factor baseline as a practical comparator. Record code, mappings, graph generation, permitted instrument, exclusions, metric, tie policy, seeds, search budget and analysis plan before recruitment.
2. **Resolve data quality and permission.** Obtain documented authorization, institutional decision and consent where required, instrument review and two independent mapping reviews. Keep a locked common candidate set, log exposure, randomize presentation and record missing responses separately. If mappings change, freeze a new panel and rerun all prospective comparators on that panel. The original exploratory result retains its original scope.
3. **Separate development and confirmation.** Use only authorized development data for nested student-grouped cross-validation, with duplicate groups kept intact and all imputation, means, early stopping and model selection inside training folds. Old validation has been seen repeatedly and is exploratory. Keep the old test sealed. Lock the new models before a fresh independent cohort, with separate custody of outcomes.
4. **Match controls.** Compare occupation mean, ridge, feature GMF, existing frozen candidates where compatible, a capacity-matched graph-free network, degree-only features, uniform pooling, and the proposed model. The primary null graph uses repeated independent bipartite edge swaps within relation, preserving endpoint degrees and relation counts. Disallow duplicate edges and carry each job's weight distribution within relation. Also shuffle concepts within type and ablate relation embeddings, edge values, student conditioning and free factors separately. Fix randomization seeds and pair folds, budgets and training seeds. Report parameter counts and stopping epochs. Never select the weakest control.
5. **Plan precision.** Estimate the SD of paired student differences $s_D$ from an approved development pilot. For target 95% half-width h, start with $n=\lceil(1.96s_D/h)^2\rceil$ independent evaluable students. Validate the approximation by resampling under planned masking, account for recruitment clustering and nonresponse, and publish assumptions before collection. No defensible numerical sample requirement follows from the archived means alone.
6. **Evaluate once.** Predefine whether deployment uses one fixed seed or a fixed ensemble. Pair outcomes per student, summarize across predetermined random graph draws, and bootstrap independent students or recruitment clusters with matched predictions retained. Report uncertainty across seeds separately. Secondary measures include NDCG@5, MAE, per-student RMSE, calibration by threshold, coverage, abstention, latency and peak memory. Prespecify multiplicity handling for secondary contrasts and report all failures.
7. **Decision rule.** Claim useful graph information only if the primary interval clears the preregistered meaningful margin and performance remains competitive with simpler controls under prespecified cost and error tolerances. Otherwise retain the simpler baseline and report the inconclusive or negative finding. A separate longitudinal outcome study would be needed for claims about actual career success.

This historical proposal predates the [bounded joint experiment](joint/README.md). The independent-cohort study, prospective controls and institutional approvals remain future work.
