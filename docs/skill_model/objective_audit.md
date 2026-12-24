# CC-SK1 objective audit · 24 December 2026

Starting revision c5eb32e. This is an implementation review. “Complete” means the specified behavior ran on the prepared Mac. It does not mean the project is frozen or independently validated. The [model chapter](README.md) remains the authority for training equations, split construction, correction history and interpretation of the 460 public test queries.

## Objective ledger

| Objective | Status | Source and direct check |
|---|---|---|
| Résumé profiling | Complete within the documented scope | [Upload](../../backend/app/routes/resumes.py) and [parser](../../backend/app/services/resume_parser.py). The same fictional PDF and DOCX yielded the same proposals. Consent, confirmation, contact filtering, negation and isolation remain separate from storage. No OCR or general narrative understanding. |
| Manual skill and interest entry | Complete | [Form](../../frontend/src/pages/ProfilePage.tsx) and [feature gate](../../backend/app/services/ranking/skills.py). Manual entries reproduced all eight résumé scores. Only confirmed supported skills and exact supported interest/activity names enter the encoder. |
| Technical extraction and semantic normalization | Complete for assisted review, partial vocabulary recall | [Aliases and prose](../../backend/app/services/software.py), [local search](../../backend/app/services/concept_review.py), [review](../../frontend/src/components/ConceptReview.tsx). Checked Java ambiguity, negated input, MATLAB alias and Python paraphrase. Selected suggestions require another possession decision. |
| O*NET and Neo4j | Complete | [Projection](../../backend/app/services/graph_service.py) and [integrity verifier](../../evaluation/verify.py). Rebuilt the in-memory graph and verified the isolated local Neo4j lab against source, then stopped it. 10,050 entities and 251,592 relationships. Neo4j is optional for inference. |
| Word2Vec and TransE | Complete as frozen preprocessing | [Code](../../ml/skills/study.py) and [lock](lock.json). Inspected training-only neighbor documents, 32-dimensional negative-sampling skip-gram initialization and L1 margin training with positive rejection. Checked saved rows in the numerical trace. No new fitting or independent replication of the training trajectory. |
| Shared encoder | Complete | [Model](../../ml/skills/model.py). Pool only valid, deduplicated concept rows, then project to 32 coordinates. Compared internal values in eight different scoring cases. |
| Student-conditioned GCN | Complete | Reverse means and 920 × 6 × 64 fixed buffers reconstructed exactly from training triples. Relation attention and resulting aggregates change across the examples. |
| Skills-driven GMF | Complete | The same student vector multiplies 920 learned job factors. No questionnaire features. |
| Joint training and fusion | Complete | Explicit 64-coordinate concatenation agrees with the optimized readout to absolute and relative tolerances of 1e−5. A backward pass on the top logit reached both branches without an optimizer or a data label. |
| Compatibility ranking | Complete for 920 known codes | [HTTP route](../../backend/app/routes/recommendations.py). Verified exact top-eight order and unrounded scores in Chrome. All 1,016 occupations remain browsable. Missing, ambiguous, unsupported or conflicting sole inputs abstain. |
| RAG and Gemini | Complete for contextual explanations | [Retrieval](../../backend/app/services/retrieval.py), [validation](../../backend/app/services/explanations.py). Verified all 16,579 passages and the primary route with offline and live provider checks. No neural attribution or rank changes. |
| General and technical comparison | Complete | [Comparison](../../backend/app/services/gap_service.py). Rated IM rows and unrated software rows have separate schemas. Compared absence, uncertainty, conflicting reports, provenance, stale IDs and unknowns. The same panel is used on results and details. |
| Personalized roadmap | Complete workflow, partial resource coverage | [Planner](../../backend/app/services/learning_plan.py) and [resources](../../data/resources/reviewed.json). One mixed plan, no implicit software priority. Direct checks passed for 21/21 public pages. Coverage is 14 general skills and five tools. No verified resource for most tools. |
| Experimental evaluation and reproducibility | Partial | Audited split and all 15 corrected checkpoints. The source-recovery evaluation is exploratory, including the disclosed corrected repeat. Fresh real-student relevance judgments, independent suitability validation and a representative résumé benchmark are unavailable. |

## Demonstration from a fictional adult profile

Use [the fixture and runner](../../evaluation/skills_audit.py), [observed output](cases.json) and the [full floating-point trace](trace.json) together. The two fixtures yield the **same canonical input**, the first through project, experience and certification prose and the second through a skills list. The résumé begins with Programming. A project mentions Python, Django and PostgreSQL. Experience contributes Docker, a certification line contributes Git, and negated Excel is ignored. Confirm the six proposed names individually. All carry résumé provenance and unknown proficiency. Neither the example text nor real documents are training data.

