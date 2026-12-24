# CC-SK1 · Skills-driven joint occupational retrieval

[SK8 graded supervision](sk8/README.md) extends SK7 in offline experiments. The active ranking remains [SK4](sk4/README.md).

**Historical SK1 record.** For the current endpoint, equations, demo and package use [CC-SK4](sk4/README.md). The original commands and trace below apply at revision 5a7b955.

**Subsequent optimization.** [CC-SK2 methodology, equations and decision](sk2/README.md) records an exploratory replacement study. CC-SK1 remained deployed at that milestone. The retrained reference uses a different graph from the historical scores below.

[Objective audit and execution record](objective_audit.md) · [Diverse fictional profiles](cases.json) · [Restoration instructions](restore.md). The frozen method below is unchanged. The current live verification and mixed roadmap are in the audit. The original numerical reproduction below remains an offline test.

**Historical methodology and dissertation results.** Can a model recover a known occupation from a partial set of its recorded attributes when those links are hidden? The answer is sometimes. The joint model recovers the recorded origin in its first five choices about 6% of the time. We do not know whether students find the suggestions relevant.

## Data flow

```mermaid
flowchart TD
  A[O*NET 31.0 verified import] --> B[Public typed graph]
  B --> C[Screen and split observations]
  C --> D[Training concept sequences and triples]
  C --> V[Disjoint six-link queries for selection and evaluation]
  D --> W[Skip-gram then TransE]
  D --> X[Training queries with known origin]
  W --> T[Fixed entity vectors and two-hop means]
  X --> S[Masked attention pool and shared encoder]
  F[Manual claims or locally reviewed PDF / DOCX] --> K[Confirmed canonical set]
  K --> S
  S --> G[Student-conditioned typed graph interaction]
  S --> M[GMF occupation interaction]
  T --> G
  T --> S
  G --> H[Concatenate 64 coordinates]
  M --> H
  H --> L[Shared linear head over 920 codes]
  L --> P[Cross entropy on training origins]
  P -. gradients .-> S
  P -. gradients .-> G
  P -. gradients .-> M
  V --> Z[Offline rank metrics only]
  L --> Z
  L --> R[Serve top eight]
  R --> E[Independent source checks and Chroma retrieval]
  B --> E
  E --> U[Optional consented Gemini selection and citation validation]
  R --> Y[Skill evidence and student-chosen roadmap]
```

### Unit of supervision

Use [the licensed public import](../occupation_import.md) and [attribution](../reuse.md). Data derived from O*NET 31.0, U.S. Department of Labor, Employment and Training Administration, CC BY 4.0. Changes include filtering, grouping, masking and embedding. The 1,016 occupations, 10,050 nodes and 251,592 observations in the full graph remain available. Neo4j is an optional mirror. [GraphIndex](../../backend/app/services/ranking/graph.py) filters suppression and relevance flags, keeps IM ≥ 3 for skills and activities and OI ≥ 4 for interests, and treats software examples as observations without a rating.

[Split builder](../../ml/skills/data.py) excludes nonunique normalized labels, names longer than 120 characters and jobs lacking twelve distinct concepts or a skill/software edge. Each retained pair has an occupation code, relation, concept UID, source file and row. Job and concept order is deterministic. [Audit](audit.json) counts 920 known codes and 8,724 concepts (35 skills, 8,601 software examples, 47 interests and 41 activities). The projection has 62,788 training pairs across six relations and 5,520 reserved pairs. No inferred edge is a public fact.

[Protocol](protocol.md), committed at c94fef0, sets the split, budgets, selection rule and uncertainty method. The split uses support counts to keep each withheld concept represented at least twice in training. Validation and test each contain one six-concept query for 460 different origins. All codes have remaining training edges. Three draws per code, rejecting any five-of-six overlap across all accepted queries, produce 2,753 training examples from 919 origins. One code lacks an accepted training query. This is a **transductive** benchmark, not an occupation or student cold-start test. Each query contains only sorted concept indices. Source metadata, targets, titles and order are never features. Shared attributes across jobs are intentional. Cross-split checks prevent reuse of the same target edge and near-identical query IDs, but cannot rule out semantic paraphrases.

### Representation learning

[Training code](../../ml/skills/study.py) reuses [skip-gram and distance](../../ml/joint/translation.py). For each job use its remaining neighbor names in UID order. Each concept name also forms a document. Skip-gram uses radius two, five noise words sampled by count to the power 0.75, Adam 0.01 and 869,834 positive context pairs per epoch. Normalize the mean of learned input vectors for each document. This is an artificial context order. It captures co-occurrence, not natural-language syntax.

TransE starts from these 9,644 × 32 vectors and six random relation vectors. Minimize mean max(0, 1 + d(j,r,i) − d(j′,r,i)) where d = ‖eⱼ + r − eᵢ‖₁. Renormalize entity rows after each update. The head sampler rejects every known pair in the projected universe, including masked positives, regardless of relation. This is the only use of their membership during representation fitting. The rejection mask constrains the noise distribution and is never a scoring input. Unknown pairs are contrasts only. No SCIBS data, pretrained historical graph features, student feedback or real résumés enter training.

