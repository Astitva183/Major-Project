# Does a student-conditioned occupational graph add information to GMF?

**Development experiment on SCIBS** · [Architecture SVG](joint.svg) · [Plan fixed before training](protocol.md) · [All results](results.md) · [Aggregate data](aggregate.json) · [Earlier audit](../README.md)

**Finding.** Joint learning worked. The ordinal model averaged **0.64496 NDCG@10**, versus **0.64019** under degree- and relation-preserving swaps. The paired difference was +0.00477 with a descriptive 95% interval of **[−0.00084, +0.01162]**. The direction favored the graph in all three seed averages, but a benefit of the correct endpoints remains uncertain. The joint model also failed to beat its equal-parameter graph-free control on every seed. The optimized GCN remains the highest mean NDCG@10 in the matched six-composite comparison.

The outcome is reported occupational interest (1–5). There is no new held-out score, suitability result or change to deployed recommendation logic. The original study's 44-person test partition remained sealed. The training code never loads the raw SCIBS release, application weights or participant accounts. Only the authorized, hash-checked development object and public occupational inputs are read.

## 1. Experiment boundary

The [plan](protocol.md) was committed at `c7f65cb` after the historical [methodology audit](../README.md). The existing 43-person validation set has already been used to select multiple architectures. Recording a budget before this run limits further researcher discretion but does not undo earlier selection.

