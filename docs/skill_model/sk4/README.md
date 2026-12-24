# CC-SK4 · Reviewed context in occupational exploration

The ordinary endpoint returns one list over 920 known occupations. It retains the frozen joint CC-SK3 model and adds up to eight points for verified context. The new component matches public observations explicitly. No student preferences were learned and no degree is treated as evidence of a skill. Leaving context blank reproduces the established score exactly.

[Prospective protocol](protocol.md) · [Source inventory](graph.json) · [Diagnosis](diagnosis.json) · [Development lock](lock.json) · [Tables by method, discipline and paired task](tables.md) · [Intervals and numerical traces](results.json) · [Résumé and roadmap](resume.json) · [Context and citations](workflow.json)

## Diagnosis

The previous [SK3 model](../sk3/README.md) encoded supported positive general skills, workplace software and exact canonical interest and work activity matches. It ignored education, subjects, qualifications, project notes, goals, experience, location and proficiency. Identical recognized sets therefore yielded identical scores regardless of degree. The [diagnostic](../../../ml/sk4/diagnose.py) replayed the eleven previously published fictional cases without accessing old evaluation queries.

- Mechanical and electrical profiles shared Science and MATLAB. Mechanical Design and Circuit Design had been excluded. Despite different remaining inputs their pooled vectors had cosine 0.97359. Fuel Cell Engineers had five and four documented overlaps. Its direct terms were 30.656 and 23.214 against total scores 32.712 and 25.259 respectively.
- Bioinformatics Scientists shared all six software inputs. Its evidence term was 28.740 and standardized neural contribution 2.046. Across occupations, evidence SD was 4.43 against unit standardized neural SD. This is strong evidence dominance in this example. A high match does not identify the intended application domain.
- Centered spectral effective rank was 21.57 for 32-wide TransE roots and 6.95 for averaged relation-tail representations. Compression is plausible. Those matrices measure different stages and the comparison does not establish oversmoothing as the cause of the ranking.
- Additional public signatures distinguish many occupations. Across 920 codes, 909 have nonzero knowledge strength and 910 different rounded knowledge vectors occur including the zero vector. All 920 have task-linked activities with 917 distinct binary signatures. These counts measure distinguishability, not relevance.

## Versioned occupational graph

