# CC-SK2 · Can a masked training task improve occupational retrieval?

**Decision · Keep CC-SK1.** On 457 masked O*NET queries, the new joint design gained 0.00750 mean reciprocal rank over a retrained SK1 reference. Its paired 95% interval spans −0.00237 to +0.01749. Standalone GCN scored higher and two occupational groups regressed beyond the allowed limit. The selected candidate is a research checkpoint only. No deployment, additional tuning or change to the downstream pipeline followed evaluation.

[Protocol committed at a1f3362](protocol.md) · [Baseline inventory](start.json) · [Split audit](audit.json) · [Representation curves](embedding.json) · [Freeze at 1527d8c](lock.json) · [All tables](tables.md) · [Per-seed scores, intervals and groups](results.json) · [Fictional API examples and source rows](cases.json)

## Diagnosis before training

The starting revision was 6f488a7. [Diagnostics](../../../ml/sk2/diagnose.py) used the old training and development sections alone. Of 920 occupations, 917 had three training queries each, two had one and one had none. All 2,753 queries had six terms. Every training query pair was in the graph versus zero validation pairs. Training MRR was 0.16649. On development, retaining a skill or software term and subsampling to one, three and six terms gave MRR 0.01409, 0.03651 and 0.05174. In the one-term case only 90 distinct codes appeared first. In six-term queries, SOC 15 and 17 obtained 0.13927 and 0.12836 versus 0.05548 and 0.03817 for 19 and 47. Small groups and uneven evidence limit interpretation.

Occupation degree ranged from 6 to 429. Mean predicted degree was 70.19 versus 66.92 at origin, but correlation between degree and first-place frequency was only 0.016. Simple degree dominance is unproven. Factor norms ranged from 0.56 to 3.54. Seed 44 training CE fell from 5.067 at epoch 7 to 2.477 at 20 while validation MRR fell from 0.05174 to 0.03417. That supports early selection. Longer training alone has little justification.

Effective rank (exponential entropy of centered squared singular values) went from 10.05 for skip-gram job vectors to 21.57 after TransE. Reverse means had average cosine 0.929, and the final aggregate averaged over development profiles had effective rank 3.45. These are compression diagnostics across different representations. They cannot establish oversmoothing as a cause. Graph and GMF logits had mean within-query standard deviations 2.58 and 0.70. Their isolated MRRs were 0.04169 and 0.00776. This motivated testing alternatives to relation pooling and linear fusion.

## Observation and query design

[Source boundary](../../../ml/sk2/source.py) reads only the old split prefix through training, validates the mapping, and excludes 5,520 prior reservations. [Split construction](../../../ml/sk2/split.py) checks the catalogue generation, nodes, source file and row against the public graph. It allocates 62,788 distinct job–concept observations as follows.

Pool | Pairs | Queries | Origins | Unique query concepts
---|---:|---:|---:|---:
Graph | 46,779 | — | 920 | 8,724 graph concepts
Training | 10,585 | 10,588 | 904 | 739
Validation | 2,685 | 450 | 450 | 406
Final | 2,739 | 457 | 457 | 408
Visible diagnostic, reuses graph | — | 449 | 449 | 864

This is known-code retrieval. Validation and final origins are disjoint from each other, while training may use other attributes of the same jobs. Seed 2802 alternates origins within shuffled SOC groups. Every query has a skill or software term. Every graph job retains at least six neighbors, every withheld concept at least two graph occurrences. Withholding thus favors reusable concepts and limits inference about rare tools. The audit checks disjoint pairs, exact uniqueness and cross-split overlap against the [specified threshold](protocol.md). It cannot prevent every semantic paraphrase. Training reuses observations within each job's masked pool, with up to 12 distinct subsets per job and no repeated sampling by degree. The pool draw itself also passes the overlap filter. 860 jobs contributed 12 sets and 16 contributed none. Counts for lengths 3, 6 and 9 were 3,576, 3,530 and 3,452 with 30 capped intermediate sets. Occurrences comprise 14,387 skills, 17,344 software terms, 26,563 activities and 4,863 interests. SOC frequencies follow the available jobs. Equal discipline representation was not imposed.

## Mathematical implementation

```mermaid
flowchart TD
    A[Verified O*NET pairs] --> B[46,779 graph edges]
    A --> C[Disjoint observed query pools]
    B --> D[Name contexts → skip-gram → TransE]
    D --> E[Concept vectors and graph degree]
    D --> F[Job roots and six typed messages]
    C --> G[Canonical concept sets only]
    E --> H[Type addition and rarity-weighted attention]
    G --> H
    H --> I[Residual normalized student vector]
    I --> J[Relation attention and graph product]
    F --> J
    I --> K[GMF product with trainable job factors]
    J --> L[Concatenate and project to 920 logits]
    K --> L
    L --> M[Training CE or validation MRR]
    M --> N[Freeze before final scoring]
```

