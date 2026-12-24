# CC-SK3 · Evidence-aware skills ranking

**Historical SK3 release at 4bac9c8.** [CC-SK4](../sk4/README.md) retains this frozen implementation and adjusts the output only for reviewed context. Original results follow.

**Application decision.** The frozen gated model passed the [prospective criteria](protocol.md) and serves the single ordinary skills endpoint. On 164 constructed six-term profiles, the average fraction of inputs documented for a top-five suggestion rose from 55.37% to 78.33%. The paired 95% interval for the change was +20.93 to +25.26 percentage points. These measurements concern consistency with a public catalogue. There are no student relevance judgments in this study.

[All comparisons and training times](tables.md) · [Intervals, metrics and decisions](results.json) · [Data audit](audit.json) · [Checkpoint hashes and learning curves](lock.json) · [Eleven fictional profiles](cases.json) · [Numerical trace](trace.json) · [Résumé and roadmap checks](workflow.json)

## Data flow

```mermaid
flowchart TD
    A[Manual skills or locally reviewed PDF / DOCX] --> B[Confirm supported concepts and possession]
    C[Optional MiniLM name search] --> B
    B --> D[Unique canonical IDs plus recognized interests and activities]
    O[O*NET 31.0 occupational observations] --> P[SK1 graph contexts → Word2Vec → TransE]
    P --> S[Shared 32-dimensional skill pooling]
    D --> S
    S --> G[Relation attention and graph interaction]
    P --> G
    S --> M[GMF with 920 occupation factors]
    G --> L[Joint linear head and within-query standardization]
    M --> L
    O --> E[68,308 exact links and reported importance]
    D --> E
    E --> H[Seven normalized features and positive weights]
    S --> H
    H --> Z[Add gated evidence to neural score]
    L --> Z
    Z --> R[Stable ranking of all 920 codes → first eight]
    R --> U[Show source observations and compare reported skills]
    U --> W[Student-selected learning goals and resources]
    R --> V[Occupation-filtered Chroma retrieval → optional Gemini selection → validate citations]
```

[Endpoint and input handling](../../../backend/app/services/ranking/skills.py) require at least one supported positive skill or tool. An unconfirmed résumé mention, a conflict or an unknown is insufficient. The unchanged concept-review version refers to the same canonical mapping. No questionnaire, student ID, occupation title or LLM output enters ranking. RAG is downstream vector retrieval over attributable facts. Dashboard saves and explanation requests recompute the same strategy. Software observations describe examples, never mandatory proficiencies. The catalogue contains 1,016 occupations, of which the trained factors cover 920. No predicted edges are treated as facts.

## Mathematical model

The [SK1 backbone](../../../ml/skills/model.py) was jointly trained by origin cross-entropy. Its parameters remain fixed here. [Original training and representation details](../README.md) include Word2Vec, translation distances, positive exclusions and historical results. The evidence head is fitted subsequently. There was no end-to-end refit of the deployed neural branches.

Let X contain B sets of L canonical concept indices. For each student, ignore padding, take 32-dimensional entity vectors eᵢ from the frozen 9,644 × 32 matrix, compute aᵢ = softmaxᵢ(wᵀeᵢ) and p = tanh(W Σᵢ aᵢeᵢ + b). For job j and relation r the 920 × 6 × 64 buffer stores mean tail features and the mean of reverse-neighbor job averages. With affine maps F and U, use hⱼᵣ = F(tanh(mean tail + U(mean reverse))). Normalize exp(pᵀRᵣ) over the job's present relations to obtain πⱼᵣ. Then

- Gⱼ = p ⊙ (eⱼ + Σᵣ πⱼᵣ hⱼᵣ) is the student-conditioned graph interaction.
- Mⱼ = p ⊙ Qⱼ is GMF with a learned 920 × 32 table.
- sⱼ = w₆₄ᵀ[Gⱼ, Mⱼ] is the frozen compatibility logit. zⱼ = (sⱼ − mean(s)) / max(population SD(s), 10⁻⁶) across all 920 jobs.

[Evidence construction](../../../ml/sk3/data.py) uses the first verified source row per supported job–concept pair in the pinned graph, as does the displayed overlap list. [Scoring code](../../../ml/sk3/model.py) stores sparse links and expands a boolean 8,724 × 920 lookup and float importance matrix once. For input set I, n = |I|, xᵢⱼ indicates an exact observation, dⱼ is job degree, and uᵢ = 1 + ln(921/(1 + number of jobs linked to i)). The B × 920 × 7 evidence tensor contains, in order,

