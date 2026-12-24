# Can public occupational knowledge predict interest in unrated careers?

**CC-OC1 · dissertation supplement · exploratory development validation**

[Prespecified design](protocol.md) · [All contrasts, costs and six folds](results.md) · [Aggregate records](aggregate.json) · [Model](../../ml/cold_start/model.py) · [Experiment](../../ml/cold_start/study.py)

The model produced personalized rankings for entirely unrated occupations within each fit. Correct graph endpoints helped relative to random rewiring on this panel. **The evidence did not meet the prespecified practical criterion.** A simple encoder using each occupation's description ranked better on average. These observations concern self-reported interest on a 1–5 scale. They establish neither career suitability nor independent generalization.

## Question and related work

What transfers to an occupation with public information but zero training responses? Memorizing its average rating is impossible. We test whether properties of its neighbors carry student-specific information across occupations.

[Hamilton, Ying and Leskovec, GraphSAGE (2017)](https://arxiv.org/abs/1706.02216) learn a neighborhood function applicable to unseen nodes. [Ying et al., PinSage (2018)](https://arxiv.org/abs/1806.01973) combine item content with neighborhoods sampled by random walks. [Volkovs, Yu and Poutanen, DropoutNet (2017)](https://proceedings.neurips.cc/paper/2017/file/dbd22ba3bd0df8f385bdac3e9f8be207-Paper.pdf) train for missing collaborative information by dropping inputs. Here occupation identities carry no trainable parameters even for observed jobs. Each job supplies all its qualifying public neighbors, without a user–item graph or simulated missing collaborative inputs.

[Xu and Gao's KGIMCS, sections 2–4](https://link.springer.com/article/10.1007/s44163-026-00996-9) motivates conditioned neighborhood aggregation and multiplicative interaction. Their description includes graph completion, sampled neighborhoods and a weighted score expression in Eq. 10. This extension uses curated observations, one hop, graph-generated factors and a single ordinal head after concatenation. The contribution is a career-domain adaptation and a controlled double cold-start comparison. We make no priority claim for inductive aggregation or GMF and no comparison of scores across datasets.

## Design and information boundary

The [previous joint model](../../ml/joint/model.py) allocates a 48 × 32 factor table and 48 free intercepts initialized from training occupation means in addition to its shared head. Neither has an estimated row for a new job. We remove all 1,584 job parameters and add a shared 1,056-parameter factor generator. No released model is loaded or changed.

The [SCIBS cohort and provisional mappings](../../evaluation/scibs_results.md#sample-and-mapping) are inherited. The [loader](../../ml/scibs_dev/data.py) verifies the approved development object by digest and checks release, mode and mapping. It parses that JSON as a whole. Isolation is by indexed column selection in the runner, not physical redaction of the object. The raw participant file and original 44-student test split are outside this path. Previous outcome-based duplicate handling, mapping uncertainty and previous investigations using all 48 columns limit claims of independence.

```mermaid
flowchart LR
  C[48 codes sorted by protocol hash] --> A[40 seen columns]
  C --> H[8 unseen columns]
  T[204 training students] --> X[Fit six means and scales]
  T --> Y[Select seen ratings only]
  A --> Y
  X --> F[50 full batch updates]
  Y --> F
  P[Fixed public features] --> F
  P --> I[Predict 43 by 8]
  F --> I
  H --> I
  V[43 development students] -->|features using training scales| I
  I --> B[All 126 predictions fixed]
  V -->|unseen outcomes| E[Evaluate after barrier]
  B --> E
```

* [Protocol commit 9c25ac7](protocol.md) preceded fitting. SHA-256 of `CC-OC1/` plus each code partitions jobs without referring to ratings. Every job is unseen once and seen in five other independent fits. There is no warm start, model selection, rating-dependent initialization or cross-fold state transfer. Public concepts may overlap across folds. This tests unseen jobs with available metadata, not unseen concept vocabularies.
* [Encoding](../../ml/scibs/models.py) uses Math, Spatial, English, Science, ForLang and Athletic SVI in that order. Subtract the observed training mean and divide by population SD (one for constant columns), fill missing standardized cells with zero, append six missing flags. No IDs, demographics, target summaries or item-level questionnaires enter the model. Validation labels are indexed only after every prediction has been computed.
* Each target tensor is 204 × 40 including missing cells. Strict pairs are constructed **after** column selection. Synthetic access guards reject excluded reads and perturbed excluded ratings leave both loss and all gradients identical. Held items can influence the public graph permutation in randomized controls, never through their responses.
* All seven training arms use seeds 17, 29, 53, one deterministic CPU thread and the last of 50 Adam updates (learning rate 0.005, decay 0.0001, betas 0.9/0.999, epsilon 1e−8). No validation curves or early stopping. Six folds × seven arms × three seeds yielded 126 fits and 6,300 updates. Weights and per-student predictions stayed in memory.

## Inductive relation-aware joint GCN–GMF

The [graph filter](../../backend/app/services/ranking/graph.py) and [projection](../../ml/joint/model.py) use O*NET 31.0. Exclude suppressed, irrelevant and software edges. Relations 0–4 respectively encode career interest, specific interest (OI ≥ 4, divided by 7), essential skill, transferable skill and work activity (IM ≥ 3, divided by 5). The occupation points to the concept in storage. During aggregation the concept sends a message back to the occupation. There are 39,540 eligible observations, including 2,082 on this panel. Frozen unit MiniLM vectors represent concept names. The graph layer is a one-hop attention convolution with additive relation embeddings, without a symmetric adjacency normalization or separate matrix for each relation.

```mermaid
flowchart TD
  X[12 student inputs] --> P[Linear student vector p]
  V[384 concept coordinates] --> M[Shared 32D message]
  R[Type embedding and scaled observation] --> M
  P --> A[Masked dot product attention]
  M --> A
  M --> D[Mean over valid neighbors]
  D --> G[Shared affine and tanh factor]
  A --> H[Weighted message sum]
  M --> H
  P --> U[Student times context]
  H --> U
  P --> W[Student times generated GMF factor]
  G --> W
  U --> J[Concatenate 64 coordinates]
  W --> J
  J --> S[One scalar with shared bias]
  S --> O[Four ordinal logits and expected rating]
```

Let $B$ denote students, $J$ jobs, $L$ padded width, $V$ distinct active concepts. Training uses $(B,J)=(204,40)$ and validation $(43,8)$. Local indices gather fixed feature rows from $V\times384$. IDs, relation indices, values and mask each occupy $J\times L$. The local index can be reassigned without retraining.

$$
p_i=W_x x_i+b_x,\qquad m_{je}=W_v v_e+R_{r_{je}}+w_{je}a.
$$

Students have shape $B\times32$, messages $J\times L\times32$. For valid slots $N_j$ only, with padding logits set to negative infinity,

$$
\alpha_{ije}=\operatorname{softmax}_{e\in N_j}(p_i^\top m_{je}/\sqrt{32}),\quad
h_{ij}=\sum_e\alpha_{ije}m_{je},\quad
g_j=\tanh\left(W_g\frac{\sum_{e\in N_j}m_{je}}{|N_j|}+b_g\right).
$$

Attention is stored as $J\times B\times L$, context as $B\times J\times32$, generated factors as $J\times32$. Empty neighborhoods abstain. A job can be appended with a new code using the same vector space, relation vocabulary and weight conventions.

$$
s_{ij}=u^\top[p_i\odot h_{ij}\,;\,p_i\odot g_j]+b,\quad
d=(0,\operatorname{cumsum}(\operatorname{softplus}(\delta))),\quad c=d-\bar d.
$$

A $B\times J\times64$ interaction produces one score per pair. Four increasing cuts yield logits $\ell_{ijk}=s_{ij}-c_k$ and $\hat y_{ij}=1+\sum_{k=1}^4 \sigma(\ell_{ijk})$. Descending expectation ranks jobs, breaking ties by ascending code. The model has **14,020** parameters per arm (416 student, 12,288 semantic, 160 relation, 32 scale, 1,056 generator, 65 head, 3 gaps).

For observed training pairs $\Omega$ and strict within-student preferences $P=\{(i,j,k):y_{ij}>y_{ik}\}$ the [combined loss](../../ml/scibs_dev/network.py) is

$$
\mathcal L=\frac{1}{8|\Omega|}\sum_{(i,j)\in\Omega}\sum_{t=1}^4
\operatorname{BCEWithLogits}(\ell_{ijt},1[y_{ij}>t])
+\frac{1}{2|P|}\sum_{(i,j,k)\in P}\operatorname{softplus}(s_{ik}-s_{ij}).
$$

The code uses mean logits for pair scores, equivalent because cuts are centered. The pair derivative on the preferred score is $-\sigma(s_{ik}-s_{ij})/(2|P|)$ with opposite sign on the other. BCE contributes sigmoid minus target divided by $8|\Omega|$ per logit. The common bias and cuts cancel in the pair term. Both products update the student projection. The graph path differentiates through the weighted sum and softmax, while the factor path differentiates through tanh and divides its pooled gradient among valid messages. Both paths train the projection, relation table and value scale. Public inputs remain fixed.

## Measured walkthrough

Fold 1, seed 17, final graph state, fictional spatial input only. Reproduce the arithmetic from `trace` in [aggregate.json](aggregate.json). Selected coordinates summarize full vector operations.

1. Input [6, 7, 4, 6, 3, 4] becomes [0.967839, 2.028041, −1.089589, 0.942042, −0.971363, −0.728390, 0, 0, 0, 0, 0, 0]. The first four projected values are [−1.188630, −0.985073, −0.929028, 1.703964].
2. Financial and Investment Analysts (13-2051.00) was excluded from this fit. Among seven neighbors the highest attention went to Mathematics/Statistics (1.B.3.p). O*NET `Specific Interest Areas.txt` row 6511 supplies 5.25/7 = 0.75 under relation 1. Message coordinate zero is 0.656480 + 0.172123 − 0.010973 = 0.817630.
3. The full scaled dot product is 0.947317 and softmax weight 0.269679. The runner checks that weights sum to one and padding receives zero. Coordinate zero of the weighted sum is 0.114052. The unweighted mean begins at −0.018598 and its 32-dimensional transformation gives factor coordinate 0.922517.
4. Multiplication by −1.188630 gives −0.135566 and −1.096531. The two 32-coordinate head contributions sum with the bias to 0.329406 − 1.107960 − 0.096062 = −0.874616. Cuts [−1.059574, −0.318151, 0.353403, 1.024321] yield exceedance estimates [0.546108, 0.364366, 0.226528, 0.130229]. The expected rating is **2.267231**, fourth of eight. [Full ranking](results.md#fictional-spatial-input--fold-1--graph-seed-17).
5. At the **first training step** of this fit, gradient norms for student matrix, semantic matrix, relation table, scale, generator matrix and two head halves were 0.001683, 0.005214, 0.006656, 0.007839, 0.011359, 0.026258 and 0.021228. These are aggregate training derivatives, never a fabricated target for the fictional student. Nonzero gradients confirm connectivity, without proving predictive value.

## Controls and evaluation

The comparison isolates input information while keeping parameter allocation, initialization, student features, objective, optimizer and budget fixed.

* **Randomized graph.** Full-catalogue endpoint switches within relation, ten attempts per edge with seeds 601–603. Each occupation retains its typed edge values and each concept retains its degree by type. On the mapped panel, 72.24%, 72.38% and 71.66% of original occupation–concept pairs remained present. This tests partial disruption of associations. It does not remove all graph signal.
* **Text and degree.** Embed only the title or only the description with the pinned MiniLM encoder. Degree alone uses unit-normalized Gaussian features of log(1 + count), width 0.25, 384 equally spaced centers from zero to log(127). Each control supplies one slot, relation 0, value 1. Attention is necessarily constant and four relation rows are unused. Equal parameter counts do not imply identical effective capacity.
* **Population.** For each graph fit average predictions for each unseen job over the 204 training feature vectors, using no unseen labels. All validation students get that ranking before missingness masking. This tests the value of individualized inputs within the model, without isolating which branch supplies it.

[Metrics](../../ml/cold_start/metrics.py) use observed validation ratings only (2,056 of 2,064). Rank the eight unseen jobs per fold with missing ratings removed. DCG sums $(y_r-1)/\log_2(r+1)$ through rank K and divides by ideal DCG for NDCG. Both cutoffs require at least five rated jobs and positive ideal gain. Eligible counts were 40, 43, 38, 37, 39 and 41. MAE and RMSE average absolute error and take the square root of mean squared error respectively **within student and fold**. All 43 students contribute to errors. Average metrics over randomizations and seeds within student-fold, then over eligible students and equally over folds. The estimand concerns an eight-job choice set, incomparable with earlier 48-job scores.

For each of 10,000 bootstrap replicates (NumPy seed 813), resample 43 whole students with replacement and share their indices across all folds and arms. Recompute the paired fold means, then average. The sensitivity calculation additionally resamples six blocks with replacement. Both use percentile bounds. No replicates were dropped. Neither accounts fully for re-training variability, previous development reuse or occupation sampling. The six training panels overlap and each student recurs across blocks.

![Paired NDCG differences and objective curves](comparison.svg)

## Findings and limits

* Real graph **0.53765 NDCG@3, 0.62443 NDCG@5, 0.88198 MAE and 1.05255 RMSE**. Randomized NDCG@5 was 0.57195. The graph led that average in every fold, with a paired difference of **+0.05248 [0.01253, 0.09296]**. Additional fold resampling gave [0.00626, 0.10182]. The primary lower bound missed +0.020, so formal interpretation stops at gate one. Individual swap differences ranged from +0.02472 to +0.08385.
* Descriptively the personalized graph exceeded population by +0.07881 [0.03855, 0.11807]. This supports investigating personalization. The degree contrast was +0.00900 [−0.04034, 0.05823], leaving open whether detailed neighbors contribute beyond simple structure.
* Description (0.66889) and title (0.66463) both led the graph on mean NDCG@5 and both had lower mean errors. Graph minus description was −0.04446, but varied from roughly −0.123 in fold 1 to +0.049 in fold 4. Both text contrasts include zero under additional fold resampling. One possible explanation is that names and descriptions distinguish jobs sharing many neighbors. This mechanism was not tested.
* Fitting consumed 23.42 s summed across arms. The measured loop including evaluation took 23.83 s after setup. Median warm graph batch time was 0.1515 ms versus 0.0751 ms for description. These local one-thread measurements exclude loading and text encoding. See [per-arm costs and all paired intervals](results.md).
* **Coverage only.** The fold 1 model scored 923 of 1,016 occupations for the same fictional student, including 40 seen, eight unseen mapped and 875 outside the panel. Neighborhood sizes ranged from 3 to 68 among eligible jobs. The 93 empty neighborhoods were excluded. All 923 outputs were finite in [1,5]. The eight scores agreed with separate panel inference within absolute and relative tolerances of 1e−6 for float32 batch arithmetic. No labels beyond the provisional 48 were evaluated. A fresh student cohort and independently reviewed occupation mappings would be needed before extending the conclusions.

## Reproduction and provenance

From the repository root, regenerate [tables](results.md) and the SVG without access to the private data, models or network using Python 3.12. The [tests](../../backend/tests/test_cold_start_joint.py) include fold assignment, synthetic leakage, masks, unseen IDs, gradient, aggregate, figure and arithmetic checks.

§§§sh
python3 -m ml.cold_start.report
.venv/bin/python -m pytest backend/tests/test_cold_start_joint.py
§§§

For an authorized replication only, follow the [installation guide](../../README.md#installation) with training and embedding dependencies. Use the matching O*NET generation, concept index, cached sentence-transformers/all-MiniLM-L6-v2 revision and original approved §private/scibs-exploratory-v1/development.json§. Digests, library versions and timings are archived in [aggregate.json](aggregate.json). Public O*NET data attribution and processing follow the [graph documentation](../knowledge_graph.md). The run needs no Neo4j server, external LLM, test object or released checkpoints. Different catalogue generations will fail closed. Save any replication separately.

§§§sh
out=$(mktemp)
HF_HUB_OFFLINE=1 LLM_API_KEY='' LLM_MODEL='' .venv/bin/python -m ml.cold_start.study > "$out"
echo "$out"
§§§

Compare assignments, metadata, summary and fictional trace, allowing for platform floating-point variation. Timing is machine-dependent. The aggregate file contains per-fit objective curves and first-step norms, without student records, weights or individual evaluation predictions. This research directory has no serving route and does not change the academic release.
