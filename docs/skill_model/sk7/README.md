# CC-SK7 · Fully inductive occupation scoring

**Retain CC-SK4.** Two shared generators scored all 138 strictly held-out occupations and three additional public codes without using fitted job roots. The joint model failed four research gates. Its strict MRR was .61840 versus .61961 for the GCN with evidence. This study measures occupational source recovery within one previously studied catalogue. It cannot establish student suitability.

[Prospective protocol](protocol.md) at 11f0895 · [Split and embedding audit](split.json) and [development lock](lock.json) at 0dea5fe · [All tables](tables.md) · [Confidence intervals and seed results](results.json) · [Numerical traces](walk.json)

![Strict retrieval and selection curves](study.svg)

## Dependency audit

Component | Earlier dependency | SK7 change
---|---|---
[SK5](../../../ml/sk5/model.py) | J=920, D=8724, stored job roots and indexed 920×32 factor table, dense job columns and full-panel standardization | Build arbitrary candidate tensors from verified attributes and a fixed concept vocabulary
[SK6](../../../ml/sk6/model.py) | Shared factor projection in B, residual table for supervised jobs in C, pretrained job roots still added by GCN, fixed evidence masks and job indices | C uses two independent shared maps, D alone adds supervised GMF corrections
[SK4 serving](../../../backend/app/services/ranking/skills.py) | Frozen catalogue generation, mapping and ordered 920-column output | Unchanged. Used only as a historical common-panel reference
[SK7](../../../ml/sk7/model.py) | Concept IDs and relation order remain fixed. Codes join source records, identify targets and break ties | C and shared have no job-indexed parameters. A/B explicitly require fitted roots. D looks up a residual only for supervised codes

SK5 and SK6 could evaluate jobs with known roots and no positive recommendation examples. SK6 could generate a factor alone outside that set. SK7 C scores an entirely new candidate from supported attributes without an optimizer or fitted occupation vector. Concept cold start remains unresolved. The demonstration checks deleted the fitted root tensor from the in-memory embedding dictionary before constructing the strict panel. The original file was preserved.

## Source and isolation