1. cⱼ = Σ xᵢⱼ / n
2. Σ uᵢ xᵢⱼ / Σ uᵢ
3. Σ xᵢⱼ / n restricted in the numerator to general skills
4. The analogous software term
5. The analogous interest and activity term
6. Σ observed unsuppressed IM values / (5n), limited to matched inputs with reported importance
7. cⱼ min(1, √(median degree / dⱼ)).

Unrated links add nothing to channel six. The model does not assign them an importance value. These features reward query coverage and discount large neighborhoods, without treating unreported student skills as deficiencies. Channels 3–5 sum to channel 1, so coefficients are correlated and cannot be interpreted as uniquely identified effects.

For feature vector fⱼ, the deployed score is **zⱼ + sigmoid(vᵀp + b) softplus(θ)ᵀfⱼ**. The additive control replaces the sigmoid with one. The gated head has 40 new parameters, seven raw coefficients and a 32→1 affine map. Its fitted positive coefficients are approximately (6.583, 7.824, 6.772, 6.528, 6.882, 0.067, 10.783). No match gives zero bonus. The gate was 0.9983–0.9999 across the fictional cases, effectively additive. Evidence often dominates. Removing GMF, GCN or evidence changed respectively 130, 158 or 163 of 164 full top-five orderings. For neural deletions we restandardized the remaining logits and kept the student gate. This verifies influence, without establishing that each branch improves relevance.

## Experimental design

Protocol 2e5068d preceded implementation. Freeze 6ae7a76 preceded scoring. The [builder](../../../ml/sk3/data.py) drew from the 46,779 retained CC-SK2 graph edges only. No prior evaluation queries were used. With seed 3301, codes were assigned 552/184/184 before sampling. Eligible codes contributed 3,025 fitting profiles from 509 origins, 165 validation profiles and 164 final profiles. Each has six distinct terms, at least three skills or tools and a separate omitted skill/tool. Full sets sharing five items were rejected. The two-term prefix tests incompleteness on the same origins. Short prefixes can recur. Codes are disjoint for head fitting and scoring. The frozen backbone and public adjacency already contain information about those jobs.

[Head fitting](../../../ml/sk3/fit.py) used cached frozen logits, p and f. Minimize logsumexp(scores) − score of the source occupation using Adam 0.05, 128 examples per batch, 30 epochs, seeds 42–44, θ initially zero. Select the earliest best average of full and short validation MRR, then the design with highest mean across seeds, then its best seed. Gated seed 42, epoch 30 won. Validation MRR was 0.71478 versus about 0.71473 additive, practically indistinguishable. All alternatives, including slightly better final full additive MRR, remain in the ledger.

[Evaluation](../../../ml/sk3/report.py) uses stable code order for ties. MRR averages 1/r, recall@5 averages 1[r≤5] and NDCG@5 averages 1[r≤5]/log₂(1+r). Support averages c over the first five, then queries. Omitted co-support measures how often those suggestions, excluding the origin and adjusting the denominator, also have the omitted fact. This proxy rewards common attributes. Neither it nor the source code is a human preference label. Percentile intervals use 2,000 paired origin draws, seed 3302, conditional on one split and fit. Coverage is the union of top-five codes divided by 920. Timing is median warm single-query scoring over 31 calls, excluding loading, normalization lookup and HTTP.

Visible controls reuse seed-44 SK1 fits, the frozen SK2 winner and public observations. Exact count and cosine between mean MiniLM concept-name vectors are separate controls. Shortlisting unions the 60 highest positive counts, 60 semantic and 60 neural scores, plus all jobs matching half the input with at least one term occurring in ≤92 jobs. It retained 95.73% of full origins at a mean size of 142.37 and 76.22% of short origins at 139.44. Neural reranking barely changed full MRR (0.12731 versus 0.12665). Scoring all 920 avoids that recall ceiling and preserves indirect possibilities.

### Results and limits

Task | Method | MRR | Recall@5 | NDCG@5 | Input support | Omitted co-support
---|---|---:|---:|---:|---:|---:
Visible six | SK1 | .12665 | .18902 | .11477 | .55366 | .47744
Visible six | Direct | .76650 | .81098 | .77269 | .78354 | .56463
Visible six | SK3 | .84747 | .89024 | .85096 | .78333 | .53140
Visible two | SK1 | .06514 | .09146 | .05394 | .56341 | .46585
Visible two | SK3 | .50098 | .56707 | .50532 | .78780 | .45762
Masked three | Matched joint | .00337 | 0 | 0 | .50087 | .29740
Masked three | Transferred SK3 | .00269 | 0 | 0 | .75671 | .33377

