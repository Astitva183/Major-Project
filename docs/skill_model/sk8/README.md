# CC-SK8 · Can graded relevance recover hidden occupational activities?

**Decision — keep CC-SK4.** Replacing source recovery with graded listwise and pairwise supervision reduced masked NDCG@5 by 0.02852 versus the matched SK7 refit. All 920 candidates could be scored. The ranking failed the quality gates. The ordinary workflow still uses confirmed preparation and optional context without a questionnaire.

[Prospective design](protocol.md) · [Correction](correction.md) · [Final folds](typed-split.json) · [Checkpoint ledger](typed-lock.json) · [Comparisons](tables.md) · [All intervals](results.json) · [Replay](diagnostics.json) · [Nine fictional traces](walk.json)

## Study design

No untouched panel remained. This is exploratory grouped cross-validation on O*NET 31.0, with no participant records or SCIBS evaluation. The unit is an occupation supplying a constructed query. Every relevance grade is a proxy. Shared activities are a separate source signal but still correlated with visible attributes.

1. Use the historical SK1 list of 920 codes, shuffle with 8100 and reserve every third code in turn. Set aside every DWA key whose SHA256 integer is divisible by three across **all** occupations. A DWA is a detailed work activity linked from a task. Its key, links and task text are unavailable for training. Other evidence can still describe similar activities.
2. [Source extraction](../../../ml/sk7/data.py) reads the pinned snapshot and enriched overlay. [SK8 preprocessing](../../../ml/sk8/data.py) keeps unsuppressed relevant base interest OI ≥4, skill and work activity IM ≥3, observed software, positive knowledge strength (IM−1)/4 and distinct visible DWAs. Build unique normalized labels of at most 120 characters within base and context channels on fitting codes only. Unknown attributes are dropped. A job needs 12 supported links spanning at least two types including preparation or context.
3. Fitting sets have 613/613/614 jobs and 7692/7999/7947 concepts. Held-out rows and titles coexist in local evaluation metadata but never supply pretraining edges, vocabulary counts, mining vectors, training panels or losses. At inference, rebuild the full panel from supported attributes including new jobs. IDF, degree discount and score standardization are panel-dependent. This is cold origin retrieval with mixed candidates. The alternative jobs can be seen or unseen.
4. Draw preparation without replacement, proportional to IM/5 for skills and unit weight for software. Try one term alone, four with knowledge, five with a visible activity and forced software where available, and seven with knowledge plus another SOC family's activity. The latter simulates interdisciplinary intent without claiming a real student has it. Software has presence only. Importance affects sampling and supervision, never a claimed student proficiency. The student pool learns attention without receiving occupation-specific IM.
5. Reserve distinct three-term skill sets with a domain and activity, one per eligible origin, before drawing its training rows. Reject duplicate preparation sets within each fold. Cold queries number 303/300/302. Fifteen codes lack an eligible unique query under these requirements. All 905 have multiple visible positives. One lacks a masked alternative. Seen queries reuse training origins with different inputs. Sparse keeps the first term and both contexts. Absent removes both contexts.

The first run used a single label namespace, discarding Mathematics as both skill and domain. We invalidated all 54 fits before outer scoring. [Original split](split.json) and [ledger](lock.json) document the error. Commit 21f65b3 recorded the correction before repeating the same schedule. The corrected run preserves the original gates from c5b4ca5. Commit f9496eb froze all 54 corrected fits before evaluation. Only typed records contribute to results. No checkpoint selection from outer scores.

## Architecture and objective

~~~mermaid
flowchart TD
  O[O*NET snapshot and task overlay] --> V[Visible fitting attributes]
  O --> H[Reserved DWA keys for evaluation only]
  V --> T[Typed skip-gram then TransE]
  T --> P[Eight relation means for each job]
  T --> S[Attention over confirmed terms plus role-aware context]
  P --> G[Generated root and conditioned GCN messages]
  P --> F[Generated GMF factor]
  S --> G
  S --> F
  G --> J[Concatenate interactions and project]
  F --> J
  V --> E[Preparation and context evidence]
  J --> R[Standardized neural score plus scaled evidence]
  E --> R
  R --> M[Rank alternatives excluding origin]
  H --> M
~~~

[Pretraining](../../../ml/sk5/prepare.py) uses 32-dimensional Word2Vec-style typed skip-gram on graph triples, four epochs of logistic training on h·(t+r) against four corrupted heads. Eight TransE epochs minimize max(0,1+‖h+r−t‖₂−‖h′+r−t‖₂). Exclude every known fitting head for the tail. A universal tail stays available with a normalized mean fallback and no impossible corruption. None survived as universal here. The two Mathematics keys survive separately. Discard learned job rows. Freeze concept vectors and initialize trainable relation vectors from TransE.