The [builder](../../../ml/sk4/build.py) checks the original importer manifest, catalogue generation and SHA-256 of the [O*NET 31.0 text archive](https://www.onetcenter.org/dl_files/database/db_31_0_text.zip). See [release archive](https://www.onetcenter.org/db_releases.html), [database license](https://www.onetcenter.org/database.html#license) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source credit goes to USDOL/ETA. O*NET® is its trademark. Career Compass selected rows, joined source identifiers, derived SOC prefixes and scaled observations. No agency endorsement is implied. The original US preparation data cannot establish Indian licensing or admission rules.

The initial six relation types, 10,050 nodes and 251,592 observations remain untouched. The overlay onet-context-v1 is scoped to the same pinned catalogue generation. The union contains **31,045 nodes and 354,042 relationships**.

Source and projection | Added nodes | Edges | Covered occupations
---|---:|---:|---:
Knowledge.txt, HAS_KNOWLEDGE | 33 | 30,030 | 910
Task Statements.txt, PERFORMS_TASK | 18,838 | 18,838 | 923
Tasks to DWAs.txt, MAPS_TO_DWA | 2,085 | 24,087 | 923
Education.txt, REPORTS_EDUCATION | 12 | 9,096 | 758
Job Zones.txt, IN_JOB_ZONE | 4 | 923 | 923
Related Occupations.txt, RELATED_TO | 0 | 18,460 | 923
Occupation Data.txt, SOC_PREFIX | 23 | 1,016 | 1,016

- Scales Reference.txt defines knowledge IM 1–5 and LV 0–7. Only IM is used. Suppressed rows are retained for auditing and excluded from matching and retrieval. A flag of n/a is distinct from Y. Of 60,060 knowledge rows, half are IM and 66 of those have a suppression recommendation. Activities link through task ID and code. The GWA–IWA–DWA reference contains 2,087 labels of which 2,085 are linked. Multiple paths to one activity count once per job. Task Ratings.txt is available but is not a source of invented task importance.
- RL in Education.txt reports category percentages on 0–100. Education Categories.txt supplies the labels. The application shows the largest positive published unsuppressed share when available. Job Zone Reference.txt contains four groups, including combined 1–2. Neither zone nor degree distribution affects scores. Training and Experience.txt contains 26,812 observations plus a separate category file. These distributions were audited and excluded from scoring to avoid inferring employment history or eligibility.
- Existing career and specific interests are retained. No standalone Work Values file occurs in this archive. Related occupations preserve direction, tier and index. SOC groups derive from the two-digit code prefix and are marked derived. Neither relation creates a student label.
- New entity IDs combine namespace, type and source ID. Each edge identity hashes the version, file and one-based row including header. File, row, source date where published, domain source where applicable and applicable scale, value, uncertainty, suppression and relevance fields are retained. Undated related and classification rows use release metadata without invented observation dates. Reference-label joins preserve the label row. Suppression is checked before use. [Overlay reader](../../../backend/app/services/context_graph.py) checks the digest before decoding a changed file.

The [local Neo4j importer](../../../ml/sk4/neo.py) reuses the generation and entity UID constraints and backing indexes. The isolated lab imported the same overlay twice. Both imports returned 20,995 new entities and 102,450 overlay edges. Verification compared all edge IDs, endpoints, types, source files and rows. The original Neo4j import is a prerequisite. Rehearse with `python -m scripts.neo4j_lab start`, `python -m ml.sk4.neo`, then `python -m scripts.neo4j_lab stop`. Never import the overlay into unrelated databases.

```cypher
MATCH (o:Occupation {occupation_id:'17-2071.00'})-[r:HAS_KNOWLEDGE]->(k:Knowledge)
WHERE r.recommend_suppress <> 'Y'
RETURN k.name, r.scale_id, r.value, r.source_file, r.source_row ORDER BY r.value DESC LIMIT 5
```

```cypher
MATCH (o:Occupation {occupation_id:'17-2071.00'})-[a:PERFORMS_TASK]->(t:Task)-[b:MAPS_TO_DWA]->(d:DWA)
RETURN t.name, d.name, a.source_row, b.source_row ORDER BY a.source_row LIMIT 5
```

One verified Electrical Engineers path joins task row 3231 to mapping row 4101 and the detailed activity “Design structures or facilities.” A task shared by several fields does not identify a unique career.

## Architecture and equations

```mermaid
flowchart TD
 A[Manual skills or locally parsed résumé] --> B[Student review and positive confirmation]
 B --> P[Skill attention and shared 32-vector]
 O[Verified O*NET v1 graph] --> W[Word2Vec and TransE]
 W --> P
 W --> G[Student-conditioned GCN]
 P --> G
 P --> M[GMF occupation interaction]
 G --> H[Concatenated linear head and within-query normalization]
 M --> H
 O --> E[Seven-channel gated SK3 evidence]
 B --> E
 P --> E
 H --> S[SK3 scores]
 E --> S
 F[Field, subjects, knowledge, interests, activities and goals] --> R[Optional local name or MiniLM search]
 R --> C[Explicit role and concept confirmation]
 K[Knowledge IM and occupation → task → DWA] --> C
 C --> D[Role-weighted source matches]
 K --> D
 D --> Z[Single bounded adjustment and stable ranking]
 S --> Z
 Z --> T[Source facts, comparisons and optional study goals]
 Z --> V[Occupation-filtered Chroma search and consent-gated Gemini]
 K --> V
 V --> Y[Validate selected quotes and citations locally]
```

[Input schema](../../../backend/app/schemas/profiles.py) and [review control](../../../frontend/src/components/ContextReview.tsx) keep up to 16 confirmed context entries apart from the skill set. The optional picker can copy the first field, subject, interest, activity or goal for editing. It uses canonical names, substring search and optional local 384-dimensional MiniLM cosine suggestions (threshold .35). No suggestion is applied automatically. Raw degree level, field, goals, subjects and résumé notes alone do not change scores. Existing exact interest and activity matches retain their SK3 behavior. Context choices require a positive confirmation and a matching key/name pair. Unknown or inconsistent pairs are excluded. Multiple distinct directions are averaged, without a hard exclusion. A different degree and desired direction can coexist. Unsupported terms carry no penalty. Reviewed knowledge is a self-report. Missing data never establishes a deficit.

[SK3 equations](../sk3/README.md#mathematical-model) and [numerical reproduction](trace.json) give the full frozen neural implementation. Word2Vec initialized 9,644 × 32 entity vectors and TransE used six 32-wide relations. Historical skip-gram loss fell 1.704→0.885, TransE margin loss 0.406→0.077. [Historical curves](../lock.json) and [SK3 head curves](../sk3/lock.json) are unchanged. SK4 has zero newly fitted parameters. There is no new training curve or expanded TransE vocabulary. The new facts have no supervision for intent, so they stay outside the learned tensors. Relearning embeddings would invalidate the old checkpoint and introduce additional experimental factors.

For skill embedding p, root eⱼ, attended neighbor aggregate aⱼ and trainable occupation factor Qⱼ, the frozen interactions are Gⱼ = p ⊙ (eⱼ + aⱼ) and Mⱼ = p ⊙ Qⱼ. The within-query standardized logit from [Gⱼ,Mⱼ] plus the gated positive seven-feature evidence term gives S₃ⱼ. This includes observed software, importance, rarity and degree adjustment. Inference scores all 920 supported occupations.

For a reviewed knowledge key i define hᵢⱼ = (IMᵢⱼ − 1)/4. A task key receives 1 if there is a verified two-edge path to the selected DWA. Missing, suppressed or irrelevant observations give zero support. For each active role r, average h over distinct keys assigned to that role. Combine these role averages using weights 0.5 for field or subject, 1 for reported knowledge and 2 for each desired domain, interest, activity, career goal and learning goal. Divide by the sum of active weights. These are explicit design assumptions. A lone field has the same maximum as a lone goal. The weights matter when roles coexist. A concept entered in different roles remains distinct.

**S₄ⱼ = S₃ⱼ + 8 Cⱼ**, where C is the weighted mean, zero for no context. The [adjustment](../../../backend/app/services/context_rank.py) is a vector of length 920. The [API](../../../backend/app/services/ranking/skills.py) adds it once, sorts stably and returns eight suggestions, actual context points and source references. Scores cannot be interpreted as probabilities. The shared student vector changes with skills. Context acts at the output only. No claim is made that graph attention or GMF learned career intent.

## Controlled comparison

The [protocol](protocol.md) was committed at c5362b7 before implementation. [Sampling](../../../ml/sk4/study.py) uses a new shuffle (4401), splits origins before selection and draws four retained SK2 graph skills/tools, one knowledge IM ≥3.5 and one DWA linked to at least three jobs. Duplicate four-term sets and infeasible origins were dropped. Development contained 399 profiles and evaluation 408. These are constructed occupational probes, not people. The training graph and frozen representations may already contain their skill facts. Neither previous test queries nor the SCIBS partition entered the study.

Caps 0, 4 and 8 produced development context support .38052, .60511 and .63942 on full queries and .25384, .70927 and .76926 with one skill. The chosen cap met the skill floor and maximized mean context support. Commit e5cb769 locked it before evaluation. The [scorer](../../../ml/sk4/report.py) credits a single recorded origin at rank r using precision = hit/5, recall = hit, NDCG = hit/log₂(1+r) and reciprocal rank = 1/r. Skill support averages the fraction of observed query matches at five, context support averages C at five. Paired percentile intervals resample origins 2,000 times with seed 4403. They exclude split and pretraining uncertainty.

| Four-skill measure | SK3 | SK4 | Paired 95% interval for change |
|---|---:|---:|---:|
| Context support | .39354 | .67836 | [.26213, .30640] |
| Skill support | .77010 | .76777 | [−.00380, −.00110] |
| MRR | .77386 | .93268 | [.13105, .18826] |
| Recall@5 | .84559 | .98529 | [.10539, .17402] |
| NDCG@5 | .78569 | .94467 | [.13061, .18821] |

Visible recovery is partly circular. The same source describes the query and candidate. Context support is explicitly optimized. The small decline in skill alignment is measurable and within the prespecified tolerance. One-skill context support rose from .25775 to .78926. Removing the entire DWA channel and excluding the origin from the first five suggestions gave a held-activity hit rate of .36029 for SK3 and .40931 with knowledge only. The change was +.04902 [.01225, .08578]. This masks a query channel, not the historical skill graph. No held activity was used to construct either order. The association between knowledge and tasks is still within the same catalogue.

[Detailed tables](tables.md) include per-SOC results and [machine-readable intervals](results.json). Full top-five code coverage rose from .76522 to .80543. For SOC 17 (30 origins) context support rose .39331→.64187 while skill support moved .69333→.69167. Mean MiniLM name cosine and direct skill overlap use the original skill channel. Enriched matching adds C to exact fraction. Context alone reached .90113 context support but .54030 skill support. The enriched baseline reached .87028 and .67966. The deployed method accepts lower context support to retain skill alignment. Permuting context rows reduced context support to .37835.

GCN and GMF rows isolate standardized frozen branch logits plus the same 8C. Neural uses the two branches together without SK3 evidence. Free and randomized use existing matched SK1 job-side controls plus 8C, with graph-pretrained query vectors retained. These controls cannot isolate the entire benefit of graph pretraining. With SK3 evidence retained, removing GMF changed 255 top-five orders and removing GCN changed 370. The warm median for 31 single queries was 0.794 ms for SK3 and 0.959 ms for SK4, excluding HTTP and semantic review. The frozen joint file remains 4,238,920 bytes. The compressed context graph occupies 1,923,458 bytes.

## Demonstration

Use [the package guide](../restore.md). Open the profile and report Programming, Python and SQL. Under review, choose Preferred activity, search for “Design software applications.” and explicitly confirm it. Switch only the activity to “Design healthcare-related software applications.” Review the source rows on the results. Across all five pairs the top-five lists differed and average support for each pair's own choices exceeded swapped support. The software/electrical and health software cases still produced first choices with zero task points. Bioinformatics Technicians led both of those zero-point cases. A changed list is no proof of suitability.

[Ten example traces](results.json) include the shared vector, attention, aggregate, interactions, source rows, context points and orders. In [one additional cross-field exercise](workflow.json), the profile retained a Mechanical Engineering field while explicitly choosing Computers and Electronics as study context and software design as desired activity. Blockchain Engineers had IM 4.53 (Knowledge.txt row 8268) and a task link at Tasks to DWAs.txt row 3532. C = (0.5 × .8825 + 2 × 1)/2.5 = .9765. The adjustment was 7.812, taking 32.17340 to 39.98540. No electrical skills, qualifications or degree restrictions were inferred.

The v3 Chroma index contains 30,782 verified passages in a separate directory. [Offline verification](../../../ml/sk4/verify.py) used real local retrieval and simulated provider transport. It checked consent refusal, matching quotes, occupation-specific detailed activity, knowledge and typical job-zone citations, unchanged rankings and a Python learning objective. Only public quotes, identifiers, categories and occupational title enter provider selection. Preparation statements are rendered locally. No live Gemini call was made. Reviewed study links in [Preparation](../../../frontend/src/components/Preparation.tsx) use MIT OCW syllabi for [mechanics](https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/pages/syllabus/), [circuits](https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/pages/syllabus/), [accounting](https://ocw.mit.edu/courses/15-501-introduction-to-financial-and-managerial-accounting-spring-2004/pages/syllabus/) and [Python](https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/pages/syllabus/). These are optional readings alongside the existing selected roadmap, never automatic gaps or mandatory steps.

## Reproduction

For runtime use the two verified packages. For research replication use a disposable copy with the original source ZIP, catalogue, SK2 development graph and mask, SK1 training prefix and controls, frozen SK3 and local MiniLM. Keep prior archives intact. Move only the disposable copies of sk4/lock.json and results.json aside and start with an empty private/cc-sk4. Run from the repository root with HF_HUB_OFFLINE=1.

```sh
python -m ml.sk4.build
python -m ml.sk4.diagnose
python -m ml.sk4.study
# Compare selection and hashes with the archived lock before the reserved comparison.
python -m ml.sk4.report
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
python -m ml.sk4.verify
python -m ml.sk4.tables
```

Selection and scoring have already been completed. No further tuning is justified on these probes. The next validation needs independent, consented relevance judgments, especially for adjacent professions, sparse inputs and cross-field intentions. For rollback restore the 4bac9c8 source and matching SK3 bundle. No automatic fallback to a different model occurs.
