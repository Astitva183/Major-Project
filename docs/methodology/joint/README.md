# Joint relation-aware GCN–GMF for student occupation-interest prediction

**Historical MiniLM study.** For current serving use the [weighted two-hop methodology](../../methodology_audit.md). Original objectives, diagrams and protocols below remain specific to this one-hop study.

**Subsequent research.** The [KGIMCS comparison](translation/README.md) extends this architecture with student–relation inner products, two-hop aggregation and vector weighting. This page describes the retained MiniLM checkpoints. The new experiment compares a matched 50-step refit of Joint with sampled variants. The [comparison tables](translation/results.md) use different schedules from the historical results below.

**Scope of this report.** Both frozen joint checkpoints below require known occupations. The [separate inductive model](../../cold_start/README.md) computes a factor from each typed neighborhood and uses a shared bias. It scored 0.62443 NDCG@5 on eight unseen jobs per fold versus 0.66889 for description alone. These [development measurements](../../cold_start/results.md) answer a different question from ranking all 48 known occupations.

**Combined-loss finding.** With the same loss and training budgets, the frozen model averaged **0.65055 NDCG@10** against **0.64427** for 20 degree-preserving graph randomizations, **0.63599** for equal-capacity noise and **0.64778** for degree alone. The primary paired gain of **0.00628 [0.00154, 0.01137]** fell below the proposed 0.020 practical margin. The degree-only contrast included zero. All results use 43 reused validation students. [Section 10](#10-objective-matched-supplement) and the [supplementary tables](supplement.md) document the 66 control fits. Sections 1–9 describe the earlier study.

**Consolidated methodology report** · [Supervisor demonstration](supervisor.md) · [Independent evaluation protocol](independent.md) · [Standalone inference](#8-freeze-and-standalone-reproduction)

**Development experiment on SCIBS** · [Architecture SVG](joint.svg) · [Plan fixed before training](protocol.md) · [Original results](results.md) · [Aggregate data](aggregate.json) · [Earlier audit](../README.md)

**Earlier proposal.** A one-hop relation-aware graph attention layer and a GMF branch share the student encoder and feed one cumulative ordinal head. GCN–GMF here describes the graph and factorization family. The conventional symmetric GCN, standalone GMF and post-training score fusion are historical comparators. Only the historical score blend gives GCN zero weight. The definitive architecture was chosen for the research question, independently of which method topped the validation table.

**Original ordinal finding.** The ordinal model averaged **0.64496 NDCG@10**, versus **0.64019** under degree- and relation-preserving swaps. The paired difference was +0.00477 with a descriptive 95% interval of **[−0.00084, +0.01162]**. The direction favored the graph in all three seed averages, but a benefit of the correct endpoints remains uncertain. The joint model led the equal-parameter graph-free control on two seeds and narrowly trailed on seed 73. The optimized GCN remains the highest mean NDCG@10 in the matched six-composite comparison.

The outcome is reported occupational interest (1–5). That historical study did not change the then-current semantic ranking or establish a new held-out score or suitability result. The original study's 44-person test partition remained sealed. The training code never loads the raw SCIBS release, application weights or participant accounts. Only the authorized, hash-checked development object and public occupational inputs are read.

## 1. Experiment boundary

The [plan](protocol.md) was committed at `c7f65cb` after the historical [methodology audit](../README.md). The existing 43-person validation set has already been used to select multiple architectures. Recording a budget before this run limits further researcher discretion but does not undo earlier selection.

* **Inputs.** [`development()`](../../../ml/scibs_dev/data.py) checks the development SHA-256, release, exploratory mode and provisional mapping. There are 204 training respondents with 9,763 observed outcomes and 43 validation respondents with 2,056 observed outcomes. All 48 jobs are known at training time. Students are disjoint across splits. See [source and duplicate handling](../../../evaluation/scibs_results.md#sample-and-mapping).
* **Feature parity.** Everyone uses Math_SVI, Spatial_SVI, English_SVI, Science_SVI, ForLang_SVI and Athletic_SVI. [`fit_encoder` and `transform`](../../../ml/scibs/models.py) subtract each observed training mean, divide by its training population standard deviation (unit fallback), replace missing standardized values by zero and append six missing indicators. Matrices are [204,12] and [43,12]. No job response, identity, demographic, résumé, skill or account field enters the student projection. The 60-item historical join requires reading the original release, so it is outside this experiment.
* **Budget.** [`study.py`](../../../ml/joint/study.py) ran 13 neural fits per seed for seeds 42, 73 and 101. All **39 fits** completed, totaling 3,167 full-batch updates. Each has a 140-epoch cap, 30 epochs of patience and the earliest highest validation NDCG@10 checkpoint. Adam uses learning rate 0.01, weight decay 0.0001 and PyTorch defaults for other settings. Each fit starts with its seed reset. All joint interventions use the same initial trainable parameters within seed. Random graph construction uses separate generators. No post-result architecture search took place.
* **Artifacts.** The original study kept states in memory. Section 8 describes the subsequent private replay of only the six joint states. The [output](aggregate.json) contains environment and lock identifiers, panel counts, intersections, aggregate metrics, first-step gradient norms, curves, paired contrasts and a fictional example. There are no model state dictionaries, respondent-level predictions or ratings. Per-epoch arrays are [training objective before update, validation objective after update, validation NDCG@10 after update]. Scores use the selected checkpoint, which can precede the last epoch.

### 1.1 How the methods differ

The MiniLM study model is a **one-hop attention-based graph convolution with a jointly trained GMF branch**. Here “graph convolution” means aggregating messages over observed neighbors. It is different from applying a conventional GCNConv layer or a separate matrix per relation. The important distinction is where student information enters and where the two signals meet.

![Four modeling paths](paths.svg)

| Method | Computation and dimensions | What varies across students |
|---|---|---|
| Conventional GCN | [Original architecture](../../../ml/models/gcn_ranker.py) computes $S=D^{-1/2}(A+I)D^{-1/2}$, then $H_1=\mathrm{ReLU}(SXW_1+b_1)$ and $H_2=S\,\mathrm{Dropout}(H_1)W_2+b_2$. X is [1142,388], H₁ [1142,64], H₂ [1142,32]. | Job embeddings are fixed for a given checkpoint. A separate 12→64→32 student MLP interacts with each job after propagation |
| Optimized conventional GCN | [Centered residual model](../../../ml/scibs_dev/network.py) uses 388→32→32, adds the first layer to the second, centers across 48 selected jobs and adds learned 32-vectors. | Student MLP and factor product, with no conditioning of messages |
| Standalone GMF | $p_u=W_xx_u+b_x$, $s_{uj}=w^\top(p_u\odot f_j)+b+b_j$ for the matched implementation. There is no adjacency. | A feature projection replaces an ID lookup. Historical GMF additionally used 60 items and their flags |
| Score-level fusion | Independent model outputs are combined through $E(\alpha\ell_G+(1-\alpha)\ell_M)$ or $\alpha E(\ell_G)+(1-\alpha)E(\ell_M)$, with $E(\ell)=1+\sum_k\sigma(\ell_k)$ | A global validation-selected α = 0 returns GMF alone. The older application also offers mean ranks on the intersection with semantic matches. That is a separate display rule |
| Proposed joint model | A query from the shared student encoder weights the typed neighbors. Concatenate two [32] interactions into [64] **before** one prediction head. Backpropagate one objective through both paths | Both the occupation context and the two products depend on the student. The linear head is additive in the products. There is no learned global mixture percentage |

The conventional projection symmetrizes 39,540 unique pairs into [2,79080] indices and adds loops for 80,222 normalized entries. Its 388 inputs comprise 384 name-vector coordinates (zero for occupations) plus four type indicators. The proposed model instead retains direction, relation and scale as separate inputs. Semantic exploration also uses MiniLM but matches user terms to public concepts by exact, lexical or cosine similarity, then ranks by evidence points. It never supplies the joint model with targets.

### 1.2 Data lineage and historical estimates

The [SCIBS survey](https://www.mdpi.com/2079-3200/12/7/63) provided 292 unique respondent IDs and a 292×82 job grid with 23,876 observed ratings. [Crosswalk code](../../../ml/scibs/mapping.py) joins survey and comparison titles with explicit exceptions. Excluding shared, ambiguous and unsupported codes left 48 provisional mappings. One duplicate vector of six composites and 48 retained responses with matching missingness was collapsed using the lowest numeric ID, which may merge distinct people. Sorting the 291 representatives by the fixed [seeded ID hash](../../../ml/scibs/data.py) and rounding 70% and 85% boundaries gave 204/43/44. ID, demographic and outcome columns are excluded from predictors. The permission basis is [owner-confirmed exploratory use](../../../evaluation/acquisition.md). No independent mapping sign-off or external replication is implied.

**Archived original exploratory test only.** The following values were transcribed from the [original report including intervals](../../../evaluation/scibs_results.md#held-out-comparison). Those 44 students had 2,109 observed ratings. This consolidation never accessed their partition.

| Original method | NDCG@5 | NDCG@10 | MAE | RMSE |
|---|---:|---:|---:|---:|
| Job mean | .5503 | .5583 | .8787 | 1.1034 |
| Ridge | .5609 | .5830 | .8604 | 1.0887 |
| Conventional GCN | .1906 | .2467 | .9044 | 1.1416 |
| GMF | .5139 | .5582 | .8776 | 1.0978 |
| Score fusion | .5139 | .5582 | .8776 | 1.0978 |

The original BCE search used GCN weights 0, .25, .5, .75 and 1. The later [development sweep](../../scibs_dev/sweep.md) used increments of .1 for both pooling rules and maximized validation NDCG@10. Both stages chose zero. That identifies a grid optimum, not proof that every possible combination is inferior. In that development sweep the item-augmented GMF reached .6572. The centered conventional GCN reached .6527 versus .6517 under identity propagation, .6512 without semantics and .6515 under either within-type shuffling or neighborhood reassignment. The difference changed sign across seeds. The old GCN's mean second-layer cosine of .9996 suggests representation collapse. It cannot establish a causal explanation for the new architecture's results.

The new joint candidates have **development results only**. Their training is independent of the application checkpoints. The original threshold-selected networks, the architecture refits in Section 5 and the six joint checkpoints represent different runs.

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

### 2.1 Trace a Neo4j relationship into a tensor

[`import_onet.py`](../../../scripts/import_onet.py) validates nine tables. [`graph_from_snapshot`](../../../backend/app/services/graph_service.py) creates 10,050 domain nodes (1,016 occupations, 35 skills, 50 interests, 41 activities and 8,908 software examples) and 251,592 directed observations. Multiple scale observations can share the same endpoints. Neo4j is a parallel copy. The actual tensor exporter reads that same versioned public snapshot in memory. The following are read-only recipes against the [previously verified Neo4j lab](../../neo4j_lab.md), not a new live database run. Real row values below were checked in the local catalogue and frozen panel.

```cypher
:param g => 'onet-graph-v1:9cbedaf6d58a7e1df82a9f61e0416ccbfb9197aaf99f3dbad4695c2ac515b5bd'
```

Run each query separately. First check observation counts and how many survive the joint eligibility filter.

```cypher
MATCH (:Occupation {generation:$g})-[r {generation:$g}]->(c:CareerGraphEntity {generation:$g})
RETURN type(r) AS family, count(*) AS raw,
 sum(CASE WHEN NOT coalesce(r.recommend_suppress,false)
      AND NOT coalesce(r.not_relevant,false)
      AND ((c:Interest AND r.scale_id='OI' AND r.value>=4) OR
           ((c:Skill OR c:Activity) AND r.scale_id='IM' AND r.value>=3))
      THEN 1 ELSE 0 END) AS eligible
ORDER BY family
```

Then inspect all eligible neighbors for Mathematicians. Returning o, r and c instead of individual columns gives a graph view.

```cypher
MATCH (o:Occupation {generation:$g,occupation_id:'15-2021.00'})-[r {generation:$g}]->(c:CareerGraphEntity {generation:$g})
WHERE NOT coalesce(r.recommend_suppress,false) AND NOT coalesce(r.not_relevant,false)
  AND ((c:Interest AND r.scale_id='OI' AND r.value>=4) OR
       ((c:Skill OR c:Activity) AND r.scale_id='IM' AND r.value>=3))
RETURN type(r), c.element_id, c.name, r.source_file, r.source_row, r.scale_id,
       r.value, r.value / CASE r.scale_id WHEN 'OI' THEN 7.0 ELSE 5.0 END AS v
ORDER BY c.uid
```

The [panel builder](../../../ml/joint/model.py) maps names by **UID**, then sorts each job's neighborhood by relation index and concept row. Neo4j internal IDs and the query's display order are irrelevant. Zero-based panel row 6 is Mathematicians. Five of the 35 active slots in the [trace](spatial.json) are:

| Slot | Concept row | Relation index | Element and name | Source row | Normalized value |
|---:|---:|---:|---|---|---:|
| 0 | 1 | 0 | 1.B.1.b Investigative | Career Interest Types 1191 | 7/7 |
| 2 | 39 | 1 | 1.B.3.p Mathematics/Statistics | Specific Interest Areas 9709 | 7/7 |
| 7 | 54 | 2 | 2.A.1.e Mathematics | Essential Skills 2590 | 5/5 |
| 14 | 66 | 3 | 2.B.2.i Complex Problem Solving | Transferable Skills 6464 | 4/5 |
| 18 | 85 | 4 | 4.A.1.a.1 Getting Information | Work Activities 10580 | 4.15/5 |

For example, `ids[6,14]=66`, `types[6,14]=3`, `values[6,14]≈0.8` and `mask[6,14]=True`. This one slot selects E[66] and the fourth relation vector. Slots 35–65 are masked. An LV observation for the same endpoints would never create a second message.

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

### Complete exploratory comparisons

All contrasts are joint ordinal minus row NDCG@10. The three swap rows are included to show variability between null graphs.

| Method | Epochs 42/73/101 | NDCG@5 | NDCG@10 | MAE | RMSE | Δ [95%] |
|---|---|---:|---:|---:|---:|---:|
| mean | — | 0.53705 | 0.56338 | 0.86151 | 1.07352 | +0.08158 [+0.04502, +0.12424] |
| ridge | — | 0.61698 | 0.64103 | 0.78117 | 0.99997 | +0.00393 [-0.01182, +0.01969] |
| joint | 45/114/47 | 0.62607 | 0.64496 | 0.77877 | 0.99470 | reference |
| combined | 61/60/62 | 0.63608 | 0.65055 | 0.77330 | 0.98757 | -0.00559 [-0.01722, +0.00628] |
| swap481 | 45/96/47 | 0.62886 | 0.64304 | 0.77969 | 0.99189 | +0.00192 [-0.00467, +0.00979] |
| swap482 | 46/58/47 | 0.62486 | 0.64078 | 0.77687 | 0.98465 | +0.00418 [-0.00258, +0.01247] |
| swap483 | 49/40/46 | 0.61516 | 0.63675 | 0.77553 | 0.98345 | +0.00821 [+0.00191, +0.01521] |
| graph_free | 74/41/67 | 0.61542 | 0.63839 | 0.77804 | 0.98872 | +0.00657 [-0.00110, +0.01545] |
| no_relation | 47/56/69 | 0.62715 | 0.64287 | 0.77735 | 0.98444 | +0.00209 [-0.00503, +0.01034] |
| no_weight | 50/90/46 | 0.62405 | 0.64152 | 0.78117 | 0.99355 | +0.00344 [-0.00296, +0.00971] |
| uniform | 50/59/53 | 0.61213 | 0.64112 | 0.77941 | 0.99315 | +0.00384 [-0.00648, +0.01535] |
| no_semantics | 49/39/49 | 0.60924 | 0.64297 | 0.77953 | 0.98956 | +0.00199 [-0.00562, +0.01043] |
| gmf | 43/52/46 | 0.61069 | 0.64316 | 0.78172 | 0.99416 | +0.00180 [-0.00610, +0.01072] |
| original | 1/1/3 | 0.15447 | 0.20933 | 1.46324 | 1.56676 | +0.43563 [+0.36695, +0.50294] |
| optimized | 52/46/55 | 0.63175 | 0.65272 | 0.76614 | 0.99454 | -0.00776 [-0.02552, +0.00975] |
| fusion | — | 0.61069 | 0.64316 | 0.78172 | 0.99416 | +0.00180 [-0.00610, +0.01072] |
| swaps | — | 0.62296 | 0.64019 | 0.77736 | 0.98666 | +0.00477 [-0.00084, +0.01162] |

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

1. **Encode.** The keyed domain levels in questionnaire order are (4,3,4,6,7,6). The same [scoring function](../../../ml/scibs/scoring.py) reverses raw items 4 and 7 per block, averages and reorders to (6,7,4,6,3,4). Training standardization gives (0.967839, 2.028041, −1.089589, 0.942042, −0.971363, −0.728390) followed by six zero missing flags.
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

### 6.1 Reconstruct the forward computation from the private checkpoint

The [new trace](spatial.json) follows [`trace.py`](../../../ml/joint/trace.py) using the restored seed-42 ordinal model. Values are rounded for exposition. Full-dimensional operations are evaluated in float32. The walkthrough shows selected activation coordinates and block sums to keep trained parameter arrays private.

* **Projection at slot 14.** The first coordinate of $UE_{66}$ is the inner product of 384 inputs and the first projection row, 0.474198. Adding relation 3 gives 0.815115. Adding the value term gives $0.815115+0.213377=1.028492$. The same calculation produces 32 coordinates for each active message.
* **Normalization.** The attention denominator is 18.773457. The slot receives $\exp(0.249709)/18.773457=0.068376$. Its contribution to context coordinate 0 is about 0.07032. Summing all 35 weighted terms yields 0.376443. This occupation representation can change when the query changes.
* **GMF and concatenation.** The free occupation vector has norm 1.626218. Its first component is approximately −0.10155, recoverable for this coordinate as −0.087350/0.860144. The first four graph products are (0.323795, 0.106485, −0.517833, −0.034750). The first four GMF products are (−0.087350, 0.147609, −0.020997, 0.019082). The graph product occupies columns 0–31, GMF 32–63.
* **Head.** Consecutive groups of eight weighted coordinates sum to (−0.150147, 0.150891, 0.149324, −0.146722) and (0.054938, 0.575872, 0.542132, 0.689394). Add the combined intercept to recover the score in step 5. A small sum in the first block can arise through cancellation of larger terms.

### 6.2 Numerical loss and backward pass

![Backward propagation through both branches](backward.svg)

The fictional student has **no observed rating**. Instead of assigning one, evaluate the scalar ordinal loss for every admissible y. For a single observed cell the conditional loss and derivative would be

$
L_y=\tfrac14\sum_k[\operatorname{softplus}(\ell_k)-\mathbf1(y>k)\ell_k],
\qquad
\delta_y=(\hat y-y)/4 .
$

| Conditional y | BCE | ∂L/∂s | ∂L/∂v at slot 14 |
|---:|---:|---:|---:|
| 1 | .782107 | +.486109 | −.013075 |
| 2 | .453495 | +.236109 | −.006351 |
| 3 | .359906 | −.013891 | +.000374 |
| 4 | .489889 | −.263891 | +.007098 |
| 5 | .851094 | −.513891 | +.013822 |

The following chain uses upstream derivative 1 for s. Multiply by the applicable δ to differentiate the conditional loss, then divide by the observed cell count for its contribution to the full ordinal objective.

1. The two head blocks return $w_G$ and $w_F$ to their respective products. For the score, $r=w_G\odot p$. The factor gradient $w_F\odot p$ has norm 2.261981. The occupation bias derivative is one.
2. The softmax coupling yields $\partial s/\partial d_{14}=\alpha_{14}r^\top(m_{14}-h)=0.135135$. The first four message derivatives are (0.039286, 0.003390, −0.030635, 0.003818). Their full vector dotted with a gives $\partial s/\partial v_{14}=-0.026897$. For the y=3 row the product $(−0.013891)(−0.026897)$ explains +0.000374. High attention does not guarantee a positive derivative.
3. With $D_e=\partial s/\partial m_e$, accumulate $\partial s/\partial U=\sum_e D_e E_c^\top$, $\partial s/\partial t_r=\sum_{e:r_e=r}D_e$ and $\partial s/\partial a=\sum_e v_e D_e$. Add the direct product and attention paths for the student derivative (0.185943, 0.213561, 0.176192, −0.022904, …). Its outer product with x gives the student weight gradient. For entry (0,0), $0.185943\times0.967839\approx0.17996$.
4. For threshold gap i, $\partial c_k/\partial\gamma_i=\sigma(\gamma_i)(\mathbf1[k>i]-(4-i)/4)$ using one-based indices. Multiply by the negative logit derivatives and sum. The y=3 conditional gap derivatives are (−0.030143, −0.087402, −0.030879). The trace checks the score Jacobian for messages, encoder, factors, edge values and graph parameters against autograd, and the conditional score derivatives for all five levels.
5. For a real strict pair j preferred over i, the derivative of $\operatorname{softplus}(s_i-s_j)$ adds $+\sigma(s_i-s_j)$ to i and its negative to j. Normalize by the number of pairs and average with the ordinal gradient for the combined model. No preference is assigned to the fictional example.

**Observed aggregate training calculations.** At the selected post-update states, seed 42 ordinal has training BCE 0.359709. The combined model has $(0.355295+0.452262)/2=0.403779$ on the same training batch. These are data losses at fixed checkpoints. Published training curves instead measure the state before each optimizer update. With coupled decay, Adam uses $g=\nabla L+10^{-4}\theta$, updates first and second moments with β₁=0.9 and β₂=0.999, bias-corrects both, and subtracts $0.01\hat m/(\sqrt{\hat v}+10^{-8})$ from each parameter.

| Selected-state gradient norm, seed 42 | Ordinal | Combined |
|---|---:|---:|
| Shared student weights | .002332 | .002074 |
| Semantic projection | .000823 | .000956 |
| Relation table | .000977 | .000853 |
| Value coefficient a | .000704 | .000569 |
| GMF factors | .001209 | .001258 |
| Graph head block | .001966 | .001814 |
| Factor head block | .001088 | .000956 |
| Input edge values | .000099 | .000203 |
| Input concept vectors | .001541 | .002915 |

[All six diagnostic records](gradients.json) contain nonzero norms for each of the five relation rows, both head blocks, the learned scale vector, the shared student projection and the free factors. Gradients with respect to public values and concept vectors are sensitivity checks on temporary differentiable copies. The actual optimizer updates neither those inputs nor the discrete edges. Padded edge derivatives were exactly zero. The original first-step gradients and all recorded pre-update training losses were also reproduced. Computational participation does not establish graph superiority.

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

## 8. Freeze and standalone reproduction

[Manifest](../../../ml/joint/freeze.json) · [Fixed replay and CLI](../../../ml/joint/frozen.py) · [Supervisor demonstration](supervisor.md) · [Future protocol](independent.md)

| Objective | Seed 42 | Seed 73 | Seed 101 |
|---|---:|---:|---:|
| Ordinal | 45 | 114 | 47 |
| Equal ordinal and ranking loss | 61 | 60 | 62 |

These are **epoch counts already selected at b0944ca**. No new selection was performed. The replay uses the exact training rows, original initialization, one deterministic CPU thread, no dropout and the Adam settings above. It matches each of 389 pre-update losses across the six runs and each initial gradient norm. Only after reaching a fixed endpoint does it check that the recorded validation objective and NDCG@10 match. The development object contains both train and validation rows. No original test file or raw release is needed. The earlier study did not preserve its model bytes. Replay consistency with historical traces and byte equality between fresh fixed replays are separate checks.

The single private `private/scibs-joint-v1.safetensors` file (620,521 bytes, mode 0600 on the prepared Mac) contains six parameter sets, training means and scales, panel indices, normalized observations, masks, public vectors and names. It has no respondent rows. The pinned SHA-256 is `43c5a2c44482f00199677f0e83fe0ac3862dfa5818ab51d7cd0cea446d860c22`. Never distribute this artifact or add it to Git. These are inference states without optimizer moments. The existing application bundle is untouched.

**Fictional inference.** From the repository root use the project Python environment with Torch and safetensors. The stored tensors allow standalone use without the development data, catalogue service, Neo4j, encoder download or web server. Missing or altered bundles are rejected. The command accepts only the spatial, language and sports fictional presets, both objectives, the three recorded seeds and top 1–48.

```sh
.venv/bin/python -m ml.joint.frozen predict --profile spatial --objective ordinal --seed 42
.venv/bin/python -m ml.joint.frozen predict --profile language --objective combined --seed 73
.venv/bin/python -m ml.joint.frozen predict --profile sports --objective combined --seed 101 --top 10
.venv/bin/python -m ml.joint.frozen trace --profile spatial --objective ordinal --seed 42
```

All 18 preset/checkpoint combinations ran. Comparing 864 scores with and without gradients enabled gave identical occupation orders and maximum absolute difference 5.96×10⁻⁷. The archived seed-42 spatial trace matched exactly during replay. These are numerical checks on fictional inputs.

**Final review, inference only.** The main [ranking service](../../../backend/app/services/ranking/learned.py) loads the seed-42 ordinal or combined checkpoint on demand. It validates the generation and digest, recomputes attention per student and sorts all 48 expected ratings descending with code as tie-break. The API receives complete answers to original demonstration prompts. There are no personal records in the comparison below. With the matching public catalogue and cached MiniLM index, run

```sh
HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.verify_joint
```

This [check](../../../evaluation/verify_joint.py) reconstructs the five typed families and all panel tensors, verifies the numerical example and compares the API with the standalone predictor. The [verification record](../../verification.md) separates software agreement from predictive performance.

**Historical recovery procedure, excluded from release verification.** Both `replay` and `verify` below fit models and require separate authorization. Do not run them for review. The original run environment used Python 3.12.16, Torch 2.10.0, PyG 2.8.1 and arm64 CPU. Use the [pinned environment and catalogue setup](../../../README.md#installation), original public embedding index and authorized private development object. The pinned aggregate is the reference, not a mutable configuration. Other numerical libraries may fail exact checks. Investigate mismatches instead of replacing hashes. Use only the appropriate command below. Neither runs the sweep.

```sh
# Create once on a prepared machine only when the private bundle is absent.
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.joint.frozen replay

# On a machine with the bundle, compare a new fixed replay without writing weights.
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.joint.frozen verify

# Rebuild aggregate tables and charts without training or private data.
.venv/bin/python -m ml.joint.report
.venv/bin/python -m pytest backend/tests/test_joint.py backend/tests/test_joint_frozen.py
```

## 9. Decision

The real-edge ordinal model has a small positive average validation contrast, with uncertainty spanning zero. Combined loss improved the joint point estimate, but matched combined-loss null models were not part of this study. The [prospective design](independent.md) specifies them before a new cohort, with a proposed minimum useful gain of **0.020 absolute NDCG@10**. This threshold applies only to future confirmation. Keep the current application and both research candidates unchanged.

Public labels and observations are adapted from [O*NET 31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement implied. See [SCIBS acquisition and authorization limits](../../../evaluation/acquisition.md).

## 10. Objective-matched supplement

**Exploratory development validation after academic-v1.0.0.** Did the combined-loss model benefit from the correct assignment of occupational neighbors when its controls used exactly the same loss? On 43 reused validation students, the real graph led randomized endpoints by **0.00628 NDCG@10**. Its descriptive paired 95% interval **[0.00154, 0.01137]** lies above zero and below the prospective +0.020 practical margin. This is a small ranking difference in this cohort. The primary practical criterion was unmet. There is no new test estimate.

[Plan committed before fitting](supplement-plan.md) · [All metrics and intervals](supplement.md) · [Aggregate records](supplement.json) · [Analysis source](../../../ml/joint/supplement.py)

![Combined objective means and intervals](supplement-scores.svg)

### Design and checks

The plan at c7331b4 applies the [prospective protocol](independent.md) to a limited development comparison. The original results in Sections 1–9 and the released checkpoints are unchanged. We loaded all three combined-loss states without refitting. We verified the public graph tensors, job ordering, training statistics, checkpoint digest and each seed's four archived validation metrics to within 0.000001. Only the hash-locked development file supplied student data. No test, raw questionnaire, account or fictional inputs entered the comparison.

Each arm uses 12 predictors derived from the same six composites, the same 32-dimensional student encoder architecture, 48 known jobs, GMF interaction and ordered head. Each control resets initialization to the corresponding original seed. Seeds 42, 73 and 101 receive respectively 61, 60 and 62 full-batch Adam updates on 204 training students (9,763 ratings). The objective is half cumulative BCE and half strict-pair softplus as in Section 3. Learning rate 0.01, weight decay 0.0001, no dropout. We completed 66 control fits and 4,026 updates. No sweep or early stopping was allowed. The real graph originally benefited from validation-based epoch selection. Imposing those epochs on controls can favor the real graph.

| Intervention | What the comparison can isolate |
|---|---|
| 20 endpoint draws × 3 seeds | Replace concept assignments within relation on all 39,540 eligible edges, retaining job weights and degrees on both sides. Preserve the 14,548 parameters and keep all draws |
| Fixed graph-free noise × 3 seeds | Replace all public graph inputs with 40 noise slots per job, generator 481. Equal parameter count. This changes several input properties together and still permits job identification |
| Degree only × 3 seeds | Use actual neighbor counts with coordinate one equal to standardized log(1 + degree) across jobs and the remaining 31 coordinates zero. Identical messages give uniform attention. Freeze 12,480 generator scalars, leaving 2,068 trainable, including head coordinates with zero graph input. This diagnostic is capacity-unmatched |

The swap algorithm attempted 395,400 switches per draw. A separate counter reproduced the endpoint sequences. Accepted counts ranged from 43,793 to 44,257, averaging 43,970.8. The panel retained **73.10%** of the original endpoint pairs on average (72.14–73.82%). Thus randomization disrupted only part of the observed structure. Across draws the three-seed mean NDCG@10 ranged from 0.63966 to 0.65110 (sample SD 0.00276). One draw exceeded the real graph. The real graph led the draw average for every model seed.

### Paired interpretation

All 43 students qualified with at least ten observed ratings and positive ideal gain. All methods produced finite predictions for all 48 jobs. We used the same 2,056 observed ratings for evaluation. Score each fit separately, breaking ties by code. Compute graded NDCG using rating minus one and take MAE and RMSE within each student. Average draws within seed and seeds within student before equally weighting students. For each comparison subtract control from real within student. Use 10,000 whole-student bootstrap resamples with Torch seed 42, common indices across methods and 2.5th and 97.5th percentiles. Intervals condition on these fits and graph draws. They omit selection uncertainty, and secondary contrasts are descriptive without multiplicity correction.

![Real graph minus controls with paired student intervals](supplement-paired.svg)

* Against graph-free noise the real graph gained 0.01456 NDCG@10 [0.00403, 0.02612]. Against degree only the gain was 0.00277 [−0.00578, 0.01158]. The latter comparison cannot separate useful endpoint information from degree with confidence.
* Degree only led at K=5 (0.63778 versus 0.63608). Randomization slightly lowered RMSE (0.98712 versus 0.98757). Every paired MAE and RMSE interval included zero. The ranking contrast did not translate to a consistent error advantage.
* On the 37 complete panels the primary difference was 0.00744 [0.00247, 0.01270]. Six partially rated panels were omitted only for this sensitivity check. This subset supplies no independent replication.

The original 44-student partition remains sealed. The practical margin is context for future evaluation. No prospective gates were tested, no control weights were retained and no application change follows. Formal evaluation would require fresh approved data, separately frozen comparators and the remaining same-objective controls.

### Reproduction boundary

Regenerate the tables and charts from public aggregates alone with the research dependencies installed.

```sh
.venv/bin/python -m ml.joint.supplement_report
.venv/bin/python -m pytest backend/tests/test_joint_supplement.py
```

For authorized reproduction only, the exact computation below trains all 66 controls in memory and emits aggregate JSON to a fresh temporary file. It requires the locked development object, public index and original owner-only joint bundle. No training is needed to present the figures.

```sh
out=$(mktemp)
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.joint.supplement > "$out" &&
  cmp "$out" docs/methodology/joint/supplement.json
```

Exact byte equality depends on the original runtime. Do not change the frozen manifests to accommodate a mismatch.