### Joint model

[Forward pass](../../ml/skills/model.py). Batch size B, padded sequence length L (six for training), width 32, J = 920. Map each index to its frozen entity row offset by J. For X of shape B × L × 32, pool with a = softmax(Xw) over valid entries, masking padding to negative infinity. Compute p = tanh(Wₚ Σᵢ aᵢXᵢ + bₚ) of shape B × 32. Deduplicate before pooling. The API requires at least one positive skill or software match. Exact O*NET interests and preferred activities can supplement it. Generic prose, subjects, proficiency and credentials are excluded. Nonpositive or conflicting declarations block a concept. Scoring variable lengths is technically supported but only six-item sets were evaluated.

1. Reverse graph hop. For concept i compute uᵢ, the mean TransE job vector over training jobs linked to it. For each job and relation take means cⱼᵣ of concept vectors and bⱼᵣ of uᵢ over its entire retained neighborhood. The fixed buffer is J × 6 × 64. This includes the root in reverse means. There is no sampled fanout.
2. Learn typed messages hⱼᵣ = W₂ tanh(cⱼᵣ + W₁ bⱼᵣ + b₁) + b₂. Mask absent groups to zero. With R initialized from TransE, A = softmax(p Rᵀ) has shape B × 6. Normalize again per job using αⱼᵣ = Aᵣ Mⱼᵣ / Σₛ Aₛ Mⱼₛ for presence M. Then gⱼ = eⱼ + Σᵣ αⱼᵣ hⱼᵣ. This is relation-aware graph convolution with attention over typed means. It differs from a conventional symmetrically normalized adjacency GCN.
3. Graph interaction p ⊙ gⱼ and GMF interaction p ⊙ qⱼ each have shape B × J × 32. Q is a learned 920 × 32 factor table. The fixed known-job setting allows a distinct factor per code. This cannot score a new ID. The [historical inductive study](../cold_start/README.md) answers a different question and offers no directly comparable result here.
4. Concatenate to B × J × 64 and apply one bias-free linear head. The optimized kernel distributes this dot product across both halves and moves the sum over relations outside the coordinate dot product. Explicit reconstruction is tested. There are 32,896 trainable scalars (32 gate, 1,056 projection, 192 relations, 2,112 message layers, 29,440 factors, 64 readout). The two halves are jointly trained. There is no questionnaire, ordinal threshold, manually weighted blend or independent rank averaging.
5. Minimize mean logsumexp(s) − sᵧ over source codes. The logit derivative is softmax(s) minus the one-hot origin, divided by batch size. Other occupations compete for origin identity, without negative student labels. Both branches update p. The graph branch also updates R and message layers, while GMF updates Q. Frozen inputs receive no gradient. For joint seed 44 the first batch gradient norms were 0.006020 for the student matrix, 0.0000494 for R, 0.001997 for W₂, 0.004263 for Q and 0.011192 for the head. The common forward bias largely cancels under softmax. Do not interpret gradient presence as evidence of graph superiority.

