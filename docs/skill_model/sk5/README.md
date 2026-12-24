# CC-SK5 · Does neural context improve source retrieval?

**Retain CC-SK4.** On 206 new constructed queries SK5 reduced source MRR by .05409 (paired 95% interval −.08077 to −.02827). Both neural branches responded to context. Their participation alone did not improve retrieval. No endpoint, default, questionnaire, checkpoint in use or academic package changed.

[Prospective protocol](protocol.md) at b2f9a1d · [Projection and embedding logs](projection.json) and [checkpoint lock](lock.json) at 73101f1 · [All comparisons](tables.md) · [Intervals and 14 full fictional traces](results.json)

![Loss curves and visible retrieval](study.svg)

## Projection and separation

See [source inventory, O*NET 31.0 attribution and licenses](../sk4/README.md#versioned-occupational-graph). The unchanged public graph has 31,045 entities and 354,042 observations. The model uses a distinct bipartite projection. The first 920 rows are the sorted panel codes, followed by the original 8,724 concepts in mapping order and 2,118 sorted reviewed context keys. Exact triple order is preserved by [prepare.py](../../../ml/sk5/prepare.py). One connected component contains all 11,762 entities. Undirected degree minimum, quartiles, 95th percentile and maximum are 1, 1, 1, 5, 94 and 909. See projection.json for each type's distributions, including jobs of degree zero.

Index and message | Jobs | Distinct tails | Edges
---|---:|---:|---:
0 Career interest | 698 | 6 | 1,161
1 Specific interest | 647 | 41 | 1,298
2 Essential skill | 817 | 10 | 3,665
3 Transferable skill | 796 | 25 | 4,310
4 Work activity | 905 | 41 | 13,328
5 Software | 903 | 8,601 | 23,017
6 Knowledge | 909 | 33 | 29,463
7 Task-linked detailed activity | 920 | 2,085 | 18,163

The 94,405 edges include 46,779 SK2 development edges. The public SK3 evidence layer separately retains 68,308 original direct observations, identical for SK4 and SK5. Knowledge uses positive unsuppressed, relevant (IM−1)/4 values in evidence and binary presence for embeddings. A task path is a binary occupation-to-DWA edge regardless of path count. The underlying task ID and file rows remain available for inspection. No raw task nodes or texts, translated predictions, reverse copies, titles, SOC, related occupations, zones or education enter the projection. Family and relatedness could expose shortcuts. Preparation describes typical observations and cannot establish abilities. Broad work activity and DWA may remain semantically correlated.

Source-query jobs were shuffled once into 552/138/230. We withheld one shared DWA per validation and final origin (368 links) before fitting. Every path to the same DWA from that origin is removed by projecting first. No evidence entry survives for those pairs. The full positive mask serves only to avoid false corruptions and filter known alternatives at evaluation. This membership filter is a limited use of withheld information. All jobs remain graph-visible. No old evaluation queries or participant data enter this study.

The visible task uses up to six globally distinct skill sets per training job, uniform requested size 1–6, retry cap 25, independent .30 knowledge and activity dropout. Missing usable channels and duplicate rejection leave 537 training jobs, 135 validation and 206 final full queries. Of 3,066 training sets, 1,465 include both context types, 632 knowledge alone, 654 activity alone and 315 neither. Selection favors jobs with more distinct combinations. Visible validation and final queries use four skills plus one knowledge and one DWA. Short keeps the first skill. Absent removes both context inputs and measures alignment against the original omitted terms. These are occupational facts used for source recovery. No student preferences, degree labels or qualifications were observed. Source retrieval is partly circular.

## Architecture and mathematics

```mermaid
flowchart TD
  P[Public O*NET observations] --> M[Deduplicate paths and hide 368 links]
  M --> W[Typed skip-gram then TransE]
  W --> T[Occupation roots and typed mean messages]
  W --> X[Confirmed concept vectors]
  SK[Reported skills] --> X
  C[Reviewed preparation and direction] --> X
  X --> U[Skill attention plus role-modulated context]
  U --> G[Student-conditioned GCN]
  T --> G
  T --> F[Graph-initialized trainable GMF factors]
  U --> F
  G --> H[Linear head over concatenated interactions]
  F --> H
  H --> Z[Standardize across 920 jobs]
  M --> E[Visible knowledge and DWA matches]
  S[Public skill evidence] --> E
  E --> Y[One score per occupation]
  Z --> Y
  Y --> L[Source cross entropy during training]
  Y --> R[Offline research comparison only]
```

**Word2Vec and TransE.** Graph-token skip-gram uses a job as center and a typed neighbor as context. Each positive logit is eⱼᵀ(eₜ+rᵢ). Minimize softplus of the negated positive plus four softplus contrast logits. Uniformly corrupt the job only, rejection sampling against every known positive for that tail across relation types. Unknown associations are contrastive samples. Shared centers encode co-occurrence indirectly. There are no title tokens or per-student fits. All edges receive equal frequency, so common concepts receive more updates. Direct evidence includes specificity to temper this effect. Four epochs give 377,620 positive and 1,510,480 contrast presentations per enriched run. Vocabulary size 11,770 includes eight relation tokens.

Normalize entities and relation initializers, then optimize max(0,1+d⁺−d⁻), d=‖eⱼ+rᵢ−eₜ‖₂ with one corrupted head per triple and entity normalization after each step. Eight epochs give 755,240 pairs. Both stages use Adam .005, batches of 2,048. The 32-wide full run took 8.44 seconds. Skip-gram loss fell 2.7784→1.2754 and TransE .6557→.2704. Knowledge median positive/contrast distances were 1.936/3.128, DWA .499/1.395 on training edges. Width 64 tested whether extra capacity improves link separation. Its final margin loss was .2571 and runtime 9.14 seconds. The six-type control retained unused extra token slots and took 2.29 seconds. Only width 32 entered rankers. No predictions were written to occupational evidence.

**Student.** [Model code](../../../ml/sk5/model.py) reads padded skill IDs X[B,L] and reviewed concepts C[B,Q]. The adapter accepts exact canonical confirmed keys, deduplicates by key and role and ignores unsupported entries. Field, subject and knowledge use preparation role 0. Interest, domain, activity, career and learning use direction role 1. Training uses knowledge for preparation and DWA for direction, so role and concept type are confounded. Additional role combinations lack validation. Free text and degrees never create skills. For padding-masked skill attention α=softmax(wᵀeᵢ), s=WₛΣαᵢeᵢ. Context c=W꜀ mean[eᵢ⊙(1+ρ_role)] over valid entries, zero if empty. The shared student vector p=tanh(s+c) has shape B×32. No identity input. The frozen representation table supplies all concept vectors.

**GCN.** For each job j and type r cache mean neighbor vector μⱼᵣ [920,8,32] and presence mask. Occupation-task-DWA is a collapsed two-edge path. No extra learned task hop or within-type concept attention is claimed. Messages mⱼᵣ=tanh(Wₘ(μⱼᵣ+rᵣ)). Logits (Wqp)ᵀrᵣ are normalized over present relations for each job. Absent weights are zero. The implementation renormalizes a shared softmax using the mask, with denominator floor 10⁻¹². Relation vectors start from TransE and remain trainable. The residual aggregate hⱼ=eⱼ+Σβⱼᵣmⱼᵣ gives gⱼ=p⊙hⱼ.

**GMF and prediction.** Trainable factors f[920,32] start from occupation roots. uⱼ=p⊙fⱼ. The bias-free linear concatenation head computes lⱼ=wᵍᵀgⱼ+wᵐᵀuⱼ. Its efficient contraction avoids materializing both B×920×32 interactions outside trace mode. Complexity O(BJRD + JRD² + BLJ) for J jobs, R types and D latent coordinates, plus O(BQJ) context matching. Center l and divide by population SD floored at 10⁻⁶. Add the dot product of eight softplus coefficients and verified features. Seven [SK3 features](../../../ml/sk3/model.py) cover overlap, IDF share, general/software/other shares, importance and degree-adjusted share. The eighth is mean context alignment weighted 1 for preparation and 2 for direction. An optional sigmoid student gate multiplies the evidence sum. The selected head is ungated.

**Protocol qualification.** The protocol says “fixed softplus evidence coefficients.” The implementation initializes seven raw values from SK3 and the eighth at 8, then optimizes them globally. They are shared across queries but were **not frozen during fitting**. Treat the evidence runs as a deviation from a literal frozen-coefficient design. No retrospective rerun or change to the thresholds. The selected coefficients are 7.5294, 8.6812, 7.5362, 7.4496, 6.7832, .0409, 11.2103 and 7.7338.

[Training](../../../ml/sk5/train.py) minimizes mean logsumexp(scores) minus the origin score over all 920 candidates. The derivative is softmax minus the origin indicator. Other jobs compete as alternative sources, not verified unsuitable careers. Gradients flow through standardization, the two head slices, factors, relation attention, messages and both encoder paths. Frozen graph vectors stay fixed. First-batch gradient norms for the selected run were .39489/.38804 for the head slices, .27489 for factors, .01894 for relations and .06125 for messages. Of 33,993 registered parameter scalars the unused ungated linear gate accounts for 33. All 15 runs used the locked budget and took 22.20 seconds of ranker training combined. Development MRR .90681 selected evidence seed 5102. The higher no-knowledge development control was ineligible.

## Evaluation and decision

[Evaluation code](../../../ml/sk5/report.py) ranks in stable panel order. With one known origin of rank r, RR=1/r, Recall@5=I(r≤5), Precision@5=Recall/5 and NDCG@5=Recall/log₂(1+r). Alignment means the top-five average of skill fraction, normalized knowledge or binary DWA match. Context=(K+2A)/3. Coverage counts distinct top-five occupations divided by 920. All 920 were scored. Paired intervals use 2,000 percentile resamples of origins, conditional on this catalogue and trained models. They do not capture generalization to independent students.

Measure | SK4 | Selected SK5 | Difference and paired 95% interval
---|---:|---:|---
Full MRR | .90598 | .85189 | −.05409 [−.08077, −.02827]
Context | .52825 | .49731 | −.03094 [−.04161, −.02045]
Skill | .78495 | .78301 | −.00194 [−.00413, approximately 0]
One-skill MRR | .64880 | .47619 | −.17261 [−.21141, −.13490]
Absent-context MRR | .74836 | .68563 | −.06273 [−.09269, −.03434]
Filtered activity MRR | .00821 | .00257 | −.00564 [−.00875, −.00297]

The primary MRR, context, absent-context and discipline criteria failed. SOC 25 lost .118 MRR across 16 origins. Skill and runtime passed. Warm median scoring over 31 single-query calls was .867 ms versus .790 ms with the SK4 context vector precomputed. These exclude loading, HTTP and review. The 1,573,092-byte checkpoint also requires the graph, key list and full representation file, together about 24.3 MiB. Top-five coverage fell .6304→.6011.

The masked diagnostic uses 230 DWA-only queries, removing all other known positive jobs from competition. SK4's ordinary endpoint requires skills. Its research-only context score ties on every remaining job, so its MRR is a code-order baseline. Skills-only and direct controls with no information would likewise tie. The .02 tolerance passed arithmetically but is too loose here. SK5 had zero Hits@10. Standalone filtered TransE MRR was .12122 at 32 and .14822 at 64, with Hits@10 .25217 and .26957. Embedding recovery did not transfer reliably to joint ranking. These are different tasks from the original SK4 study.

Direct means skill fraction. Enriched adds context to that fraction. MiniLM compares normalized means of skill names against all publicly linked concept names. Neural-only arms compare six vs eight relations without context, individual branches, joint, randomized job-side rows, random graph-free inputs and skip-gram alone. The random controls retain constructed queries and the randomized graph retains real query embeddings. The plain arm removes learned role modulation while keeping explicit evidence weights. noK and noA remove inputs, corresponding messages and evidence while retaining shared pretraining. They cannot isolate the entire effect of training on those relations.

All primary seeds underperformed SK4 (.85189, .8495, .8458). The gated variant reached .8322 with mean gate .837, SD .103 and range .371–.951. Global evidence SD 9.433 exceeded standardized neural SD 1. Evidence alone reached .9004 MRR. Removing the GCN or GMF at inference and restandardizing changed 174 or 202 top-five orders and yielded .8648 or .9014. The separately trained GCN reached .3811, GMF .0025 and neural joint .0028. Job-specific factors can penalize unseen source-query jobs because those jobs competed in every training denominator without being targets. This is a plausible explanation, not a causal finding. A future study could test shared graph-generated factors under the same source split with independent human judgments. No further selection on these examples.

## Worked fictional trace

Mathematics, Programming and The MathWorks MATLAB yield pooling weights [.324465,.349143,.326392]. For “Design software applications.” the first skill and context coordinates .040139 and .221588 produce tanh(.261727)=.255910. Data Warehousing Specialists (15-1243.01) has task 16120, Tasks to DWAs.txt row 3089. Direct rows are Essential Skills 2230, Transferable Skills 5574 and Software Skills 8314. Relation weights [.11652,.12619,.04354,.04637,.06596,.14968,.20449,.24725] yield aggregate coordinate .165661. Multiplying by .255910 gives GCN coordinate .042394. Factor .136895 gives GMF coordinate .035033. The full dot products −.015918 and .086662 combine and standardize to (.070744+.000852)/.017960=3.98641. Direct 30.64055 and activity 7.73380 give **42.36076**.

Changing only the activity to electrical equipment design leaves skill encoding unchanged. At fixed indices the maximum absolute changes are .26937 student, .05871 attention, .12224 GCN and .16796 GMF. Bioengineers and Biomedical Engineers leads with 35.47652 and zero visible activity support. Three of 14 first results lack a visible requested path. Robotics and industrial design share one first occupation. The modeling and industrial design activities approximate AI and automation, without establishing equivalence. The [paired examples](tables.md) describe mechanisms only.

## Verification and reproduction

Use the existing local training, graph, retrieval and embeddings environment with SciPy (tested 1.18.1), public catalogue and overlay, local MiniLM, SK1 prefix and mapping, SK2 development files and SK3 frozen assets. No weights or query files are tracked. The [read-only verifier](../../../ml/sk5/verify.py) requires local SK5 artifacts. It reconstructs the projection, checks disjoint origins and skill sets, every withheld edge and checksum, restores all development scores and replays fictional traces without scoring final queries.

```sh
export HF_HUB_OFFLINE=1
.venv/bin/python -m ml.sk5.verify
.venv/bin/python -m ml.sk5.tables
```

For an authorized independent replication only, use a disposable checkout with the prerequisites above, an empty private/cc-sk5 directory and only protocol.md in docs/skill_model/sk5. Run modules ml.sk5.prepare, ml.sk5.train, ml.sk5.report, ml.sk5.verify and ml.sk5.tables in order. Results and private checkpoints use exclusive creation. Preserve the original records. Timings and file digests can vary across installations. This candidate has no application route. [Restore SK4](../restore.md) for demonstrations.
