# Profile-first guidance · v1 policy fixed before implementation

**Historical record.** For the current default, see [CC-SK1 training, inference and supervisor walkthrough](skill_model/README.md). Descriptions of primary ranking below refer to earlier versions.

This is a deterministic exploration policy. No SCIBS validation search, new labels or model fitting is authorized. The 70/30 split is a configurable design choice, not a measured optimum.

1. Use the student-confirmed profile only. Manual and reviewed résumé skills have the same weight. Require reported possession and an exact canonical skill (check any supplied ID against its label), or an unambiguous exact O*NET software example. Ambiguous, conflicting, absent and unknown reports earn no skill points. Only explicit absence can create a default learning need. No proficiency inference.
2. Use interests, preferred activities and studied subjects. Treat field of study as another subject, never as a credential. Education level, stage, qualifications, projects, certifications, goals, location and free-text résumé notes have no supported direct mapping and receive no points. Do not promote extracted text into a scored field automatically.
3. Reuse the semantic graph gates over the whole catalogue. Suppressed or irrelevant rows are excluded. Require interest OI ≥ 4 or importance IM ≥ 3. Score a path by match strength (exact 1, lexical 0.85, otherwise MiniLM cosine ≥ 0.55 for non-skills only) times OI/7 or IM/5, or 1 for an exact software observation. Keep up to five concept candidates per term and the strongest path per occupation per term. Reject terms reaching more than half the catalogue. Deduplicate equivalent terms within each axis and count each matched graph node once per job, preferring a confirmed skill over a subject. Profile points P are the sum of retained path contributions rounded to six decimals. Sort descending, then by O*NET code. Show the first eight across the 1,016-entry catalogue. No positive path means abstain and invite edits or browsing.
4. Without all 60 answers the browser sends no answers and uses profile order. With all answers initially show the intersection of **all** profile-supported codes and the 48 frozen codes, before any display limit. Preserve a separate wider view. No neural score outside the intersection. Empty intersection or unavailable weights leave the wider view accessible. Missing semantic resources block scoring with a setup message. Never impute a missing rating or fill a list with unsupported jobs.
5. Recompute descending midranks r for P and frozen expected interest independently on the identical N common candidates. Normalize to (N−r)/(N−1), using 1 for a singleton. Maximize 0.70 × normalized profile rank + 0.30 × normalized interest rank. Break ties by higher P then ascending code. Use equivalent integer weighted rank sums with doubled midranks to avoid floating tie artifacts. Return at most eight. The two ranking weights are separate from the fixed 50/50 interaction-vector average inside the neural model. No score is a probability.
6. Reconstruct membership for explanations and history. Cite only retrieved, verified occupational facts. No questionnaire contents go to Gemini or saved history. This policy requires a future independent relevance study.

## Data flow

```mermaid
flowchart TD
    F[Local PDF or DOCX] --> X[Extract proposals in memory]
    X --> C[Review and explicitly include]
    C --> V[Validate profile and canonical skill IDs]
    M[Manual profile] --> V
    V --> P[Exact skills plus semantic interest, activity and subject paths]
    O[Observed O*NET graph] --> P
    P --> W[Profile points across eligible catalogue codes]
    W --> D[Wider list by profile points]
    O --> T[Offline Word2Vec and TransE]
    T --> N[Two student-conditioned Sum layers]
    Q[Optional 60 answers] --> S[Six means and frozen scaling]
    S --> N
    S --> G[GMF with learned job factors]
    N --> J[Average interaction vectors and ordinal head]
    G --> J
    J --> I[Intersect with supported profile codes]
    W --> I
    I --> H[Re-rank both lists and combine positions]
    H --> R[Choose a career]
    D --> R
    R --> A[Retrieve MiniLM and ChromaDB passages]
    A --> B[Consented Gemini selection and local citation checks]
    R --> L[Compare skills and plan learning]
    V --> L
```

