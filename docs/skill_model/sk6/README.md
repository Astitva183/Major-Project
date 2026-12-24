# CC-SK6 · Can shared occupation factors transfer?

**Decision — retain CC-SK4.** In standalone GMF, generating factors improved cold mean reciprocal rank by .31950 but reduced seen MRR by .08868. The complete selected ranker did not demonstrate complementary value over matched controls. All measurements here are exploratory retrieval from the same public catalogue. They cannot establish student preference or career suitability.

[Prospective protocol](protocol.md) at a7ecf41 · [SK5 diagnosis](diagnosis.json) · [Split and embedding audit](split.json) · [29 frozen runs](lock.json) at fcc92de · [Tables](tables.md) · [Bootstrap intervals, checks and numerical records](results.json)

![Visible retrieval and selected curves](study.svg)

## Diagnosis

[Diagnostic code](../../../ml/sk6/diagnose.py) restored the SK5 development winner and read only SK5 train and development queries. Among 920 jobs, counts for 0 through 6 source examples were 383, 10, 7, 9, 11, 29 and 471. Values below average across jobs in each group. The accompanying record includes population SD and 10th, 50th and 90th percentiles.

Quantity | 537 positive jobs | 383 zero-positive jobs
---|---:|---:
Graph degree | 104.70 | 99.69
Factor norm | 1.02828 | .88361
Distance from initial root | .52462 | .48382
Mean development GMF logit | .001188 | −.000549
Mean standardized neural term | .06658 | −.09336
Mean final score | 11.72564 | 11.10680
Mean loss derivative with respect to each job score, summed over training queries | −.0000226 | .0000316
Final full-training factor gradient norm | .000739 | .000183

For SK5 the score derivative is (softmax(s)ⱼ−1[y=j])/N. A never-positive job receives positive score derivatives throughout. Lowering its score can reduce training loss. Standardization couples jobs, so this sign does not imply a particular factor update. Norm correlated .450 with positive count and .210 with degree. Across 135 development origins Pearson correlations of RR with norm and degree were −.052 and .007. Full MRR versus post-hoc GMF removal was .98535 vs .83779 on one in-sample query per positive job and .90681 vs .92472 on development. This pattern is consistent with negative transfer. In-sample status, exposure and query composition differ, and suppression is not proven causal.

## Graph and experimental boundaries