[Builder](../../../ml/sk7/data.py) · [O*NET 31.0 attribution and source definitions](../sk4/README.md#versioned-occupational-graph)

The original 31,045-node graph and 354,042 relationships remain unchanged. The historical [panel builder](../../../ml/skills/data.py) applied [scale and suppression filters](../../../backend/app/services/ranking/graph.py), excluded long and ambiguous labels, required 12 distinct concepts and at least one general skill or software link. Reconstructing that rule reproduced exactly 920 codes. Three additional jobs had only 11, 11 and 8 qualifying original concepts. The remaining 93 have no usable links under the new projection.

The experiment uses the old mapping for the sampling frame and generation check only. Python shuffle seed 7100 assigned 552 possible supervised jobs, 138 graph-visible, 92 strict development and 138 strict final. The 96 remaining occupations were outside all fitting. Train and graph-visible codes alone determine the 9,238-term vocabulary, frequency checks, representation contexts and corruption universe. Unique fitting labels up to 120 characters qualify. Terms with no valid negative job are excluded. Six ubiquitous terms included Mathematics. Only fitted concepts are accepted. The strict group contained 1,144 distinct terms unseen in graph training, development 643 and external one. Counts need not be disjoint. See split.json for missing links and coverage by SOC group.

The projection collapses all task-to-DWA paths into one occupation–activity pair per canonical key. It retains a representative source row. No reverse triples, raw tasks, titles, related jobs, family codes, student IDs or degrees enter either generator. Suppressed or irrelevant rows are excluded. Base observations use IM/5 for importance when present, OI or binary software presence otherwise. Knowledge uses positive (IM−1)/4. DWA is binary. The representation uses type means. Strength enters direct evidence. No inferred pair becomes a fact.

**Important source limitation.** The SK7 projection includes reported scale observations even at low importance. SK4's filtered graph requires IM ≥3 or OI ≥4. At least one general skill below IM 3 occurs in 1,661/2,188 training queries, 395/547 seen, 102/136 graph-visible and 97/136 strict evaluation queries. An observed rating is weak evidence of source identity. It does not establish a strong match. This makes the SK4 comparison asymmetric and limits the meaning of the high skill support values. No retrospective refiltering was performed.

One supported DWA was hidden per eligible job before fitting, leaving at least two fitting neighbors. All 690 fitting jobs lost a link. Strict and external observations are processed only for candidate construction and queries. Fitting uses 134,759 distinct typed edges across eight slots in order: career interest 0, specific interest 27,347, essential skill 6,147, transferable skill 17,075, work activity 28,000, software 21,492, knowledge 21,457 and DWA 13,241. The empty slot remains masked. Relation 0 had no positive training example and carries no learned message.

[Typed Word2Vec and TransE](../../../ml/sk5/prepare.py) use a 690-row corruption mask, including all fitting positives even if hidden. Unknown pairs are contrasts. No historical weights initialize SK7. Seed 5101, Adam .005, batch 2,048. Four skip-gram epochs optimize log sigmoid of the center dot typed context eⱼᵀ(eₜ+r) plus four negative log sigmoid terms with corrupted centers. Loss fell 1.89090→.54160. Eight translation epochs minimize max(0,1+d⁺−d⁻), d=‖eⱼ+r−eₜ‖₂ with normalized entities and one corrupted head. Loss fell .40009→.11147. Total 15.60 seconds. The original sampler now reads the actual mask height in place of the historical constant 920.

## Architecture and objective

```mermaid
flowchart TD
  S[Split occupation codes before fitting] --> F[690 fitting occupations only]
  S --> U[Strict and external attributes at inference only]
  F --> P[Collapse paths and withhold DWA links]
  P --> E[Typed skip-gram and TransE]
  E --> V[Shared concepts and relation initializers]
  V --> H[Eight typed neighbor means per candidate]
  U --> H
  V --> X[Confirmed skill and role-aware context encoder]
  H --> R[Shared root projection]
  H --> Q[Shared GMF projection]
  H --> M[Typed messages with presence masks]
  X --> M
  R --> G[Residual graph interaction]
  M --> G
  X --> G
  Q --> I[Elementwise GMF interaction]
  X --> I
  G --> Z[Concatenation and linear head]
  I --> Z
  Z --> N[Standardize within candidate set]
  H --> A[Observed links and strength features]
  N --> Y[Half neural score plus fixed evidence]
  A --> Y
  Y --> L[Training only on 547 supervised origins]
  Y --> T[Offline ranking on dynamic candidate sets]
```

For B queries, J candidates, 32 coordinates, L skill slots and Q context slots, the frozen concept matrix is 9,238×32. Confirmed manual and résumé skills share IDs. The adapter preserves canonical keys and skips unsupported text. Unconfirmed context is rejected. Preferences use the existing reviewed choice contract. Field, subject and knowledge use role 0, interest, activity, domain and goals use role 1. Training examples use knowledge and DWA respectively, so the role effect cannot be isolated from concept type. No degree implies proficiency.

1. Pool skill embeddings by masked αᵢ=softmax(wᵀxᵢ). Student p=tanh(WₛΣαᵢxᵢ + W꜀ meanₖ[cₖ⊙(1+ρ_role)]) is B×32. Padding contributes zero, including absent context.
2. Hⱼᵣ is the mean of supported neighbors of type r with zero for missing types. Flatten J×8×32 to J×256. Independent C projects eⱼ=WᵣₒₒₜHⱼ and qⱼ=Wfactor Hⱼ with distinct bias-free 32×256 maps. The shared alternative applies a 256→32 tanh bottleneck then two 32→32 maps. D adds a zero-initialized residual only to the 547 supervised factors with .01 mean squared row norm penalty. A learns supervised factors initialized from fitted roots, falling back to fitted roots on graph-visible jobs. B generates factors like SK6. Both A and B require fitted roots for GCN.
3. Trainable relation vectors start from TransE. βᵤⱼᵣ is proportional to exp((Wqpᵤ)ᵀrᵣ) over present types. Messages Mⱼᵣ=tanh(Wₘ(Hⱼᵣ+rᵣ)). Aggregate hᵤⱼ=eⱼ+ΣβᵤⱼᵣMⱼᵣ. The GCN interaction is pᵤ⊙hᵤⱼ. GMF is pᵤ⊙qⱼ. Efficient contractions avoid storing B×J×64 except for traces.
4. A two-slice linear head yields ℓ=wᵍᵀg+wᵐᵀm. Across the current candidates z=(ℓ−mean ℓ)/max(SD ℓ,10⁻⁶) using population SD. Score = .5z + φᵀ[6,8,7,7,7,.05,11,8]. These coefficients are fixed. [Evidence](../../../ml/sk3/model.py) includes overlap fraction, IDF share, general/software/other shares, normalized importance and degree-discounted overlap. The eighth term is weighted context alignment with role weights 1 and 2. IDF, degree discount and standardization depend on the candidate population. Reordering preserves scores to float32 tolerance, but adding candidates can change them. Scores are not probabilities.
5. [Training](../../../ml/sk7/train.py) minimizes mean logsumexp of scores minus the origin score, plus D's penalty when applicable. Neither standardization nor loss contains jobs without positive supervision. The gradient with respect to final logits is (softmax−one-hot)/B. It reaches both projection maps through standardization and the two interactions. Seed 7101 first-batch norms were .58810 root, .65144 factor, .28243 skill, .21968 context, .00179 relation query, .10737 message and .28796/.25000 head slices. The pretrained concept matrix is frozen.

## Experiment and findings

One globally distinct three-skill set plus knowledge and activity per eligible origin was reserved. Training sizes 2/4/5/6 and independent .30 context dropout yielded 2,188 constructed queries for 547 jobs. Other occupations compete as alternative origins. They have no validated unsuitability label. Seen combinations share source jobs, graph-visible jobs have embeddings but no training queries, and strict jobs were absent from both fits. Five potential supervised jobs lacked queries. Query eligibility requires supported skill and context channels and uniqueness. The strict development comparison used 90 queries over 782 candidates.

The 26 configurations used AdamW .005, decay .01, batches of 128, 12 epochs and seeds 7101–7103 except the two single-seed controls. The first launch stopped at a case-insensitive filename collision between gcn and GCN. Exclusive creation protected all existing files. After renaming the evidence checkpoint, deterministic replay verified all previously saved tensors exactly. The completed pass took 21.76 seconds summed across runs, excluding the interrupted pass. No additional configurations were selected. Mean development MRR C .72306, D .68687 and shared .71851 selected C. No fixed-root arm scored the strict development panel.

[Evaluation](../../../ml/sk7/report.py) averages per-origin metrics across seeds before paired percentile bootstrap with 2,000 origin resamples. Intervals condition on this split. For rank r with one known origin, RR=1/r, R@5=I(r≤5), P@5=R@5/5 and NDCG@5=R@5/log₂(1+r). Top-five alignment averages skill overlap or reviewed context support. Coverage is the fraction of candidates appearing in top fives. Stable sorted codes resolve ties. Different candidate populations must be interpreted separately.

Group | Queries | Candidates | C MRR | Evidence | GCN with evidence | B | C top-five coverage
---|---:|---:|---:|---:|---:|---:|---:
Seen | 547 | 690 | .70588 | .70465 | .70501 | .70921 | .96135
Graph-visible | 136 | 690 | .75686 | .73514 | .75481 | .75699 | .63382
Strict | 136 | 920 | .61840 | .59834 | .61961 | unsupported | .51268

C versus evidence on strict jobs gained .02006 [−.01162, .04997]. The lower limit missed zero. Versus GCN with evidence the change was −.00121 [−.00986, .00802]. On graph-visible jobs C minus B was −.00012 [−.01104, .01224]. Masked DWA-only retrieval removes every other known positive from competition. Strict C MRR .02011 trailed standalone GMF .06409 by .04398 [−.06281, −.02836]. These four gates failed. The remaining quantitative gates passed.

On 543 seen and 134 graph-visible common inputs the frozen SK4 skill scorer was evaluated with its original normalization then restricted to the same 690 candidates, with masked context matching. Common MRR was .43430 and .45096, respectively. C gained .26941 and .30227. This operational comparator has historical exposure and a narrower evidence definition. Its large differences cannot establish superior relevance. Strict comparisons exclude SK4 entirely.

The shuffled graph with intact evidence reached .62085 strict MRR in one seed. Removing GMF gave .61760, dropping GCN .61928, removing generated roots .61229 and removing all evidence .02284. Zeroing software messages and generator input gave .59875 while retaining software evidence. Removing knowledge or activity also removes that query channel and its explicit evidence. Those MRRs were .60858 and .21363. The ablations retain pretraining. Direct evidence SD was 10.014 versus .5 neural for seed 7101. Removing GMF changed 93 strict top-five orders on that seed. Changes establish participation, not synergy. Short and no-context MRR were .46669 and .23592. Strict SOC 29 had .671 over 14 origins and SOC 51 had .472 over 21. Other groups each had fewer than ten. MiniLM compares normalized means of query skill names to mean available base concept names. Direct adds skill fraction and context alignment.

C has 20,896 parameters. Three warm median latencies ranged .913–.924 ms over 31 calls per seed with the panel already built. Serialized data, representation file and a C checkpoint total 15,371,029 bytes. This disk footprint excludes runtime caches and MiniLM. The two dense float32 context and importance matrices alone take about 65 MiB at 923 jobs, plus a boolean presence matrix and other tensors. The prespecified file budget does not establish a resident-memory limit.

## Walkthrough and external coverage

The first three strict origins were a metalworking machine occupation, Bailiffs and Craft Artists, ranked 10, 1 and 7. For 51-4031.00 the verified inputs include Operation and Control (Transferable Skills row 38628), Time Management (38644), SAP (Software Skills 30207), Education and Training (Knowledge 50998) and cleaning work areas (Tasks to DWAs 20613). Its 186 retained observations generate eight means. Coordinate one gives p=tanh(−.085432+.127387)=.041930. Generated root −.114107 becomes −.056207 after propagation. Generated factor −.247104 gives GMF −.010361 and the graph interaction is −.002357. Head terms .047242+.082592 give .5×(.129834−.112541)/.024493=.353022. Adding direct 32.020432 and context 6.166667 yields **38.54012**. [Full traces](walk.json) include source rows, embeddings, messages, attention, latent products and ranks.

Of 1,016 jobs, 923 met the ≥12 distinct neighbors, ≥2 types and at least one skill, software, knowledge or DWA criterion. All had omitted concepts, zero additional rows were partially supported below threshold and 93 lacked usable observations. The 923-candidate computing probe scored Cardiologists, Dishwashers and Crematory Operators at ranks 915, 796 and 917. No external result entered a top five or changed the top-five order in the ten probes. No external relevance was measured. All five fictional context pairs changed the student vector, attention and both interactions while preserving the skill vector. Two first results lacked a matching visible activity. One healthcare query led to Energy Auditors. These are diagnostics, not evidence of suitability.

[Downstream checks](../../../ml/sk7/downstream.py) used existing catalogue endpoints, not a new recommendation route. Each of the six careers returned attributable overview, software and detailed-activity passages. Cardiologists and Crematory Operators had no general skill comparisons or matching reviewed learning resources for their 3 and 5 technical observations. Dishwashers and all three strict examples each had 14 covered objectives. Reviewed resource matches do not establish eligibility. No change to the corpus or inferred fact insertion was needed.

## Reproduction

With the existing local training, graph, retrieval and embeddings environment, pinned catalogue, SK1 mapping, SK4 overlay and local SK7 files, run from the repository root:

```sh
export HF_HUB_OFFLINE=1
.venv/bin/python -m ml.sk7.verify
.venv/bin/python -m ml.sk7.tables
.venv/bin/python -m ml.sk7.downstream
```

[Verifier](../../../ml/sk7/verify.py) reconstructs splits and projection, checks every digest, replays development results and demonstrations and compares single versus batched scores. Reversal changed scores by at most 3.82×10⁻⁶ with absolute and relative tolerance 10⁻⁵. No inference update occurs. For independent replication use a separate disposable checkout with only protocol.md in the SK7 documentation directory and no private/cc-sk7. Run ml.sk7.data, ml.sk7.train, ml.sk7.report and the checks above. Evaluation additionally needs local MiniLM and the historical SK4 assets for common-panel scores. Preserve all existing records. [SK4 restoration](../restore.md) remains the application path.