[Request contract](../backend/app/schemas/guidance.py) · [Ranking](../backend/app/services/ranking/guidance.py) · [Graph gates](../backend/app/services/ranking/graph.py) · [Frozen trace](methodology_audit.md#4-rehearsal-with-actual-parameters) · [Student interface](../frontend/src/pages/Guidance.tsx)

The online graph matcher reads the catalogue projection in memory. Neo4j remains an inspection mirror. MiniLM maps eligible text to graph concepts and independently supports passage retrieval with ChromaDB. The Word2Vec–TransE tensors belong to the frozen neural path. Neither inferred edges nor graph attention values become citations. The separate research view preserves the previous models including the unrelated legacy strategy named `combined`.

## Numerical walkthrough

Run `HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.guidance_check` from the prepared checkout with the original catalogue, graph index, evidence index, frozen weights and test dependencies. The command uses an in-memory fictional DOCX containing “Skills: Programming”, the interest “mathematics” and the archived Spatial thinker answers. Chrome also exercised the actual review controls. [Desktop capture](figures/hybrid-desktop.png) · [Mobile capture](figures/hybrid-mobile.png) show the equivalent manually reported skill.

The parser found an exact Programming suggestion. Leaving it unchecked left the response identical. Confirming it added a self-report with the canonical ID and unknown proficiency. The wider pool grew from 244 to 252 supported codes and the top result changed from Mathematicians to Physicists. Both common pools contained 24 codes. The application displays up to eight after ranking the full eligible set.

For Physicists (19-2012.00), the mathematics **interest** matches the Mathematics skill observation in Essential Skills.txt row 4190. This is interest evidence, without a claim of mathematics proficiency. The exact contribution is 4.50/5 = 0.90. Programming in Transferable Skills.txt row 10474 contributes another 3.75/5 = 0.75 after confirmation. Profile points become 1.65. Mathematicians retain 5/5 = 1.00 from Essential Skills.txt row 2590. Software Developers receive 0.85 × 5.07/7 = 0.615643 from Specific Interest Areas.txt row 8479 and 4/5 = 0.80 from Transferable Skills.txt row 5724.

| Common panel · fictional input | Profile points | Profile rank | Frozen rating / 5 | Interest rank | Index | Final rank |
|---|---:|---:|---:|---:|---:|---:|
| Before · Mathematicians | 1.00 | 1 | 3.090495 | 2 | 0.986957 | 1 |
| Before · Physicists | 0.90 | 3 | 2.388981 | 9 | 0.834783 | 2 |
| Before · Aerospace Engineers | 0.80 | 7 | 3.189918 | 1 | 0.817391 | 3 |
| After · Physicists | 1.65 | 1 | 2.388981 | 9 | 0.895652 | 1 |
| After · Mathematicians | 1.00 | 5 | 3.090495 | 2 | 0.865217 | 2 |
| After · Software Developers | 1.415643 | 3 | 2.322132 | 11 | 0.808696 | 3 |

For Physicists, 0.70 × (24−1)/23 + 0.30 × (24−9)/23 = 0.895652 after confirmation. The frozen rating stayed fixed. Mathematicians lost profile positions because other occupations gained points. Switching presets can change the neural ordering. Raw score distances are discarded by rank fusion. Equal positions share a midrank, so a component tied across all jobs cannot distinguish them.

## Interpretation and limits

These are behavioral checks. SCIBS measured academic self-concept and occupation interest, without résumé relevance judgments. Neither the profile order nor the hybrid order has an independent quality estimate. Higher match counts may favor longer profiles, broadness filtering can discard useful common skills, semantic links can be ambiguous, and a shared panel can exclude strong catalogue matches. An O*NET observation is not a hiring requirement. The manual skill field accepts unique exact software labels while the résumé review vocabulary is restricted to canonical skills.

For a future approved evaluation, freeze the policy, mappings, candidate manifests and a meaningful improvement threshold before collecting judgments. Use independent students, separately consented profile data and blinded graded labels including negatives. Compare profile, neural and hybrid orders on identical common candidates. Separately evaluate catalogue matching against lexical and graph baselines, reporting abstention and coverage alongside NDCG@5, recall and paired student-level intervals. Report excluded occupations and participants without overlap. Never infer relevance from bookmarks, self-reports alone or a prior SCIBS test result.