1. [Representation fitting](../../../ml/sk2/pretrain.py) uses the existing [skip-gram](../../../ml/joint/translation.py) implementation. Job documents concatenate graph neighbor names in UID order or per-job shuffled order. Separate name documents supply concept vectors. No job titles, descriptions or origin features enter the student encoder. Window two, five unigram^0.75 noise words, Adam 0.01, five epochs, seed 908. Normalize the mean word vector per document. TransE minimizes mean max(0, 1 + d(j,r,i) − d(j′,r,i)) with d = ‖Eⱼ + Rᵣ − Eᵢ‖₁, normalizing entity rows after each update. Corrupt the occupation only, preserving type and concept. A boolean 920 × 9,644 exclusion mask blocks all 68,308 screened positives, including reserved observations. This is the only use of complete adjacency in fitting, strictly a veto on noise. Unobserved pairs are contrastive examples with unknown relevance. Adam 0.005, twelve epochs, seed 909. Sorted and shuffled losses fell 0.401→0.069 and 0.380→0.066. Shuffling reduced average skip-gram occupation cosine from 0.918 to 0.901 and final TransE cosine from 0.415 to 0.398. Lower cosine did not predict higher validation MRR.
2. [Candidate](../../../ml/sk2/model.py) freezes E of shape 9,644 × 32 (920 roots followed by 8,724 concepts). R is a trainable 6 × 32 table initialized from TransE. For each unpadded item i in a B × L batch, let uᵢ = Eᵢ + Tᵣ with learned type table T, and aᵢ = softmaxᵢ(wᵀuᵢ + log(log(1 + 920/degreeᵢ))). Padding has zero weight. With z = Σ aᵢuᵢ, the B × 32 representation is p = Dropout₀.₁₅(tanh(LayerNorm(z + Wz + b))). The matched [reference](../../../ml/skills/model.py) uses raw entity attention and tanh(Wz + b). Both accept variable lengths.
3. For concept i, bᵢ is the mean of adjacent job roots. For each (j,r), cache [mean Eᵢ, mean bᵢ] over its neighbors, giving 920 × 6 × 64. For a present relation, hⱼᵣ = F(tanh(mean Eᵢ + U(mean bᵢ))), where F and U are affine 32→32. The one-hop variant omits U. Normalize exp(pᵀRᵣ) over present relations per job to get πⱼᵣ. The graph product is Gⱼ = p ⊙ (Eⱼ + Σ πⱼᵣ hⱼᵣ). The individual-weight variant adds a second six slots using inverse-degree-weighted means for both inputs. A per-type sigmoid of p divides each relation mass between uniform and rare-weighted messages **after** their separate nonlinear transforms. This limits conditioning to two distributions per type. It is less flexible than unrestricted edge attention.
4. GMF gives Mⱼ = p ⊙ Qⱼ, Q of shape 920 × 32 initialized with Gaussian SD 0.1 or copied from job roots and trained. Score = gᵀGⱼ + mᵀMⱼ, equivalent to a bias-free 64→1 projection on [Gⱼ, Mⱼ]. The gated alternative scales these vectors by sigmoid(vᵀp + b) and its complement. The implementation contracts directly into B × 920 scores. The winning typed arm has 33,152 active parameters, including 29,440 factors, 3,168 affine parameters, two 192-scalar tables, 64 normalization scalars, 32 attention weights and 64 head weights. The job-graph-free control keeps graph-pretrained query inputs and uses fixed random roots and messages with every slot present. The randomized control permutes roots and neighborhoods jointly. These controls address job-side grounding only.
5. [Fit](../../../ml/sk2/fit.py) uses CE = logsumexp(s) − sᵧ or the mean softplus(sⱼ − sᵧ) over the highest 16 competing codes or their sum. The single y is the observation origin. Competitors have no independent judgments. The enhanced arms use Adam weight decay 0.001 on Q. All use learning rate 0.005, batches of 256, 14 epochs, earliest peak validation MRR and one CPU thread. Training through the shared p updates both branches. Development gradient norms for the selected first batch were 0.02887 (projection), 0.00169 (relation), 0.01423 (graph map) and 0.01811 (factors). Two validation queries changed G and M by Frobenius norms 150.50 and 19.25. Restored validation logits matched exactly. Direct versus contracted fusion differed by at most 3.82×10⁻⁶ on those queries, within float32 reduction tolerance.

## Experimental findings

![Masked comparisons and training curves](comparison.svg)