**Visible recovery is partly circular.** All six observations identify the source and remain available to matching. The MRR gain over SK1 has interval [0.66980, 0.77054]. Direct matching slightly exceeded SK3 on visible support and omitted co-support. Short omitted co-support declined against SK1. Visible top-five coverage rose from 37.50% to 52.93%, and SK3 took 0.799 ms for warm scoring. These are operational diagnostics. They cannot measure student success, career suitability or employment prospects.

**Masked stress test.** Three skill/tool links were removed for each of 159 validation and 154 final origins, leaving 45,840 observations before fitting new sorted skip-gram and TransE vectors. The full positive mask only vetoed noise in that representation fit. Matched backbones trained on the same 3,025 fitting examples, Adam .005, batch 128, ten epochs, seed 42 and earliest best six-term validation MRR. Some validation terms can overlap the removed links. The frozen deployment head transfers to the reduced graph and matched joint logits. It was originally calibrated using the full graph, including corpus frequencies and historical representations. This is a stress test of transfer, not a fully unseen-catalogue trial. Every masked origin necessarily has zero direct matches. Transferred SK3 lost MRR versus matched joint (paired interval −0.00087 to −0.00049). GCN alone led at .03938. Occupation-specific factors have no positive training queries for withheld jobs. The failure to recover missing edges is material. Use this model for exploration where verified observations are available.

## Demonstration

1. Follow [two-package restoration](../restore.md). Use the [fictional résumé lines](workflow.json), review all six recognized skills and open career matches. Repeat with manually confirmed Programming, Python, Django, PostgreSQL, Docker and Git. No academic answers are needed.
2. Show [the trace](trace.json). Bioinformatics Scientists (19-1029.01) has graph contribution 13.49551 and GMF 0.60876. Standardization gives 2.04561. Its seven features are (1, 1, 1/6, 5/6, 0, .10, .72375). Gate .99840 yields bonus 28.74011 and final score 30.78572. Show Docker in Software Skills.txt row 15763 and Programming in Transferable Skills.txt row 9924. All six matches are documented. This unexpected domain illustrates why coverage cannot guarantee intent.
3. Inspect the [other ten cases](tables.md#fictional-checks). Engineering top-five fact counts rose from 71 to 92 and all eleven from 223 to 269. Both mechanical and electrical ranked Fuel Cell Engineers first. The latter shared Science, Troubleshooting, LabVIEW and MATLAB, without ngspice. Mechanical Design and Circuit Design were excluded. Electronics ranked Robotics Engineers first. Facts can repeat across suggestions. No demonstration profile was used to select coefficients.
4. Inspect retrieved facts, then select Python and Complex Problem Solving in the plan. The offline workflow used a simulated provider transport with real local retrieval and citation checks. Unknown general skills remain unknown. No live provider result is claimed for SK3.

## Reproduction and rollback

Use the [prepared environment](../restore.md). The local runtime contains only mapping.json and joint.safetensors under private/cc-sk3 plus the verified catalogue. SHA-256 of the 4,238,920-byte checkpoint is 6fc832f8dac699baf13e49b2a3289cbece5cd427f528487d91af3ba47af9f90a. The [loader](../../../backend/app/services/ranking/skills.py) verifies checkpoint, mapping and generation and fails closed. For rollback restore the 5a7b955 source and its CC-SK1 asset ZIP in a separate clean folder. No automatic ranking fallback.

Regenerate tables with `python -m ml.sk3.tables`. For a full research replay use a disposable working copy with the original private SK1 mapping, checkpoints, training prefix, SK2 development graph, noise mask, selected checkpoint and cached MiniLM. Start without private/cc-sk3. Move the copies of audit.json, lock.json, results.json and cases.json from docs/skill_model/sk3 to a separate comparison directory first. These scripts create exclusive outputs. Run in order from the root with HF_HUB_OFFLINE=1.

```sh
python -m ml.sk3.data
python -m ml.sk3.fit
cp private/cc-sk1/masked/mapping.json private/cc-sk3/mapping.json
# Check frozen selection and split hashes before proceeding.
python -m ml.sk3.report
python -m ml.sk3.cases
python -m ml.sk3.cases --api
python -m evaluation.skills_audit
python -m evaluation.skill_trace
```

The final trace also needs the historical initial Word2Vec vectors and Chroma index. Use the actual prepared archive for verification. Timing, byte serialization and hardware may differ on replay. Research data and weights stay local. No SCIBS records or old test queries are needed.