* **Inputs.** [`development()`](../../../ml/scibs_dev/data.py) checks the development SHA-256, release, exploratory mode and provisional mapping. There are 204 training respondents with 9,763 observed outcomes and 43 validation respondents with 2,056 observed outcomes. All 48 jobs are known at training time. Students are disjoint across splits. See [source and duplicate handling](../../../evaluation/scibs_results.md#sample-and-mapping).
* **Feature parity.** Everyone uses Math_SVI, Spatial_SVI, English_SVI, Science_SVI, ForLang_SVI and Athletic_SVI. [`fit_encoder` and `transform`](../../../ml/scibs/models.py) subtract each observed training mean, divide by its training population standard deviation (unit fallback), replace missing standardized values by zero and append six missing indicators. Matrices are [204,12] and [43,12]. No job response, identity, demographic, résumé, skill or account field enters the student projection. The 60-item historical join requires reading the original release, so it is outside this experiment.
* **Budget.** [`study.py`](../../../ml/joint/study.py) ran 13 neural fits per seed for seeds 42, 73 and 101. All **39 fits** completed, totaling 3,167 full-batch updates. Each has a 140-epoch cap, 30 epochs of patience and the earliest highest validation NDCG@10 checkpoint. Adam uses learning rate 0.01, weight decay 0.0001 and PyTorch defaults for other settings. Each fit starts with its seed reset. All joint interventions use the same initial trainable parameters within seed. Random graph construction uses separate generators. No post-result architecture search took place.
* **Artifacts.** Training states stay in process memory. The [output](aggregate.json) contains environment and lock identifiers, panel counts, intersections, aggregate metrics, first-step gradient norms, curves, paired contrasts and a fictional example. There are no model state dictionaries, respondent-level predictions or ratings. Per-epoch arrays are [training objective before update, validation objective after update, validation NDCG@10 after update]. Scores use the selected checkpoint, which can precede the last epoch.

## 2. Graph construction and actual data flow

The [existing O*NET pipeline](../README.md#1-from-onet-to-two-different-graph-representations) supplies the versioned graph in memory. Neo4j is an optional copy of those observations. [`observations`](../../../ml/joint/model.py) reads the original typed records through [`GraphIndex.build`](../../../backend/app/services/ranking/graph.py), alongside the legacy homogeneous export for comparators. Reconstructing edge types from the old symmetric adjacency would have lost information.

| Source relation, from occupation to concept | Filter after suppression and relevance checks | Retained catalogue edges | Edges for the 48 jobs |
|---|---|---:|---:|
| HAS_CAREER_INTEREST | OI ≥ 4 | 1,958 | 110 |
| HAS_SPECIFIC_INTEREST | OI ≥ 4 | 2,129 | 129 |
| HAS_ESSENTIAL_SKILL | IM ≥ 3 | 5,909 | 346 |
| HAS_TRANSFERABLE_SKILL | IM ≥ 3 | 6,974 | 392 |
| HAS_WORK_ACTIVITY | IM ≥ 3 | 22,570 | 1,105 |
| **Total** | | **39,540** | **2,082** |

Each retained record is an `Edge(job, relation, concept, weight)`. Job is an O*NET code, relation an index in table order, concept the row in the fixed 126-name MiniLM matrix, and weight $v_e$ equals IM/5 or OI/7. Importance and occupational interest have different meanings, so relation identity is retained. Level and other scale records are excluded. Software lacks a matching vector and comparable numeric scale. No participant node, label-derived edge or inferred triple enters the graph.

An occupation points to a concept in the source. **Messages flow from the observed concept back to the occupation being scored.** Each job aggregates its complete eligible one-hop neighborhood. There are no sampled neighbors, reciprocal occupation updates, self-loops or second hop in this new operator. It is an attention-based relational graph convolution, distinct from both a symmetric GCNConv and a full matrix per relation. Relation-specific vectors add offsets to the projected semantic features.

```mermaid
flowchart TD
  A["O*NET observations · 251,592"] --> B["5 typed families · 39,540 edges"]
  B --> C["48 jobs · 2,082 edges padded to 48 × 66"]
  L["126 × 384 normalized concept vectors"] --> M["Projection + relation + scaled rating"]
  C --> M
  X["6 standardized composites and 6 flags"] --> P["Shared linear encoder · B × 32"]
  P --> Q["Per-student masked attention"]
  M --> Q
  M --> H["Weighted graph context · B × 48 × 32"]
  Q --> H
  P --> G["Student × context"]
  H --> G
  P --> F["Student × free factor"]
  T["48 × 32 occupation factors"] --> F
  G --> D["Concatenate · B × 48 × 64"]
  F --> D
  D --> S["Shared head plus job biases · B × 48"]
  S --> O["4 ordered logits per pair"]
  O --> Y["Expected ratings · B × 48"]
  O --> J["One masked training objective"]
  J --> BWD["One backward pass updates both branches and encoder"]
```

### Tensor ledger

Let B = 204 for fitting, 43 for validation or 1 for illustration. Job axis order is ascending O*NET code. Slots are sorted by relation and concept row. There are 3,168 slots, of which 1,086 are padding.

| Quantity | Shape | Use |
|---|---|---|
| Label matrix E | 126 × 384 | Frozen normalized MiniLM vectors, float32 |
| Concept and relation indices | 48 × 66 each, int64 | Gather from the concept projection and five relation rows |
| Normalized values and validity mask | 48 × 66 each, float32 and bool | Invalid slots have zero softmax mass |
| Projected concepts | 126 × 32 | Shared linear map, no bias |
| Edge messages | 48 × 66 × 32 | Student-independent vectors |
| Student projection | B × 32 | Shared by attention and both interaction branches |
| Attention logits and coefficients | 48 × B × 66 each | Batched matrix products, normalized over slots |
| Context and each product | B × 48 × 32 each | No B × 48 × 66 × 32 materialization |
| Concatenation | B × 48 × 64 | Input to one linear head |
| Latent score, expected rating, target | B × 48 each | Unknown target cells are NaN |
| Cumulative logits | B × 48 × 4 | 9,763 × 4 training and 2,056 × 4 validation entries after observation masking |
| Optional strict preference mask | B × 48 × 48 | Only observed unequal ordered pairs contribute |

## 3. Forward pass and mathematical model

The candidate is implemented in [`Joint.components`](../../../ml/joint/model.py). Vectors below use column notation. For encoded student $x_u$ and a concept c linked to job j by edge e of type r,

$$
p_u=W_xx_u+b_x,\qquad m_e=U E_c+t_r+v_e a .
$$

$W_x$ is 32 × 12 and U is 32 × 384. The 32-vector a is shared across edge types. The scaled observation enters the message additively. It is neither a fixed attention probability nor a guaranteed monotone preference. Larger IM does not necessarily imply larger attention.

$$
d_{ue}=\frac{p_u^\top m_e}{\sqrt{32}},\qquad
\alpha_{uje}=\frac{\exp(d_{ue})}{\sum_{e'\in N(j)}\exp(d_{ue'})},
\qquad h_{uj}=\sum_{e\in N(j)}\alpha_{uje}m_e .
$$

Invalid positions get negative infinity before softmax. Empty neighborhoods are rejected. The scale controls dot-product magnitude. The attention distribution sums to one separately for each student and job. A different student can change the representation of the same occupation even though the public edges are fixed.

Let $f_j$ be a free 32-dimensional occupation factor. Compute two elementwise interactions and concatenate them before a common prediction head,

$$
g_{uj}=p_u\odot h_{uj},\qquad q_{uj}=p_u\odot f_j,\qquad
s_{uj}=w_G^\top g_{uj}+w_F^\top q_{uj}+b+b_j.
$$

This is one linear map of the concatenation. The two blocks have separately learned coordinate weights. It is algebraically additive at the latent score, with no explicit bilinear graph-by-factor cross term. Both branches share p, thresholds, error signal and optimizer. Neither branch is first fitted independently. There is no final GCN percentage. The application's existing score-level fusion still uses its original zero GCN coefficient.

Job bias starts at $\operatorname{logit}(\operatorname{clip}((\bar y_j-1)/4,0.01,0.99))$ using observed training labels. Factors, relation vectors and the value vector start from independent normal draws with SD 0.2. Linear maps use their PyTorch defaults. The joint model has no dropout. Its three gap parameters start at zero. Let $t_1=0$ and $t_{k+1}=t_k+\operatorname{softplus}(\gamma_k)$ for k = 1,2,3. Centering fixes the threshold location.

$$
c_k=t_k-\bar t,\qquad \ell_{ujk}=s_{uj}-c_k,\quad
P(Y_{uj}>k)=\sigma(\ell_{ujk}),\qquad
\hat y_{uj}=1+\sum_{k=1}^4\sigma(\ell_{ujk}).
$$

### Objective and backpropagation

For observed cells Ω and target $z_{ujk}=\mathbf1[y_{uj}>k]$, [the shared ordinal implementation](../../../ml/scibs/models.py) computes

$$
L_o=\frac1{4|\Omega|}\sum_{\Omega,k}
\left[\operatorname{softplus}(\ell_{ujk})-z_{ujk}\ell_{ujk}\right].
$$

The [prespecified comparison](../../../ml/scibs_dev/network.py) uses $L=(L_o+L_p)/2$ for strict observed preferences $P=\{(u,j,i):y_{uj}>y_{ui}\}$,

$$
L_p=\frac1{|P|}\sum_P\operatorname{softplus}(\bar\ell_{ui}-\bar\ell_{uj}).
$$

Averaging over the four centered logits gives the latent score. The pair terms supply opposite-signed gradients to the two jobs, canceling common thresholds and offsets. Missing or tied outcomes generate no pair. Students with more strict pairs contribute more pairwise weight. Curves show the data objective. Adam applies L2 weight decay during optimization.

For a single ordinal cell write $\delta=\sum_k(\sigma(\ell_{ujk})-z_{ujk})/(4|\Omega|)$ and $r=\delta(w_G\odot p_u)$. With sums over jobs and students understood, the main derivatives are

$$
\frac{\partial L_o}{\partial f_j}=\delta(w_F\odot p_u),\quad
\eta_e=\frac{\partial L_o}{\partial d_{ue}}
=\alpha_{uje}\, r^\top(m_e-h_{uj}),
$$

$$
\frac{\partial L_o}{\partial m_e}=\alpha_{uje}r+\eta_e p_u/\sqrt{32},\quad
\frac{\partial L_o}{\partial p_u}
=\delta(w_G\odot h_{uj}+w_F\odot f_j)+\sum_{e\in N(j)}\eta_e m_e/\sqrt{32}.
$$

Thus gradients reach U, relation offsets and a through both message values and attention, and the student encoder through both products and the attention query. Autograd also updates head, biases and ordered gaps. The frozen E and discrete edge list receive no updates. Seed 42's first ordinal backward pass gave gradient norms 0.003097 for the student weight, 0.001365 for U, 0.001540 for relations, 0.002060 for a, 0.001361 for factors and 0.008186 for the head weight. Nonzero gradients confirm computational coupling but do not establish predictive benefit.

| Joint parameter block | Count |
|---|---:|
| Student 12 × 32 + 32 | 416 |
| Concept projection 384 × 32 | 12,288 |
| Relation 5 × 32 and edge vector 32 | 192 |
| Occupation factors 48 × 32 | 1,536 |
| Joint head 64 + 1, job biases 48, gaps 3 | 116 |
| **Total** | **14,548** |

All joint variants allocate 14,548 parameters. Dropping the relation, value or semantic term masks 160, 32 or 12,288 parameters respectively from the data gradient. These interventions change effective capacity. The swap and graph-free controls keep all blocks active. The matched GMF has 2,036 parameters, original GCN 29,924 and optimized GCN 18,036. Ridge has 624 coefficients including intercepts, the mean baseline 48 values. Endpoint fusion adds no parameters.

## 4. Comparators and interventions

The [full results](results.md) include every arm, selected epoch and paired contrast. This design isolates the graph within the **ordinal** candidate. It does not separately isolate the graph effect under combined loss.

| Arm | One change or definition |
|---|---|
| `joint` | Typed student-conditioned graph plus free factors, ordinal BCE |
| `combined` | Same model, half BCE plus half pairwise logistic loss |
| `swap481` through `swap483` | Randomize endpoint assignments before selecting the 48 jobs. Keep the ordinal loss |
| `graph_free` | 40 fixed noise slots per job, each with an independent normalized Gaussian 384-vector, pseudo-type in 0–4 and uniform [0,1) value, generator seed 481. No occupational observations. Same parameter count and attention machinery, different input distribution |
| `no_relation` | Zero the explicit relation-vector term. Names and scales can still reveal family information |
| `no_weight` | Zero the continuous value term. Eligibility still depends on the original threshold |
| `uniform` | Replace unmasked attention logits with zero, yielding the neighbor mean. Student interactions still enter the head |
| `no_semantics` | Zero the projected name term, retaining relation and rating signals |
| `mean` and `ridge` | Training job means and per-job centered ridge regression (λ = 0.1, unpenalized intercept, clipped to 1–5) |
| `gmf` | Standalone linear 12 → 32 student projection, learned factors and bias, ordinal loss |
| `original` | [Original GCN architecture](../../../ml/models/gcn_ranker.py), symmetric GCNConv 388 → 64 → 32, student 12 → 64 → 32, ordinal loss. Refitted under this study's budget and selection metric |
| `optimized` | [Centered residual GCN](../../../ml/scibs_dev/network.py), width 32, two graph layers, free factors, job biases, student MLP, combined loss. Both GCN comparators retain dropout 0.1 |
| `fusion` | Apply the [existing logit blend](../../../ml/scibs_dev/network.py) with fixed GCN coefficient 0 to the matched optimized GCN and six-composite GMF. This reproduces the rule and equals matched GMF, with no new weight search |

The application's historical fusion uses a larger GMF input. Its [archived three-seed validation NDCG@10](../../scibs_dev/README.md) is **0.6572** using 132 inputs. That result is context only. The matched six-composite fusion scores **0.64316**. Neither is an independent comparison with a new population.

**Swap construction.** For each relation pool draw two distinct edges $(j,c)$ and $(i,d)$, swap to $(j,d)$ and $(i,c)$ only if neither exists. Use ten attempts per eligible edge, with values attached to their original job slots. Preserve full-graph concept and job degrees within type, job-side rating distributions and panel mask. Concept degrees within the selected subset can change. Three graph draws are crossed with all three training seeds. They retain 73.82%, 72.57% and 72.77% of original panel endpoint pairs. Shared high-degree concepts and constrained swaps limit disruption. We have no proof of mixing to a uniform random graph. This intervention tests correct endpoint assignment conditional on retained structure. The noise control instead removes that structure, while introducing a different slot distribution and a random job identifier.

## 5. Measurements and interpretation

Use the same observed occupations for each respondent. Rank descending by expected rating, break ties by ascending O*NET code, and use linear gains $y-1$ with discounts $1/\log_2(i+1)$ for position i. Divide DCG by the ideal DCG on that student's observed responses. All 43 students have ≥10 observations and positive ideal gain. MAE and RMSE are computed within student before averaging. Average each metric across seeds, never pool seeds as independent respondents. The `swaps` row averages three draws within each seed.

| Validation, 43 students | NDCG@5 ↑ | NDCG@10 ↑ | MAE ↓ | RMSE ↓ |
|---|---:|---:|---:|---:|
| Occupation mean | .53705 | .56338 | .86151 | 1.07352 |
| Ridge | .61698 | .64103 | .78117 | .99997 |
| GMF and matched score fusion | .61069 | .64316 | .78172 | .99416 |
| Original GCN architecture | .15447 | .20933 | 1.46324 | 1.56676 |
| Optimized GCN | .63175 | **.65272** | **.76614** | .99454 |
| Joint ordinal | .62607 | .64496 | .77877 | .99470 |
| Joint combined loss | **.63608** | .65055 | .77330 | .98757 |
| Degree-preserving swaps | .62296 | .64019 | .77736 | .98666 |
| Graph-free codes | .61542 | .63839 | .77804 | .98872 |

See [all ablations](results.md) for the remaining comparisons. Intervals below resample 43 paired students with replacement 2,000 times (seed 42) after averaging paired NDCG@10 differences across the fixed fits. The endpoints are empirical 2.5th and 97.5th percentiles. They condition on this validation set's checkpoint selection and these three graph draws. They cannot account for repeated validation use, retraining, mapping uncertainty, or a new population. No multiplicity correction or confirmatory hypothesis test was applied.

![Joint ordinal minus comparator, paired NDCG differences](ablations.svg)

| NDCG@10 | Seed 42 | Seed 73 | Seed 101 |
|---|---:|---:|---:|
| Joint ordinal | .645659 | .645458 | .643765 |
| Mean of swaps | .641421 | .641212 | .637940 |
| Graph-free codes | .636816 | .645498 | .632859 |
| Joint combined | .651072 | .649129 | .651446 |
| Optimized GCN | .651863 | .654492 | .651819 |

**What succeeded and failed.**

1. The primary mean difference against swaps was +.00477. All three seed comparisons favored real endpoints. The interval crosses zero, and the effect ranged from +.00192 to +.00821 across graph draws. Reporting only the last draw would overstate support. Mean swap MAE and RMSE were slightly better than joint ordinal.
2. Graph-free codes trailed by .00657 on average (interval −.00110 to +.01545) but narrowly led at seed 73. The prespecified consistency criterion across both controls was not met.
3. Omitting explicit relations, continuous values, conditioning or semantics reduced mean NDCG@10 by .00209, .00344, .00384 and .00199 respectively. All four paired intervals include zero. Removing the relation vector actually reduced RMSE from .99470 to .98444. There is no evidence here that every component helps every metric.
4. Joint ordinal exceeded matched GMF by .00180 (interval −.00610 to +.01072). It used over seven times as many parameters. The combined objective improved mean NDCG@10 by .00559 relative to ordinal and led the displayed NDCG@5 results. It trailed optimized GCN by .00217 at K=10. The joint-ordinal controls cannot attribute the combined-loss outcome to graph information.
5. The original GCN architecture selected epochs 1, 1 and 3 and had large rating errors. Its early NDCG peaks under this budget differ from the original experiment's BCE selection. This is a warning about sensitivity to the checkpoint criterion. The historical oversmoothing analysis remains a separate observation.

![Loss curves with selected checkpoints](curves.svg)

Seed 73's ordinal validation loss rises while training loss continues down. NDCG selection nevertheless chose epoch 114. Loss and ranking need not prefer the same checkpoint. No new patience, objective or epoch choice was made after inspecting the curves.

## 6. Fictional numerical walkthrough

This trace was produced from the selected seed-42 ordinal joint model at epoch 45 before releasing it from memory. [`fictional()`](../../../ml/joint/study.py) fixes the Spatial thinker example and Mathematicians (15-2021.00) in advance. There is no corresponding observed student label. It is a different experiment from the [frozen application trace](../trace.md).

1. **Encode.** The keyed domain levels in questionnaire order are (4,3,4,6,7,6). The same [scoring function](../../../ml/scibs_dev/demo.py) reverses raw items 4 and 7 per block, averages and reorders to (6,7,4,6,3,4). Training standardization gives (0.967839, 2.028041, −1.089589, 0.942042, −0.971363, −0.728390) followed by six zero missing flags.
2. **Share the student vector.** The first six of 32 coordinates of p are (0.860144, 0.322289, −0.699548, 0.165953, 0.861234, −0.024410). Both branches receive this same vector.
3. **Follow a real edge.** The largest attention coefficient among 35 eligible neighbors goes to Complex Problem Solving, HAS_TRANSFERABLE_SKILL, IM 4/5 = 0.8. The first message coordinates are (1.028492, 0.332621, 0.432898, −0.275147, 0.267672, −0.194079). The full 32-coordinate dot product divided by √32 is 0.249709. Softmax across the 35 neighbors yields 0.068376, compared with uniform 1/35 ≈ 0.028571. Attention is a mixing coefficient and has no causal interpretation.
4. **Aggregate and interact.** The first six context values are (0.376443, 0.330403, 0.740240, −0.209398, 0.271153, −0.086867). The first graph product is 0.860144 × 0.376443 ≈ 0.323795. The corresponding GMF product is −0.087350. The [aggregate trace](aggregate.json) includes the first six coordinates of both products.
5. **Compute the common head.** Using all 64 coordinates, the graph term is +0.003347, free-factor term +1.862335 and combined intercept −1.934669. Their sum is **−0.068987**. This decomposition applies to one forward pass. Removing the graph and retraining can change all terms.
6. **Decode.** Subtract centered thresholds (−1.383435, −0.443344, 0.450944, 1.375835) to obtain logits (1.314448, 0.374357, −0.519931, −1.444822). Thus $1+0.788257+0.592511+0.372868+0.190800=$ **2.944436**, fifth of 48.

| Fictional rank | Occupation | Expected interest |
|---:|---|---:|
| 1 | Nuclear Engineers | 3.192215 |
| 2 | Aerospace Engineers | 3.061904 |
| 3 | Architects, Except Landscape and Naval | 3.003289 |
| 4 | Electrical Engineers | 2.979528 |
| 5 | Mathematicians | 2.944436 |

## 7. Comparison with KGIMCS

[Xu and Gao, sections 2–4 and equations 1–12](https://link.springer.com/article/10.1007/s44163-026-00996-9) motivate personalized aggregation and elementwise factor interactions. The [historical comparison](../research.md) describes the original application. This study moves closer to the paper's personalized neighborhood mechanism.

| Methodological question | KGIMCS description | This development experiment |
|---|---|---|
| Graph | Extracted triples and knowledge completion | Auditable O*NET observation filters and label embeddings. No inferred facts |
| Personalization | User-dependent relation weights and sampled neighborhoods | Student query scores the complete message, including concept identity, relation and scaled observation. All one-hop neighbors participate |
| Factorization | Latent student/item interactions | Student features project into the same vector used in both branches. No student ID lookup |
| Fusion | Equation 10 weights representations. Nearby prose also describes concatenation | Concatenate products and fit one ordinal head end to end. No global mixture search or separate probability heads |
| Outcomes | Career knowledge interactions, negative sampling and classification measures | Observed 1–5 occupational interest, masked training, ordinal and ranking evaluation |

The contribution is an executable adaptation and controlled test of actual endpoint information. Existing methods underlie the components. We make no priority claim or cross-dataset superiority comparison. The practical conclusion is to retain the existing frozen system. A future test should independently review mappings and permissions, specify a meaningful effect size, freeze candidates, run matched combined-objective controls if planned, and use a fresh student cohort. Do not unlock the original test to resolve the present uncertainty.

## 8. Reproduce

From the repository root, use the [existing environment and pinned public indexes](../../../README.md#installation). Recorded runtime was Python 3.12.16, torch 2.10.0 and torch-geometric 2.8.1, arm64 CPU, deterministic operations and one Torch thread. The JSON records the development, vector and catalogue digests. The [study runner](../../../ml/joint/study.py) has no test mode, split selector, weight writer or external generation step.

```sh
# Anyone with the project dependencies and aggregate can regenerate the tables and charts.
.venv/bin/python -m ml.joint.report
.venv/bin/python -m pytest backend/tests/test_joint.py

# Authorized custodian only. Requires the existing private development.json and public assets.
out="$(mktemp -d)"
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.joint.study > "$out/aggregate.json"
diff -u docs/methodology/joint/aggregate.json "$out/aggregate.json"
```

Run the report command against the committed aggregate. It does not fit models. Numerical library or platform differences can affect low-order digits, discrete ranking and selected epochs. Do not replace published results with a rerun without recording its environment and protocol.

Public labels and observations are adapted from [O*NET 31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement implied. See [SCIBS acquisition and authorization limits](../../../evaluation/acquisition.md).