**Relation to KGIMCS.** [Xu and Gao](https://doi.org/10.1007/s44163-026-00996-9) motivated word initialization, translation learning, student–relation interactions, graph aggregation and GMF. Our [earlier comparison](../methodology/joint/translation/results.md) studied sampled Sum and weighted fusion for SCIBS interest prediction. Here the supervision, masked set encoder, two-hop mean projection, normalized relation gating, concatenated interactions and categorical origin objective are Career Compass adaptations. This does not reproduce the paper's data or results.

## Results

![Training loss, validation and test comparison](comparison.svg)

Exploratory test, 460 queries, 920 candidates each. Values average seeds 42–44 after selection by earliest maximum validation MRR. P@5 counts only the single recorded origin and is bounded by 0.2. R@5 equals hit rate. NDCG@5 discounts that hit by log₂(rank+1). MRR averages reciprocal origin rank. Coverage is distinct top-five codes divided by 920. Time is one warm scoring batch divided by query count in milliseconds on the local CPU with one Torch thread. It excludes loading, mapping, sorting and HTTP. Python set loops and vectorized kernels differ, so these times are not service latency estimates.

| Method | P@5 | R@5 | NDCG@5 | MRR | Coverage | ms/query |
|---|---:|---:|---:|---:|---:|---:|
| Equal scores, code ties | .00087 | .00435 | .00178 | .00702 | .00543 | .00008 |
| Lexical shared tokens | 0 | 0 | 0 | .00228 | .45652 | .31241 |
| Direct shared links | 0 | 0 | 0 | .00122 | .45652 | .13654 |
| MiniLM mean cosine | .00261 | .01304 | .00669 | .01078 | .76413 | .00147 |
| GCN | .01290 | .06449 | .03868 | .05452 | .45580 | .00226 |
| GMF | .01029 | .05145 | .03030 | .04408 | .69239 | .00228 |
| Joint | .01217 | .06087 | .03696 | .05105 | .54203 | .00236 |
| No job graph | .01072 | .05362 | .03296 | .04680 | .74819 | .00236 |
| Permuted job graph | .01043 | .05217 | .02816 | .04091 | .65435 | .00234 |

[Per-seed scores, intervals and timings](results.json) · [Training losses, validation MRR, gradients, SHA-256 and epochs](lock.json). The selected joint-44 checkpoint at epoch 7 achieved validation MRR .05174 and exploratory test MRR .05477 with 29/460 top-five hits. Joint test MRR by seed was .05062, .04775, .05477. GCN led on average. The better retrieval scores relative to exact overlap are partly structural because masking removes every direct match to the origin. This design disadvantages literal methods and differs from live use where direct links may exist. A highly plausible alternate career receives no credit.

The no-job-graph control uses fixed normalized random job vectors and random message inputs with all six slots active. The randomized control permutes job roots, means and masks together. Both retain the TransE student vocabulary and relation initialization, so neither isolates all effects of graph pretraining. GCN and GMF score only the indicated branch. Unused parameters in their common container carry no predictive capacity.

Paired bootstrap over origins after seed averaging, 2,000 draws, seed 918. Joint MRR 95% interval [.04026, .06259]. Joint minus GCN [−.01247, .00515], minus GMF [−.00333, .01741], minus no-job-graph [−.00783, .01589], minus permuted [.00018, .02064]. The last interval barely excludes zero without multiplicity adjustment. These are conditional on this split, correlated public observations and fitted seeds. They do not establish reliable graph benefit.

**Correction disclosure.** The first implementation let absent relation groups contribute bias in the optimized numerator. Its [invalid runs](invalid/lock.json) and [invalid scores](invalid/results.json) remain for audit only. After seeing those scores we corrected the mask, added a sparse equivalence test, repeated the same design and committed the corrected validation lock at ec2d72d before rescoring. No search or changes to budgets, splits or selection rule. The partition has been scored twice and cannot be described as untouched independent evidence. Neither run used the sealed SCIBS partition.

## Supervisor demonstration

Run the [fictional trace](../../evaluation/skill_trace.py). [Full precision values and citations](trace.json) include the initial skip-gram vectors, TransE rows, UIDs, graph buffers, six messages, both products and two complete returned rankings.

1. Confirm Programming, Python, PostgreSQL, Git, Django and Docker from a fictional Computer Science PDF or DOCX. Excel is negated. Canonical order is Programming, Docker, Git, PostgreSQL, Python, Django. Pool weights are .19057, .16412, .16854, .12345, .16172, .19159. Manual entry in reverse order produces the same response.
2. For Computer and Information Research Scientists (15-1221.00), p starts (.090105, −.705319, .028416). Attention over career interest, specific interest, essential skill, transferable skill, activity and software is (.01488, .07209, .00137, .00619, .00231, .90317). The aggregate starts (1.235409, 2.947127, −1.570457). Its first interaction is .111317. The first GMF factor is −.269071 and product −.024245.
3. The two readout terms 15.222246 and −.524719 give a raw logit of 14.697527. Data Scientists follows at 14.555701. With Writing alone, Clinical Data Managers leads at 9.956266. This surprising result illustrates uncertainty for short inputs. Maximum absolute changes in the student, graph aggregate and GMF product were 1.0711, 1.0965 and 1.0423.
4. Recompute the top eight locally before explanation. Chroma retrieves a source passage including Docker. The offline SDK transport selects it. The backend validates the quote, ID, focus and occupation, then verifies unchanged rank by recomputation in the trace. No live provider call took place. Software carries no general skill importance rating. The comparison reports one claimed skill and 34 unknowns. An explicit practice choice for Complex Problem Solving produces a roadmap including Introduction to Computer Science and Programming in Python.

## Reproduction and operation

Use the [root setup](../../README.md#installation), Torch 2.10.0, matching verified O*NET generation, pinned MiniLM and training extras. Run from the repository root in a clean environment. Do not change retrieval dates or replace working bundles. Matching hashes are required, including the generation metadata. Numerical libraries on another machine may produce a different digest. Investigate mismatches before any new freeze.

```sh
# Fresh matching installation only. Files are created exclusively.
python -m ml.skills.data
python -m ml.skills.study
HF_HUB_OFFLINE=1 python -m ml.skills.report
python -m ml.skills.figures

# Prepared installation. No fitting or test scoring.
python -m scripts.ingest_evidence
HF_HUB_OFFLINE=1 python -m scripts.build_evidence_index
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
HF_HUB_OFFLINE=1 python -m evaluation.skill_trace
python -m scripts.start
```

The previous primary endpoint accepts a StudentProfile directly at POST /recommendations/skills. Runtime needs only private/cc-sk1/masked/mapping.json and joint-44.safetensors in that directory plus the catalogue and Torch/safetensors. The mapping hash and checkpoint digest are checked before cached decoding. A missing or incompatible bundle returns 503. A missing skill returns no matches. The source-only submission excludes weights and generated files. The trace also needs initial.safetensors. Evidence rebuilds can be skipped when v2 already verifies. Research comparisons, account saves and explanations preserve separate consent boundaries. Fresh student judgments, stronger semantic controls, robust short-query evaluation and independent validation are future work.