[Split builder](../../../ml/sk6/data.py) starts from the [SK5 projection](../sk5/README.md#projection-and-separation) of the [attributed O*NET 31.0 sources](../sk4/README.md#versioned-occupational-graph). Historical masked links remain absent. Eligible occupations have at least four available skill/software concepts, a positive usable knowledge value and at least two visible detailed activities. One additional task-linked activity was removed from each of 849 jobs, leaving at least two other source links for each selected concept. Projecting all equivalent paths to one pair first removes duplicates together. No task strings, inverse copies, family labels, educational proxies or inferred facts enter fitting.

The remaining 93,556 edges comprise 46,779 original six-type observations, 29,463 knowledge links and 17,314 DWA links. All 11,762 entities are connected. We refit the [typed skip-gram and TransE procedure](../sk5/README.md#architecture-and-mathematics) once for this mask. Each job center predicts typed concept contexts with four job corruptions, followed by L2 margin-one translation learning with one corruption. All known positives including masked links are excluded from corruption. This membership filter and evaluation filtering are the only uses of withheld positives during graph fitting and scoring. Unobserved pairs are contrasts. Four plus eight epochs took 7.84 seconds, final margin loss .26981. No predicted edge was promoted to evidence.

The randomized source assignment gave 509 supervised, 127 cold development and 213 cold final jobs. All 920 remain graph-visible. There are 1,967 training queries with 2/4/5/6 skills (509/509/484/465), variable knowledge and activity dropout and no repeated skill sets. Each eligible job has one disjoint three-skill query with knowledge and activity. Seen means a new combination for a job used as a positive. Cold means no positive or competing recommendation supervision. Catalogue reuse, available roots and public neighborhood statistics make this a graph-visible experiment. No earlier final queries were used for selection.

For training, select the 509 supervised logits **before** computing the mean, population SD or cross entropy. At inference all 920 candidates enter normalization and ranking. Forward arithmetic may compute unused columns, which have zero training gradient. Other origins compete for source identity, without a suitability judgment. The original 68,308 public direct observations remain available for evidence matching. Visible source retrieval is deliberately circular. In masked retrieval only the removed activity is supplied and all other known positive jobs are filtered. The historical skills-only architecture requires a skill, so the masked table omits its result. A direct evidence-only score ties after filtering. Code order resolves ties. No claims about student ratings follow from these tasks.

## Architecture

```mermaid
flowchart TD
  O[Verified development edges] --> P[Deduplicate task paths and mask links]
  P --> E[Typed skip-gram and TransE]
  E --> H[Eight typed concept means per occupation]
  E --> R[Known root and initial relation vectors]
  X[Confirmed skills and reviewed context] --> S[Shared student encoder]
  E --> S
  S --> G[Student-conditioned relation attention and GCN]
  R --> G
  H --> G
  H --> Q[Shared linear generator]
  Q --> M[Elementwise GMF]
  S --> M
  G --> L[Concatenation and linear head]
  M --> L
  L --> N[Normalize on permitted jobs]
  P --> V[Fixed evidence features with public skill observations]
  N --> Y[One source score]
  V --> Y
  Y --> T[509 supervised jobs in training]
  Y --> U[920 jobs in offline evaluation]
```

[Model](../../../ml/sk6/model.py) · [Training](../../../ml/sk6/train.py) · [Evaluation](../../../ml/sk6/report.py)

- Frozen E[11762,32] supplies 920 roots and 10,842 concepts. Eight typed vectors initialize trainable relations. For each job and type take Hⱼᵣ=mean of visible neighbor embeddings, zero when absent. The typed tensor is 920×8×32. Software and skills have separate channels. Task-to-activity is a collapsed path.
- Confirmed manual and résumé skills share the existing canonical IDs. For X[B,L], s=WₛΣ softmax(wᵀeᵢ)eᵢ excluding padding. For reviewed C[B,Q], c=W꜀ mean(eᵢ⊙(1+ρ_role)) with zero for missing context. Preparation and intention are distinct roles. p=tanh(s+c) is B×32. Training observes knowledge as preparation and activity as intention. Other role combinations remain unvalidated. The inherited adapter requires canonical confirmation. No degree, questionnaire or person identifier creates skills.
- GCN uses βᵤⱼᵣ proportional to exp((Wqpᵤ)ᵀrᵣ) over present types. The aggregate is hᵤⱼ=eⱼ+Σβᵤⱼᵣ tanh(Wₘ(Hⱼᵣ+rᵣ)). The interaction is g=p⊙h.
- A trains one factor per supervised job, initialized from its root. Every other job keeps its frozen root. B generates qⱼ=Wf vec(Hⱼ), Wf[32,256], a shared 8,192-weight map with no ID, root or bias. C adds δⱼ from a 509×32 table only for supervised jobs. The penalty is .01 times mean squared row norm. Unsupported jobs have exactly the generated factor. GMF is m=p⊙q for all arms.
- Concatenate [g,m] into 64 coordinates. The raw score is ℓ=wᵍᵀg+wᵐᵀm. Compute z=(ℓ−mean ℓ)/max(SD ℓ,10⁻⁶) over permitted candidates. Scores are λz + [6,8,7,7,7,.05,11,8]ᵀφ. These are constants outside the optimizer. Seven [evidence features](../../../ml/sk3/model.py) represent direct share, IDF share, general/software/other shares, mean importance and degree-adjusted share. The eighth is the weighted mean of verified context support, preparation weight one and direction weight two. λ=1 except the half arm, λ=.5. Scaling affects the entire neural term. Branch weights remain free.
- Minimize mean logsumexp(scores) minus origin score plus C's penalty where applicable. AdamW .005, decay .01, batches 128, 12 epochs, no early stopping. Seeds 6101–6103 except single-seed graph controls. Training took 29.30 seconds total excluding graph fitting and validation replay. Cold development MRR B/C/half was .84067/.83802/.84319. Half was frozen before final access. Gradients for seed 6101 on the first batch had norms .13522 skill, .08742 context, .00077 attention query, .03042 message, .22204 generator, .12784 and .06990 for the GCN and GMF head slices.

## Interpretation and controls

The [tables](tables.md) include costs, SOC groups, truncated profiles, coverage and exact training conditions. The unit is a source job. For its rank r, RR=1/r, Recall@5=I(r≤5), Precision@5=Recall/5 and NDCG@5=Recall/log₂(1+r). Support averages top-five skill fraction, knowledge importance and DWA presence, with context=(K+2A)/3. Coverage is the fraction of 920 codes appearing in top-five lists. Average metrics within origin over seeds, then bootstrap 2,000 paired origin samples. Intervals are conditional on this catalogue and these seeds.

MRR contrast | Seen change [95%] | Cold change [95%]
---|---|---
Standalone generated minus ID | −.08868 [−.11465, −.06162] | +.31950 [.27557, .36581]
Joint B minus A | +.01103 [−.00181, .02315] | −.00382 [−.01925, .01237]
Selected half minus A | +.01234 [−.00099, .02547] | −.00042 [−.01482, .01500]
Selected minus GCN with evidence | +.00296 [−.00456, .01070] | +.00412 [−.00359, .01227]
Selected minus evidence | +.02265 [.01029, .03636] | +.00806 [−.00929, .02658]
Selected minus deployed reference | +.02355 [.00996, .03722] | +.00997 [−.00716, .02870]

The cold joint contrasts missed the required .01 improvement with positive lower bound. Filtered activity MRR improved .00865 on cold origins but decreased .02058 on seen origins, exceeding the allowed .01 loss. Standalone transfer, alignment, short and absent context, SOC, cost and internal sensitivity checks passed. No endpoint substitution or new release was justified.

The matched SK4-style arm retrains the six-type skills backbone with the same enriched initialization, supervised ID factors and fixed evidence rule. The operational SK4 benchmark uses the actual frozen skill scorer with the experimental mask applied to context. Its historical supervision differs. A is the SK5 architecture retrained with corrected candidate handling and fixed coefficients. Neither comparison isolates the candidate-universe change alone. The graph-only and GMF-only rows exclude evidence. GCN denotes GCN with evidence. Direct uses skill fraction plus context support. Free replaces neural inputs with random vectors, shuffle permutes job-side summaries and roots. Both retain verified evidence. Post-fit removals restandardize surviving branches. Removing knowledge or DWA masks the corresponding query, message, generator channel and evidence while keeping pretrained vectors fixed.

Across cold queries, seed 6101, all 920 generated factors were distinct. Mean norm was 1.3974, mean pair distance 1.4389. SDs were .5 neural, 9.2013 direct and .9096 context. Half without evidence had cold MRR .0138. Evidence dominates. Masking the activity channel reduced full cold MRR to .6569, while masking knowledge yielded .8939. These observations cannot prove causal attribution or superiority of joint training. The 12,704-parameter selected checkpoint occupies 1,487,728 bytes. With graph and embeddings this is 23,866,872 bytes before shared catalogue and vocabulary. Warm scoring took .960–1.431 ms across seeds, median over 31 single calls excluding HTTP and review. Parameter counts include registered trainable head tensors even where one slice is unused in a standalone arm.

## Numerical walkthrough

[Trace code](../../../ml/sk6/walk.py) and [complete arrays](results.json) use the first cold row and seed 6101. Teaching Assistants, Special Education (25-9043.00) has zero positive training queries. Its 99 visible edges include Active Learning (Essential Skills row 6656), screen magnification and SESIS (Software Skills rows 20735 and 20738), Personnel and Human Resources (Knowledge row 21924) and teaching others to use technology (Tasks to DWAs row 9474). Distinctive software makes source identification easier.

The first student coordinate is tanh(−.031955−.093352)=−.124655. Relation weights [.08376,.08834,.05590,.05726,.05738,.51632,.08840,.05264] give aggregate coordinate −.237808. The first GCN product is .029644. Multiplying the 256-entry typed summary by the generator gives first factor coordinate .388637 and GMF product −.048446. The 64-coordinate fused head gives −.066201+.024433. Normalizing with mean −.050618 and SD .021598 then scaling by .5 gives .204865. Add 32.010002 direct and 5.913333 contextual points for **38.128201, rank 1 of 920**. This is source recovery, not a probability.

For three actual catalogue codes outside the panel the same map produced factors from compatible public attributes alone. Cardiologists, Dishwashers and Crematory Operators supplied 74, 168 and 69 distinct typed observations respectively. No new root or ID parameter was used. The full GCN still requires a root. No out-of-panel ranking quality was measured. In all five fictional pairs the same skills with different activity choices changed p, attention, both neural interactions and top-five order. Six of ten first results lacked visible task support. Statistical Assistants led both health and both creative examples. These are practical failure cases.

## Reproduction

Use the local SK5 research environment, original public catalogue, SK3 reference files, SK4 overlay, private SK5 graph and keys. [Verification](../../../ml/sk6/verify.py) checks hashes, reconstructs the graph and split, compares all development scores exactly and checks batch vs single inference within float32 tolerances (absolute and relative 10⁻⁵). It replays only the recorded illustration and fictional probes, without reselecting models.

```sh
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.sk6.verify
.venv/bin/python -m ml.sk6.tables
```

For independent replication use a disposable checkout with the prerequisites, no private/cc-sk6 and only protocol.md in docs/skill_model/sk6. Run ml.sk6.diagnose, ml.sk6.data, ml.sk6.train, ml.sk6.report, ml.sk6.verify and ml.sk6.tables as Python modules in that order. Reports and checkpoints use exclusive creation. Timing and serialization hashes may vary. Keep private artifacts outside Git. No model was deployed. Use [SK4 restoration](../restore.md) for application demonstrations.