```mermaid
flowchart LR
  A[PDF or DOCX] --> B[Transient candidates with line numbers]
  B --> C[Student review]
  D[Manual entry] --> C
  D --> E[Optional MiniLM label search]
  E --> C
  C --> F[Confirmed canonical set]
  F --> G[CC-SK1 shared encoder]
  G --> H[Typed graph interaction]
  G --> I[Occupation factor interaction]
  H --> J[One concatenated linear readout]
  I --> J
  J --> K[Top eight fixed ranks]
  K --> L[Occupation-specific Chroma passages]
  L --> M[Optional Gemini selection and local validation]
  K --> N[Source comparison]
  F --> N
  N --> O[Rated general skills]
  N --> P[Unrated software examples]
  O --> Q[One roadmap and progress workflow]
  P -->|Student chooses| Q
```

The input order after lookup is Programming, Docker, Git, PostgreSQL, Python, Django. Pooling starts .190566 and .164118. The first latent coordinate .090105 times the first graph coordinate 1.235409 gives .111317. The same latent coordinate times the learned factor −.269071 gives −.024245. For occupation 15-1221.00 the software attention weight is .903166. The two readout terms give 15.222246 − .524719 = **14.697527**. An attention value is neither a probability of success nor a causal explanation.

[Checkpoint check](../../evaluation/cc_sk1_integrity.py) differentiates that score in memory. Gradient norms were .64272 for the pool gate, 3.62460 for student projection, 2.01867 for relations, 3.46903 and 3.42908 for graph transforms, 2.22753 for the factor table and 7.13266 for the head. These check connectivity. They are different from training-loss gradients in the lock.

The API rechecked membership and selected attributable occupational evidence. One authorized fictional-adult call to gemini-3.1-flash-lite returned HTTP 200 with validated Programming and Docker citations (IDs beginning e95f1b78 and 1ab7f072). The Docker reference is Software Skills.txt row 6699. No key, document, raw answers, predictions or participant data was transmitted in the prompt. This used the owner's existing Free Tier confirmation and [provider pricing](https://ai.google.dev/gemini-api/docs/pricing). Billing administration was not independently inspected. No automatic live check runs in the test suite. Without a provider the same call returns 503, and without consent 403. Before and after ordering matched exactly.

The selected career lists all five reported tools, separately from one reported general skill and 34 unknown general skills. No missing skill was inferred. Choosing Python and Complex Problem Solving generated a shared plan containing MIT's introductory Python course, its computational thinking course and the Python tutorial. These are voluntary goals. The technical choice has no IM score. Hours remain unknown where unspecified.

## Behavior audit

The table uses the first returned occupation only. [All eight positions, excluded terms and changes from the software case](cases.json) are retained. Every other scoring case changed the shared vector, graph aggregate, attention and both interaction tensors. No profile was selected to optimize these results.

| Fictional input domain | Accepted concepts | First occupation | Logit |
|---|---:|---|---:|
| Software | 6 | Computer and Information Research Scientists | 14.6975 |
| Data science | 6 | Data Scientists | 13.8633 |
| Mechanical | 5 | Chemical Engineers | 11.7005 |
| Electrical | 5 | Biochemists and Biophysicists | 11.8329 |
| Commerce | 6 | Accountants and Auditors | 8.3451 |
| Healthcare | 6 | Dermatologists | 9.3409 |
| Creative | 4 | Special Effects Artists and Animators | 11.9097 |
| Writing alone | 1 | Clinical Data Managers | 9.9563 |

Mechanical Design and Circuit Design were unsupported exact skill terms. Fine Arts and Design were also excluded as entered. The electrical example is particularly weak. General healthcare skills do not establish qualifications for dermatology. The Writing example illustrates how a short input can give a very specific result without sufficient evidence. Java alone, an unsupported label, an empty profile and contradictory SQL declarations each produced no ranking. The UI warns about fewer than six concepts. Six is the experimental query size, not a proven reliability threshold. Scores order jobs within a query. These scenarios cannot measure recommendation accuracy.

## Rehearsal

See [asset restoration](restore.md). On a prepared lab machine run the following from the source root with the Python environment active.

```sh
python -m evaluation.cc_sk1_integrity
HF_HUB_OFFLINE=1 python -m evaluation.skills_audit
HF_HUB_OFFLINE=1 python -m evaluation.skill_trace
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
python -m pytest -rs
ruff check .
ruff format --check .
npm --prefix frontend run build
```

The integrity check requires all training artifacts and the trace needs the initial vectors. The skills audit needs only the runtime bundle, dev and résumé dependencies. It writes the fictional cases file. The offline explanation trace also needs the evidence index. Run the optional Neo4j lab verification only on the isolated configured instance. The [browser runner](../../frontend/tests/local.sh) uses a disposable database. The new browser scenario checks local semantic lookup, confirmation, the eight exact score attributes, responsive widths, reported software and a combined roadmap. Historical suites require their original private assets. Repeating a live request requires separate permission, provider availability and a current no-charge configuration.