[Training ledger](tables.md#training-ledger) includes unsuccessful arms. At seed 42 the reference peaked at 0.05040 versus 0.05564 with up to three six-term profiles per code and 0.05774 with all six-term profiles. More masked queries alone did not improve validation. These arms differ in optimizer steps per epoch. The typed package reached 0.06278 at epoch 3 and declined to 0.02583 at epoch 14. Type, residual, rarity, dropout and decay changes are bundled, so this cannot isolate their individual effects. Shuffling reached 0.05534. Removing reverse messages gave 0.04364. Individual weighting gave 0.05325 and graph initialization 0.05291. Gating improved that arm to 0.06186. Ranking alone reached 0.02377 and combined loss 0.05170. Width and TransE margin stayed fixed.

The locked winner was typed, sorted, two-hop, random-initialized GMF, concatenation and CE. Seed 42 won on validation. Private checkpoint `typed-joint-42.safetensors` has SHA-256 `e78e58e80d0397a17da28bd1d81ad2438aa082406018c456cc47e18f430db878` and 2,908,312 bytes. Seed 42/43/44 final MRR was 0.05460/0.05537/0.05478. All decision metrics use means over seeds, with the validation-selected seed reserved for the API exercise.

[Scoring](../../../ml/sk2/evaluate.py) uses all 920 codes and stable code order for ties. Baselines give equal scores, token-set intersection counts, exact concept intersection counts or cosine between normalized means of cached MiniLM name vectors. At origin rank r, hit = 1[r≤K], P = hit/K, recall = hit, NDCG = hit/log₂(r+1) and reciprocal rank = 1/r. These describe single-origin retrieval. Precision undercounts other potentially relevant jobs. Paired intervals resample origins 2,000 times with seed 2804 after averaging seeds per query. They omit training and split uncertainty and dependence among related occupations.

Metric | Retrained SK1 | SK2 | Paired 95% interval for change
---|---:|---:|---:
MRR | 0.04741 | 0.05491 | [−0.00237, +0.01749]
Recall@5 | 0.05398 | 0.06637 | [−0.00292, +0.02772]
NDCG@5 | 0.03391 | 0.04127 | [−0.00326, +0.01800]

All three point gains exceed 0.005. Top-five code coverage rose from 46.12% to 58.99%. Three adoption checks failed.

- The MRR interval crosses zero.
- Standalone GCN obtained 0.06427 versus joint 0.05491, outside the allowed 0.005 deficit. Joint minus GCN interval [−0.02068, +0.00172] does not establish superiority either way. Standalone GMF obtained 0.03576.
- MRR fell from 0.04413 to 0.02123 for SOC 19 (30 queries) and 0.03967 to 0.01826 for SOC 47 (31). Both exceed the allowed 0.02 loss. Lengths 3/6/9 moved from 0.05018/0.03724/0.05498 to 0.04788/0.05918/0.05764.

The job-graph-free and randomized controls obtained 0.03323 and 0.03391. The paired joint advantages have intervals [0.01155, 0.03253] and [0.01141, 0.03122]. Removing GCN from the fitted joint score yielded 0.01666. Removing GMF yielded 0.05331, with an interval for GMF's contribution of [−0.00907, +0.01241]. Both removals hurt on average, yet graph scores dominate (SD 1.53–1.69 versus 0.28–0.65). No reliable synergy claim follows.

Direct overlap necessarily gives the masked origin zero matches and obtained MRR 0.00141. On the separate 449 visible queries it reached 0.79891 versus 0.10762 for SK2 and 0.05983 for the matched reference. Visible queries differ in length and composition. This comparison explains why the masked task alone cannot identify the best everyday matching strategy.

## Application and reproducibility

[Scoped API exercise](../../../ml/sk2/cases.py) substituted only the verified bundle in an offline TestClient. All eight scores and codes matched direct inference for ten fictional profiles per checkpoint. Empty, unsupported and ambiguous inputs abstained. Median of profile medians over five warm requests after warm-up was 8.56 ms for deployed SK1 and 7.36 ms for SK2, including input validation, hashing, scoring, source joins and serialization. This excludes browser, résumé processing and LLM latency. SK2 warm tensor scoring averaged 0.634 ms across seed medians (31 calls each). Timing depends on machine state.

[Before and after](tables.md#fictional-api-examples) compares the actual application model with the candidate trained on different observations. Mechanical Design was excluded. Mathematics, Science, Operations Analysis, AutoCAD and MATLAB produced Chemical Engineers then Computer Hardware Engineers. The latter shared four terms, omitting Science. Electrical retained Science, Troubleshooting, LabVIEW, MATLAB and ngspice, excluding Circuit Design. The first suggestion changed from Biochemists and Biophysicists to Geoscientists, with only Science and MATLAB supporting the latter. Across ten profiles, total top-five evidence matches fell from 191 to 184. Counts can reward common attributes. Neither these counts nor the fictional rankings measure real student relevance.

For aggregate regeneration use `python -m ml.sk2.figures`. For a research replication use a disposable checkout at 1527d8c with the [training environment and pinned catalogue](../restore.md), cached MiniLM, and original lab mapping and split in private/cc-sk1/masked. Keep private/cc-sk2 absent initially. Move the checkout's tracked lock.json and embedding.json from docs/skill_model/sk2 into a separate comparison directory first. Never overwrite the lab copy.

```sh
export HF_HUB_OFFLINE=1
python -m ml.sk2.split
python -m ml.sk2.pretrain
python -m ml.sk2.fit
# Compare validation selection and split hashes to the recorded freeze before evaluation.
python -m ml.sk2.evaluate
```

The original study is complete. Do not tune on the reported results. Device, library versions, serialization and timings may vary. The runtime demonstration bundle excludes research splits and candidate weights. The application still uses CC-SK1 and its reviewed manual/résumé input path. Explanation retrieval, Gemini, comparisons and roadmaps follow ranking. No additional student data or historical test evaluation was used. Future work requires permissioned independent relevance judgments, especially for short profiles and neighboring engineering occupations.