[Panel and shared encoder](../../../ml/sk7/model.py) and [SK8 forward](../../../ml/sk8/model.py) use these operations for B profiles and J candidates.

- Mean concept vectors H have shape J×8×32 in order career interests, specific interests, essential skills, transferable skills, work activities, software, knowledge and DWA. Each absent channel is zero. Flatten to 256 and independently project to L2-normalized root and factor vectors of width 32. No job-ID lookup or per-job bias.
- Pool valid terms with softmax of a learned scalar per vector. Average valid context vectors multiplied elementwise by (1 + learned role). Apply separate 32×32 linear maps, sum and take tanh to obtain u. Missing context contributes zero. Let s = unit(u).
- Take softmax over relation dot products (Q u)·r, mask missing channels and renormalize per job. Add the weighted sum of unit(tanh(W(Hⱼᵣ+r))) to the root. Call this g. GMF uses the separate factor q. Project [s⊙g, s⊙q] with two 32-wide head rows and sum. The implementation contracts these terms without materializing B×J×64. Both products backpropagate into the shared encoder.
- [Evidence](../../../ml/sk3/model.py) uses overlap fraction A, weighted fraction I with weight 1+log((J+1)/(df+1)), skill/software/other hits divided by input count, summed IM/5 divided by input count U and A times min(1,√(median degree / degree)). Let E be their dot product with (6,8,7,7,7,.05,11). Context C averages present role matches with weights 1 for knowledge and 2 for activity. Final score = population z-score of neural projection + (.25+.75 sigmoid(b))(E+8C). Standardize over judged jobs in training and all candidates in inference. This score is uncalibrated.
- Let S be software hits divided by term count. Preparation P=(A+I+U+S)/3. Use .6P+.4C with context or P alone. Count thresholds reached at .35, .55 and .75 to obtain grade d. Use all positive grades. A zero grade alone is insufficient for a training contrast.
- [Mining](../../../ml/sk8/train.py) requires score ≤.15, zero software hits, knowledge strength below .625, no activity hit and no self or direct related occupation in either direction. Sample up to four each without reuse, same SOC major group, cosine-nearest summed MiniLM concept vectors, cosine-nearest binary skill/software links and random. Uniform uses up to 16. Actual counts differ where strata exhaust. No mining uses held-out DWA outcomes. Keep 2367/2369/2358 rows with positives and contrasts across matched arms. In fold zero 2116 of 2369 proposed rows had positive alternatives, averaging 112.08 alternatives over all rows. Historical softmax would penalize every such alternative.
- Normalize gains 2ᵈ−1 over positives to weights w. List loss is −Σ wᵢ log softmax(score)ᵢ over positives and sampled contrasts. Pair loss is Σ wᵢ meanₙ softplus(scoreₙ−scoreᵢ) over contrasts n. Average the two equally and then across queries. Unknowns have zero loss gradient. Contrast ablation uses uniform positive mass. Pair loss does not order positives against one another. This distinction matters when hundreds of jobs share a broad skill.

![Training histories](loss.svg)

Eight fixed AdamW epochs, batch 128, learning rate .005 and decay .01. Seeds 8101–8103 for SK8, source-softmax SK7 C and graded GCN plus evidence (uppercase GCN). Other fits use 8101. Lowercase gcn and gmf train standalone without direct evidence. Free and shuffle disrupt the neural occupation inputs while retaining real evidence and concept vectors. They isolate that input, leaving graph information elsewhere. Original uses SK7 unnormalized vectors, .5 neural multiplier and full evidence with graded loss. noGCN, noGMF and neural remove components at inference. Direct ranks by A+C. Evidence ranks by E+8C. SK4 replays the frozen base plus the common context bonus on mappable rows and has historical catalogue exposure.

## Results and interpretation

[Evaluator](../../../ml/sk8/report.py) computes visible grades on 920 jobs. Masked grade is min(3, shared reserved DWA count) with the origin removed. It measures shared activity recovery, not reconstruction of individual triples. Unobserved overlap receives zero evaluation gain, which may penalize incomplete sources. Use stable code ties, exponential gain and logarithmic discounts. P@5, R@5 and MRR treat any positive as relevant. Skill and context average A and C in the top five. Diversity is distinct two-digit SOC groups divided by five. Origin RR includes the source. Average metrics across seeds before 2000 paired bootstrap resamples with seed 5105. Intervals condition on this catalogue and overlapping fits. Seen intervals resample query rows including repeated origins across folds and can be too narrow. No multiple-comparison adjustment or student inference.

| Masked alternative comparison | NDCG@5 | SK8 difference and paired 95% interval |
|---|---:|---:|
| SK8 | .25446 | absolute interval [.23751, .27219] |
| SK7 | .28298 | −.02852 [−.03599, −.02091] |
| Evidence | .28336 | −.02889 [−.03616, −.02147] |
| GCN plus evidence | .25508 | −.00061 [−.00289, .00168] |
| Direct | .36587 | −.11141 [−.12428, −.09840] |
| Historical SK4, 893 common rows | .28619 | −.03103 [−.03925, −.02324] |

None of the three required .01 gains passed. SK8 scored .25517 on the SK4 subset and missed the .005 requirement. Visible NDCG@5 .96377 and context .48717 lost more than .02 against evidence (.99335 and .52389). Skill .92103 stayed close to .92501. Seen and sparse masked losses versus SK7 were .05572 and .06499. Removing context left .11570 masked NDCG@5. Candidate coverage passed at 920/920, while unique top-five exposure averaged 71.34–72.64% per fold. All nine primary runs passed participation and latency checks, with median warm single-profile forwards of .989–1.070 ms over 31 timings each, excluding loading and parsing.

**What went wrong?** The visible target rewards broad preparation. Job degree correlated .632–.691 with training positive counts. After locking, 15823/99048 mixed contrasts shared a reserved activity with their source versus 4958/109655 uniform. These are possible false negatives under a different proxy. Uniform scored .25424, so hard mining alone has little explanatory support. Pair-only reached .28906, list-only .25573 and uniform-positive contrast .24828. Original scaling reached .27511. These single-seed diagnostics suggest the list objective and changed neural/evidence balance deserve scrutiny. They do not identify a unique cause or qualify an alternative for deployment.

In fold zero seed 8101, first-batch head gradient norms were .41447 and .26899. Mean pairwise root and factor distances were .48526 and .74396. Across runs scales stayed near .497 away from either bound. Scaled evidence SD 4.93464 still exceeded neural SD 1 in the first run. Removing GCN or GMF changed 297 or 253 of 303 ordered top fives there. Yet neural-only scored .01604 overall, and randomized and graph-free occupation inputs reached .25425 and .25331. Both removal intervals include zero. One plausible explanation is compensation for the direct score during optimization. There is no demonstrated useful graph gain. Do not promote the best ablation after looking at results.

## Numerical demonstration and reproducibility

Use [the table](tables.md#fictional-demonstrations) with [full vectors and source rows](walk.json). Fold zero, seed 8101, Programming + Python + SQL with Computers and Electronics and software development yields Information Security Engineers. Its knowledge and DWA weights after masking are .20140 and .08889. The GCN projection −.032783 plus GMF −.023842 standardizes to −1.407969 across 920 jobs. Knowledge .9075 and DWA 1 give bonus 7.75333. Compute −1.407969 + .4970665 × (28.818665 + 7.753333) = 16.77075. Removing context ranks 15-1255.01 first. Mechanical and electrical cases both returned engineering teachers, and creative returned computer science teachers. Context changes scores without guaranteeing intent alignment. These are scripted fictional diagnostics using confirmed canonical inputs. No career accuracy follows.

The [catalogue audit](typed-split.json) found 93 codes with no usable attributes. Scanning primary-code records found only occupation descriptions and titles for those codes. Text alone cannot satisfy the attribute gate. The other three outside-panel codes have observations and were outside the fixed frame. Unsupported terms within the frame can also arise from vocabulary, support or masking rules.

From the repository root use the ML environment, local MiniLM cache, pinned raw db_31_0_text.zip and processed catalogue, SK1 mapping, SK4 overlay and SK3 frozen reference described in [SK4](../sk4/README.md). With private typed artifacts installed, verify offline without fitting.

~~~sh
export HF_HUB_OFFLINE=1
.venv/bin/python -m ml.sk8.verify
.venv/bin/python -m ml.sk8.tables
~~~

For independent regeneration use a disposable copy with empty private/cc-sk8-typed path (directory must not exist) and only protocol.md and correction.md in the SK8 report directory. Run modules ml.sk8.data, ml.sk8.train, preserve the typed ledger, then ml.sk8.report, ml.sk8.walk, ml.sk8.verify and ml.sk8.tables in order. Save verifier stdout as diagnostics.json after success. Timings and floating-point kernels can vary. Preserve original ledgers and never mix reruns with frozen hashes. All public observations are adapted from O*NET 31.0, U.S. Department of Labor, Employment and Training Administration, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
