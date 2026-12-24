# Skills-driven occupational exploration with a shared GCN–GMF encoder

**Reading order.** Begin with [the deployed method](#deployed-methodology-and-interpretation) and [the specification](primary_methodology.md). The [earlier profile and SCIBS chapters](#historical-profile-and-scibs-studies) retain their original task definitions. The 48-job ordinal comparison is separate from the current 920-job ranker.

## Direction and preparation as separate signals

[Prospective study CC-SK9](skill_model/sk9/README.md) held the learned backbone fixed and replaced overlapping evidence fractions with a bounded preparation term. Each of 848 source occupations provided a desired activity and a second hidden activity. After removing the source, alternative occupations sharing the second activity were the retrieval target. The five origin-grouped folds used previously examined public information. No fresh student labels were available.

NDCG@5 rose from .1689 to .2317 (paired difference .0627, 95% interval .0502 to .0758). Yet mean preparation overlap fell .1870 against a permitted loss of .04. Major families per five fell by .6792 despite related-occupation reranking. Different students may value those trade-offs differently. The fixed acceptance rule retained SK4. [Ablations and subgroups](skill_model/sk9/tables.md) distinguish aggregate catalogue exposure from variety within one list.

## Reliability and interpretation of SK4

Across 20 designed cases, a second implementation reconstructed 18,400 frozen scores to within 0.00001. The evidence gate ranged from .997342 to .999961. In the agriculture example the three preparation terms aligned with Bioinformatics Technicians while none of the first ten occupations supported the selected crop activity. These observations motivate independent judgments of occupational relevance. They do not justify fitting to the examples. See [case records and limitations](skill_model/behavior.md). The external explanation service can fail independently of ranking. [Verification](verification.md) records successful offline checks and the unsuccessful live attempts.

## Deployed methodology and interpretation

The [methodology chapter](primary_methodology.md) defines the deployed system and maps each KGIMCS equation to code. The main study adapts occupational retrieval to students who may lack an interaction history. It uses self-reported, confirmed preparation to construct a shared latent representation. A relation-conditioned graph interaction and a job-specific multiplicative interaction share one projection. A separately trained gate scales direct evidence. Confirmed knowledge and activity choices then adjust the ranking. US preparation guidance remains separate.

For Blockchain Engineers, the [fictional numerical example](skill_model/primary_trace.json) gives 2.10343 standardized neural units, 30.06997 gated evidence units and 7.812 context units. Both branches have nonzero gradients but direct evidence dominates this score. On 408 constructed SK4 probes, source MRR rose from .77386 to .93268 after adding visible context. This identifies a useful source-matching effect within the catalogue. Assessing outcomes for real students requires independent judgments. Subsequent extension results below describe separate experiments.

## Graded alternatives and masked activity recovery

A unique source code is a poor definition of the only relevant occupation. We constructed partial preparation profiles with separate optional knowledge and task preferences. Among 2,369 proposed fitting queries in the first fold, 2,116 admitted at least one other occupation under the graded proxy. We therefore assigned gains to multiple occupations and sampled conservative lower-support comparisons. The joint network generated both occupation vectors from eight typed relation means, shared a student encoder and minimized the mean of listwise cross-entropy and a relevance-weighted pairwise loss.

We reserved activity identifiers globally before fitting three occupation folds. For 904 eligible unseen origins, we removed the source from ranking and graded other occupations by shared reserved activity counts capped at three. CC-SK8 reached NDCG@5 .25446 versus .28298 for matched SK7, a paired difference of −.02852 with a conditional 95% interval [−.03599, −.02091]. Direct overlap plus context reached .36587. High visible proxy agreement (.96377) did not transfer to the hidden task. Pair-only reached .28906 in a single-seed diagnostic. Replacing the occupation inputs with random vectors gave .25331 while retaining real evidence. These findings provide no basis for a production switch or a claim of better guidance for students. CC-SK4 remains operational.

See the [research supplement](skill_model/sk8/README.md) and [full comparisons](skill_model/sk8/tables.md). These exploratory catalogue measurements are separate from the historical SCIBS interest experiments.

## Experimental extension · Fully inductive occupation representations

The [CC-SK7 experiment](skill_model/sk7/README.md) asked whether both neural branches can score occupations whose identities and incident links were absent from training. We fitted typed skip-gram and TransE on 690 occupations. Two distinct trainable linear maps projected eight 32-dimensional neighbor means into a GCN root and GMF factor. Student-conditioned messages update the root. Both branches interact with the same role-aware student representation before concatenation and fixed occupational evidence weighting. Training used 2,188 constructed examples over 547 positive occupations. The fit excluded both strict development and final occupations.

The selected model could score all 138 strict final occupations. Among 136 eligible source queries over 920 candidates, MRR reached .61840 (95% origin interval .55440–.68659). Its paired difference from evidence alone was +.02006 [−.01162, .04997] and from GCN with evidence was −.00121 [−.00986, .00802]. Filtered activity retrieval trailed standalone GMF. The [tables](skill_model/sk7/tables.md) distinguish these findings from graph-visible retrieval over 690 candidates. The projection included low-importance observations, so recovering their source is an imperfect surrogate for student relevance.

The implementation extends computational coverage to three additional catalogue occupations. Two lack reviewed resources for their available technical objectives. No independent quality estimate exists for these occupations. We retained the existing SK4 application and its original evidence boundaries.

## Experimental extension · Graph-generated occupation factors

In the earlier SK5 experiment, 383 of 920 occupations appeared only as competitors in the training objective. Their mean factor norm was .884 compared with 1.028 among occupations with positive examples. Group differences in exposure and graph degree limit causal interpretation. The [SK6 study](skill_model/sk6/README.md) tested whether a shared linear transformation of eight typed neighborhood means would transfer to occupations without positive source queries.

We removed 849 additional activity links before refitting the graph representations. We restricted both neural standardization and the cross-entropy denominator to 509 supervised occupations. We used 1,967 public source queries for training, 127 separate occupations for model selection and 213 for the final cold comparison. An additional 509 reserved queries tested new skill combinations for supervised occupations. The full evaluation panel contained 920 occupations. All were graph-visible. The evidence coefficients were fixed throughout.

On cold occupations the shared GMF model reached .4044 mean reciprocal rank against .0849 for ID factors, a paired gain of .3195 (95% interval .2756 to .3658). Seen performance declined by .0887. In the selected joint model, cold MRR was .8950 against .8955 for the ID-based joint reference (difference −.00042, interval −.01482 to .01500). The gain over GCN with evidence was .00412 (−.00359 to .01227). The [complete comparisons](skill_model/sk6/tables.md) also show a .02058 loss in masked activity MRR on supervised origins. We therefore retained SK4. The source recovery experiment demonstrates transfer in one branch. Its constructed queries provide no independent assessment of student suitability.

## Experimental extension · Learned student context

We tested whether changing the shared latent representation improves occupational source recovery beyond explicit context matching. The [technical supplement](skill_model/sk5/README.md) derives the typed skip-gram and TransE projection, student-conditioned graph aggregation, GMF, training gradients and residual evidence equations. In a connected projection of 11,762 nodes and 94,405 edges we removed 368 task-linked activity pairs before fitting. We trained on 3,066 constructed queries, selected on 135 development origins and compared on 206 additional visible origins. The protocol described fixed evidence coefficients. The implementation learned global coefficients, a qualification on the comparison.

Both neural paths changed with confirmed context. Against the fixed operational SK4 reference on these same queries, MRR fell from .90598 to .85189 (paired change −.05409, 95% interval −.08077 to −.02827). Removing GMF increased the candidate's MRR to .9014. The [comparison](skill_model/sk5/tables.md) supports retaining SK4. These catalogue-derived results cannot establish student suitability. The earlier 408-origin experiment below has different queries and masking.

## Definitive method · Context-aware occupational exploration

Career Compass investigates whether explicit context can distinguish occupational directions for students with similar skills. The [methodology chapter](skill_model/sk4/README.md) presents the graph construction, frozen neural equations, selection protocol, comparison design, limitations and worked numerical example. The graph adds 20,995 nodes and 102,450 relationships with source-row provenance. We selected a bounded output adjustment over confirmed knowledge and detailed work activities. The original 920-code neural model remains unchanged. Educational preparation supplies guidance and never eligibility constraints.

Across 408 constructed evaluation origins, mean top-five context support improved from .39354 to .67836 (paired 95% change interval [.26213, .30640]). Skill support decreased by .00233 (interval [−.00380, −.00110]). The single-origin MRR increase from .77386 to .93268 reflects partly circular visible retrieval. In the withheld activity diagnostic excluding the originating occupation, hit rate rose by .04902 (interval [.01225, .08578]). These results support deployment for source-backed exploration within the stated protocol. Independent human relevance and employment outcomes remain unmeasured. The [full ablations and per-discipline tables](skill_model/sk4/tables.md) include partial profiles and negative findings. Previous experiments follow in their original context.

## Earlier SK3 application and evidence-aware retrieval

Career Compass asks whether a student's confirmed skills can support transparent occupational exploration without prior employment or a questionnaire. The [CC-SK3 methodology chapter](skill_model/sk3/README.md) specifies the graph projection, equations, evaluation design, uncertainty, limitations and reproducibility. The proposed adaptation adds a positive, student-gated function of seven observed evidence features to the within-query standardized output of the jointly trained graph and factor model. We froze that backbone and fitted the incremental head separately on 3,025 public occupational examples.

On 164 final six-term examples, mean top-five evidence support increased from .55366 to .78333, paired 95% change interval [.20934, .25265]. Visible MRR increased from .12665 to .84747. The reference occupation supplied the visible terms, making origin recovery partly circular. Direct matching achieved .78354 support and better omitted-attribute co-support. The gate nearly saturated on eleven fictional examples. In a separate 154-origin stress test, removing input links before representation fitting reduced transferred-model MRR to .00269 versus .00337 for the matched neural control. The model meets the practical adoption criteria for documented evidence coverage. The experiment provides no validation of occupational suitability or reliable missing-link inference. Future studies should collect permissioned independent relevance labels and examine incomplete catalogues.

The [training ledger](skill_model/sk3/tables.md), [worked example](skill_model/sk3/README.md#demonstration) and [verified application workflow](skill_model/sk3/workflow.json) document the deployed model. Earlier chapters below explain the choice of backbone and preserve their original evaluation contexts.

## Controlled optimization supplement

The [CC-SK2 study](skill_model/sk2/README.md) tests whether disjoint training attributes and a typed, rarity-weighted residual encoder improve occupational origin retrieval. We reserved separate graph, training-query, validation and evaluation observations from the earlier training pool. We retrained the reference because the deployed model had already seen the new evaluation links. The analysis uses the same catalogue and offers exploratory evidence only.

Across 457 masked queries and three seeds, mean reciprocal rank increased from 0.04741 to 0.05491, recall at five from 0.05398 to 0.06637 and NDCG at five from 0.03391 to 0.04127. The paired MRR gain interval [−0.00237, 0.01749] includes zero. GCN alone reached 0.06427. SOC groups 19 and 47 regressed beyond the specified limit. These results supported retaining CC-SK1 at that stage. The [comparison tables](skill_model/sk2/tables.md) separate visible-edge retrieval from the masked task and report computational cost. Historical figures below use a different split.

## Historical SK1 experiment

Career Compass investigates whether occupational attributes can guide exploration without requiring prior employment or an academic questionnaire. The application maps explicitly confirmed skills to O*NET concepts, uses a shared neural encoder to personalize typed graph aggregation and latent factor interactions, and ranks 920 known occupations. It checks occupational facts after ranking and offers a separate comparison of declared preparation and learning objectives.

The [methods and results chapter](skill_model/README.md) supplies the complete data flow, formulation, experiment, uncertainty analysis, figures and numerical example. The weak target is the source of a partial public occupational profile. Under a prespecified observation split, the jointly trained model achieved mean reciprocal rank .05105 (95% query bootstrap .04026–.06259) and recall at five .06087. Standalone GCN achieved .05452 and .06449 respectively. The paired MRR difference against the control lacking occupation neighborhoods includes zero. A corrected rerun after a masking defect makes this exploratory evidence. Independent student relevance and employment outcomes remain unmeasured.

## Historical SK1 verification and scope

The [objective audit and diagram](skill_model/objective_audit.md) trace the trained architecture through local PDF and DOCX extraction, explicit confirmation, both neural branches, occupational citations and a mixed learning plan. Optional semantic retrieval operates on supported names before confirmation. Source evidence retrieval takes place after ranking. Tools are documented workplace examples with no assumed importance score. The service keeps missing information distinct from reported absence.

Fictional examples serve as functional counterexamples as well as demonstrations. A five-concept electrical profile ranked Biochemists and Biophysicists first. Writing alone ranked Clinical Data Managers first. Neither result establishes suitability. A coverage-aware user interface and evidence checks mitigate interpretation risk, but cannot validate ranking quality. The study requires future independent relevance annotations and separate evaluation of short and ambiguous queries.

## Historical profile and SCIBS studies

The remainder records earlier architectures, literature and experimental results in their original context. References below to ordinary guidance or the final model describe those milestones only. The original SCIBS test and later development studies do not evaluate CC-SK1.

[Historical weighted-model report and diagram](methodology_audit.md) · [Numerical walkthrough](methodology_audit.md#4-rehearsal-with-actual-parameters) · [Full comparison](methodology/joint/translation/results.md)

### Earlier abstract

Career Compass ranks occupations from student-confirmed profile evidence, with an optional academic interest component. The system matches canonical skills and study-related text to observed O*NET relationships. Complete academic answers enable a second order on shared candidates. Word2Vec initializes TransE for the neural component. Two student-conditioned Sum layers and learned GMF factors interact with the same student vector. Their equal-weight vector average feeds an ordinal head trained with ordinal and pairwise losses. The new profile and hybrid policies have no independent relevance estimates.

The weighted model averaged 0.63629 NDCG@10 on 43 reused development students. A matched one-hop MiniLM reference reached 0.64423. The final integration prioritizes methodological alignment with KGIMCS. It establishes neither superior ranking nor career suitability. The 44-person held-out study evaluated earlier models only. Reconstructing the graph corruption stream found 3,896 of 3,954 withheld public test links among sampled negatives. Filtered recovery estimates must be interpreted under this exposure policy.

## 1. Problem and objectives

An undergraduate may know which subjects they enjoy yet lack the vocabulary to describe an occupation. Requiring a completed résumé would exclude students at precisely this stage. A second difficulty is distinguishing an unfamiliar skill from a reported weakness. A ranking alone gives little guidance on either issue.

The engineering objectives were to support incomplete profiles across disciplines, connect each suggestion to a source, preserve uncertainty, offer actionable learning steps and make persistence optional. The research objectives were to compare ordinal interest prediction against simple numerical baselines for unseen students, isolate the effect of graph propagation and check whether a fusion model improves the chosen ranking objective. Career suitability, hiring outcomes and the educational effect of a roadmap were outside the measured outcomes.

## 2. Literature and design rationale

| Primary source | Relevant idea and adaptation |
|---|---|
| [Xu and Gao, A knowledge graph-integrated recommendation method for college student career planning](https://link.springer.com/article/10.1007/s44163-026-00996-9) | The motivating KGIMCS study combines graph convolution and factorization. Our experiment uses a different population, supervision and fusion interface. A numerical head-to-head comparison would confound those differences. |
| [Kipf and Welling, Semi-Supervised Classification with Graph Convolutional Networks](https://arxiv.org/abs/1609.02907) | Normalized neighborhood aggregation motivates the occupation encoder. Holding trainable dimensions fixed while removing neighbor propagation tests whether edges help. |
| [He et al., Neural Collaborative Filtering](https://arxiv.org/abs/1708.05031) | Learned interactions motivate the GMF branch. A feature projection replaces a student lookup so the model can score a new respondent without a rating history. |
| [Reimers and Gurevych, Sentence-BERT](https://arxiv.org/abs/1908.10084) | Sentence-level embeddings make similarity search practical. The implementation uses a [pinned MiniLM encoder](semantic_graph_recommendations.md) and retains the original graph observation for inspection. Similarity alone cannot verify a skill. |
| [Lewis et al., Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401) | Retrieving external evidence motivates the explanation boundary. Here the generator selects constrained extracts and the application renders verified claims. We do not train a joint retriever-generator. |
| [Signorella and Liben, Perceptions of Skills Needed for STEM Jobs](https://www.mdpi.com/2079-3200/12/7/63) | The SCIBS responses provide ordinal interest outcomes. The separate job-skill-rating sample describes perceived demands. Its respondents cannot be joined to students by row. |

These approaches address different tasks. A citation can establish that an occupation has a recorded attribute. It cannot establish that the student would enjoy it. Accordingly, the system separates source verification, ranking evaluation and self-reported interest prediction.

## 3. Data and ethical boundaries

The [O*NET 31.0 import](occupation_import.md) verifies the source checksum, validates nine tables and records versioned provenance. The full graph has 10,050 entities and 251,592 relationships. Its 1,016 occupations belong to a US taxonomy. The historical conventional GCN projection contains 1,142 nodes and 39,540 undirected edges after excluding software and collapsing repeated endpoints. It contains no student nodes.

The [SCIBS release audit](../evaluation/scibs_results.md) found 292 unique IDs and 23,876 observed ratings out of 23,944 possible ratings on 82 jobs. There were five missing composite values. The lowest rating accounted for 13,549 responses. This concentration makes prediction of occupation averages an important control. Forty-eight unique provisional occupation mappings were retained. Exclusions may change the difficulty of the task.

Before splitting, preprocessing retained the lowest numeric ID for each exact combination of the six academic predictors and 48 mapped outcomes. This collapsed one repeated vector. The grouping therefore depends on observed labels even though no outcome enters the student feature vector. This prevents identical modeled examples crossing partitions but could merge distinct people. Seeded ID ordering assigned 204 training, 43 validation and 44 test representatives. There were 9,763, 2,056 and 2,109 observed ratings respectively in the retained panel. The original study used the owner's [exploratory authorization confirmation](../evaluation/acquisition.md). Independent mapping review and formal documentary verification remain outstanding. Dashboard feedback, profiles, uploaded documents and fictional simulations supplied no training labels.

## 4. Proposed system and implementation

### Proposed joint representation model

Follow the [executed diagram](methodology_audit.md#1-executed-architecture). The frozen graph has 573 sampled entity rows of width 32 and five relation vectors. For each of two layers, the student vector $p$ scores eight signed relation vectors by inner product. Softmax weights their adjacent states. Add the resulting average to the current node state and apply a learned affine sigmoid. The first layer updates 137 nodes and the second updates 48 occupation roots. Interactions with root $h_j$ and job factor $q_j$ share one learned readout.

$$s_j=w^\top[(p\odot h_j+p\odot q_j)/2]+b+b_j,\qquad \hat y_j=1+\sum_{k=1}^4\sigma(s_j-c_k).$$

The 4,308 trainable parameters are optimized through the combined objective. Training keeps the TransE entity table fixed. Inference uses seed 42 and frozen relation, projection, factor and threshold parameters. The [independent arithmetic](../evaluation/verify_translation.py) checks both graph stages and all 48 predictions. The following sections retain the earlier comparisons for attribution.

### Historical one-hop MiniLM comparison

![Historical one-hop comparator](methodology/joint/joint.svg)

The [implementation](../ml/joint/model.py) projects each standardized six-domain vector with six missingness flags to $p=W_s x+b_s$ of width 32. From 251,592 public observations we retain 39,540 non-software edges in five families. The 48-job intersection selects 2,082 edges. For each job j and real incident edge e, take the frozen 384-dimensional concept vector $E_e$, learned relation vector $t_{r_e}$ and value $v_e$ (interest divided by 7 or importance divided by 5). Compute

$$m_e=UE_e+t_{r_e}+v_e a,\quad \alpha_{je}=\frac{\exp(p^\top m_e/\sqrt{32})}{\sum_{d\in N(j)}\exp(p^\top m_d/\sqrt{32})},\quad h_j=\sum_{e\in N(j)}\alpha_{je}m_e.$$

The message array is 48 × 66 × 32. Mask padding before softmax. For learned job factor $q_j$, the scalar score is

$$s_j=w^\top [p\odot h_j\,\Vert\,p\odot q_j]+b+b_j.$$

A single 64-input head learns both blocks. Center the cumulative sums of three softplus gaps with an initial zero to obtain four ordered thresholds. Decode the cumulative probabilities as in Section 4.3 below. Use either observed ordinal loss alone or the equal-weight average of ordinal and strict-pair ranking losses. Gradient paths through the product and attention meet the GMF gradient at the student projection. The semantic projector, relation vectors, value scale and job factors learn together. Source observations and MiniLM vectors stay fixed. The model contains 14,548 trainable scalars. The [technical report](methodology/joint/README.md) gives the full derivation, controlled interventions, backpropagation and worked example.

### Application context

![Earlier application processes and trust boundaries](figures/01-stack.svg)

React holds unsaved input in tab memory. FastAPI validates structured input. A bounded subprocess parses text PDFs and DOCX files. A student reviews proposed fields, resolves ambiguous canonical skills and decides what to merge. A résumé-derived declaration remains self-reported. The comparison service distinguishes reported possession, explicit absence and unknown status. Only sufficiently important explicitly absent skills become default learning objectives.

The public catalogue loads lazily. A generation identifier binds ranking, evidence and plan requests to consistent data. Reviewed learning resources are matched to canonical goals. The planner orders prerequisites, counts shared material once, respects known fee constraints and uses time preferences as soft criteria. It exposes missing coverage. An optional SQLite repository stores owner-scoped profiles and snapshots after consent. Composite foreign keys bind progress and feedback to the same owner's item. The [figure register](figures/README.md) contains UML sequences, schema definitions and workflows.

The [system audit](system_audit.md) traces the top fictional result to 384-dimensional MiniLM queries against 10,908 Chroma records. This retrieval stage is distinct from the 32-dimensional graph used for prediction. For Aerospace Engineers, source line 2846 supports Writing at importance 4.00. With a reported absence, the planner selected the reviewed writing resource. Without that declaration the student’s skill remains unknown. No retrieval, résumé item or account history changes the predicted rating.

### 4.1 Research comparison scoring

For student $u$, occupation $j$ and distinct term $t$, let $b(t,j)$ be the best eligible lexical match. Its value is 4 for a title, 3 for a description, 2 for a relationship name and 0 when unsupported. Let $I_u$ denote interests and preferred activities and $P_u$ denote subjects and reported skills.

$$A_{uj}=\sum_{t\in I_u} b(t,j),\qquad P_{uj}=\sum_{t\in P_u} b(t,j).$$

The service sorts by descending alignment and then preparation, resolving ties by title and code. Suppressed observations are excluded. A lexical preview needs five supported base occupations and discriminating input. Without sufficient evidence the student can revise the profile or browse.

Graph matching replaces the lexical contribution with the strongest eligible path weight. For a matched concept $c$, the contribution is $m(t,c)r_{jc}/R_c$, with $R_c=7$ for occupational interest and $5$ for importance. Exact software examples use unit observation weight. Exact and token matches have strengths 1 and 0.85. Semantic mode also permits cosine similarity of at least 0.55 for eligible text fields. Skills require confirmed exact mapping. The thresholds are engineering choices. See the [full policy](semantic_graph_recommendations.md#ranking-and-explanations).

### 4.2 Retrieval and explanation

A consented request triggers fresh ranking and membership checks. The server retrieves local evidence for the occupation and intersects source references with positive matches. For a learned ranking, these matches come from a separate semantic comparison. When none qualify, the server may offer one exactly retrieved occupation description as context. Without supported evidence it abstains. Gemini receives the public occupation title and at most twelve candidate extracts with their categories and citation identifiers. It receives no questionnaire answers, ratings or ranks. A citation supports the occupational fact and cannot explain a hidden neural factor. Each selected reason must match its reference, category and exact quotation. The server rejects an inconsistent selection, constructs the final text locally and keeps the original ranking available on failure. A supported extract may still be irrelevant to a student's intent. Independent human judgments are required to evaluate usefulness and clarity.

### 4.3 Historical comparators and common ordinal formulation

Let $x_u$ contain academic predictors and $y_{uj}\in\{1,2,3,4,5\}$ an observed rating. Standardize each input with training mean and population standard deviation, replacing missing standardized values with zero and appending missingness flags. The original six composites yield 12 inputs. The combined representation yields 132 from 60 keyed items plus six means. Training-only checks matched all 1,219 observed composites. The source already reverses negative items. The demonstration instead collects raw agreement and keys positions 4 and 7 once via $8-a$. Its newly authored prompts have no psychometric equivalence claim.

The occupation mean uses observed training ratings per job. Ridge minimizes the following objective independently per occupation, leaving the intercept unpenalized and clipping predictions to the rating range.

$$\min_{b_j,w_j}\sum_{u:(u,j)\in\Omega_{train}}(y_{uj}-b_j-x_u^T w_j)^2+\lambda\lVert w_j\rVert_2^2.$$

For graph adjacency $A$, add self-loops and normalize using the corresponding degree matrix $D$.

$$S=D^{-1/2}(A+I)D^{-1/2}.$$

The centered development GCN starts with $H_1=SXW_1+b_1$ and computes $H_2=H_1+S\,\mathrm{Dropout}(\mathrm{ReLU}(H_1))W_2+b_2$. The node matrix $X$ combines 384 concept coordinates and four type flags. Occupations initially have zero semantic coordinates. For the 48 occupations, subtract the panel mean of the resulting vectors and add trainable occupation factors. The conventional graph-free control substitutes $I$ for $S$. At inference the identical occupation inputs then give identical outputs before centering, so only the learned factors distinguish job vectors. Independent dropout can still distinguish rows during training. Parameter counts match even though effective capacity differs. The GMF branch uses learned occupation factors directly.

For a projected student vector $p_u$ and job vector $q_j$, let $s_{uj}=w^T(p_u\odot q_j)+b+b_j$. The original models omit the per-job bias. Four ordered thresholds $c_k$ define the cumulative probabilities.

$$P(y_{uj}>k)=\sigma(s_{uj}-c_k),\qquad \hat y_{uj}=1+\sum_{k=1}^{4}P(y_{uj}>k).$$

Ordinal loss averages binary cross-entropy for the four exceedance events over observed pairs. For observed strict preferences $T=\{(u,j,l):y_{uj}>y_{ul}\}$, ranking loss is

$$L_{pair}=|T|^{-1}\sum_{(u,j,l)\in T}\log(1+\exp(s_{ul}-s_{uj})).$$

The selected centered GCN uses equal ordinal and pairwise loss weights. Selected GMF uses ordinal loss. Legacy score fusion interpolates corresponding logits or expected ratings with GCN coefficient $\alpha$ and GMF coefficient $1-\alpha$. At $\alpha=0$ fusion is exactly GMF.

### 4.4 Profile relevance and optional rank fusion

A reviewed résumé claim and a manual possession declaration use the same skill rule. Subjects and field of study convey exposure. Qualification strings, certificates and project descriptions remain unscored. MiniLM can relate a non-skill term to a concept. Skills require exact resolution. For eligible distinct observations $e$ of occupation $j$, sum $P_j=\sum_e m_e w_e$, where $m_e$ is match strength and $w_e$ is IM/5, OI/7 or one for exact software evidence. The [policy and data flow](profile_guidance.md) specify thresholds and duplicate handling. No positive paths means abstention.

Without complete answers, order supported jobs by decreasing $P_j$. Otherwise intersect those jobs with the neural panel before truncation. With $N>1$ common codes let $u(r)=(N-r)/(N-1)$ for descending midrank $r$. A singleton receives one. Rank by

$$H_j=0.70u(r_{P,j})+0.30u(r_{interest,j}).$$

Break ties by profile points then code. The coefficients express an exploration preference. They were fixed without a search on validation students. Equal weighting within the neural architecture operates on interaction vectors, independently of this policy. The historical score fusion below is a third distinct operation.

In a [fictional DOCX test](profile_guidance.md#numerical-walkthrough), confirming Programming raised Physicists from 0.90 to 1.65 profile points. Among 24 shared jobs, its profile rank moved from third to first. With interest rank nine fixed, its hybrid index rose from 0.834783 to 0.895652. This demonstrates software sensitivity only. The experiments in section 5 evaluate interest predictors and cannot validate profile relevance, the new policy or real-world suitability.

### 4.5 Historical comparison interface

The [integrated implementation](architecture.md#unified-career-exploration) separates the academic response vector from the ordinary student profile. Ten responses per domain yield one mean after reversing positions 4 and 7 by subtracting the response from eight. The conventional GCN and both joint variants use six standardized means and six missing indicators. GMF uses the means and 60 keyed responses with corresponding indicators, giving 132 inputs. Frozen training statistics transform the demonstration responses. The new wording has no established measurement equivalence to SCIBS.

Let P contain the 48 provisionally mapped codes and S contain occupations with eligible semantic matches. The neural scores exist only on P. In legacy score fusion only, validation-selected GCN weight zero gives the GMF prediction. For the optional [comparison view](figures/integration.png), restrict each ordering to C = P ∩ S. For each occupation i in C compute

$$B(i) = (r_{fusion,C}(i) + r_{semantic,C}(i))/2.$$

Positions begin at one. Smaller values rank first with ties resolved by O*NET code. Equal weighting of positions is an interface design choice independent of the learned fusion coefficient. It avoids adding semantic points to an ordinal rating. It also discards score margins and excludes unsupported occupations. The full semantic ranking remains available. No evaluation of the combined ordering on student outcomes has been performed.

## 5. Experimental protocol and results

For each student, rank observed candidates by expected rating with stable occupation-code ties. Define $DCG@K=\sum_{r=1}^K(y_r-1)/\log_2(r+1)$ and divide by the ideal DCG. Require at least $K$ observations and a positive ideal. Compute MAE as the mean absolute residual and RMSE as the square root of mean squared residual for each student, then average student metrics equally. A rank score does not encode a percentage of correct career decisions.

### Original exploratory evaluation

The original networks used Adam, learning rate 0.01, weight decay 0.0001, seed 42 and 60 epochs. Validation loss selected both final epochs, ridge penalty 1 and the GMF-only fusion endpoint. The table reproduces the [archived report](../evaluation/scibs_results.md#held-out-comparison). No test records were reopened for this submission.

| Method | NDCG@5 | NDCG@10 | MAE | RMSE |
|---|---:|---:|---:|---:|
| Mean | 0.5503 | 0.5583 | 0.8787 | 1.1034 |
| Ridge | 0.5609 | 0.5830 | 0.8604 | 1.0887 |
| GCN | 0.1906 | 0.2467 | 0.9044 | 1.1416 |
| GMF | 0.5139 | 0.5582 | 0.8776 | 1.0978 |
| Fusion | 0.5139 | 0.5582 | 0.8776 | 1.0978 |

![Original held-out NDCG intervals](figures/09-held.svg)

Ridge led on all four point estimates. The paired fusion-minus-ridge NDCG@10 difference was −0.0248 with a 95% percentile interval of −0.0491 to −0.0009 from 1,000 student resamples. The comparison is exploratory, with one cohort and multiple unadjusted contrasts.

### Development validation

The [subsequent sweep](scibs_dev/README.md) compared 48 configurations with seeds 42, 73 and 101. Selection used peak validation NDCG@10 per seed, normally with patience 30 and a 140-epoch limit. These 43 respondents repeatedly informed selection. Seeds are not independent student samples.

| Candidate | NDCG@5 | NDCG@10 | MAE | RMSE |
|---|---:|---:|---:|---:|
| Six-composite ridge, penalty 0.1 | 0.6170 | 0.6410 | 0.7812 | 1.0000 |
| Centered GCN | 0.6318 | 0.6527 | 0.7661 | 0.9945 |
| Matched graph-free control | 0.6372 | 0.6517 | 0.7697 | 0.9970 |
| GMF with both inputs and selected fusion | 0.6260 | 0.6572 | 0.7763 | 0.9960 |

Original second-layer occupation cosine averaged 0.9996, consistent with compression of job representations. Adding learned factors improved development ranking. Removing edges from the selected GCN changed mean NDCG@10 by only 0.0010, with different directions across seeds. GMF led ranking while the centered GCN had lower MAE. This distinction matters when deciding whether the intended task prioritizes ordering or rating calibration.

For 43 preprocessed validation rows on Apple Silicon, caching reduced median full GCN logit time from 0.6627 to 0.0170 ms. Selected fusion went from 0.6685 to 0.0182 ms with caching and branch skipping. These measurements exclude startup and browser transport. See [comparison](scibs_dev/comparison.svg), [curves](scibs_dev/curves.svg) and [frozen configurations](../ml/scibs_dev/freeze.json).

### Demonstration and system validation

The main API matched all 288 full-precision standalone joint predictions for three fictional presets across both seed-42 checkpoints. For historical methods the main API and simulator agreed exactly on 432 predicted values across three fictional presets, 48 occupations and three model outputs. They share predictor code, so this checks integration consistency only. The simulator uses seed 42 with original fictional scenarios. Its predictions have no observed outcome and therefore no measured accuracy. The [verification record](verification.md) reports execution checks, including failures. Passing a browser or citation consistency check cannot substitute for independent relevance annotation.

### Joint relational model on reused development data

A [bounded follow-up study](methodology/joint/README.md) conditioned one-hop aggregation on the same 32-dimensional student projection used in GMF. The joint head consumed both 32-dimensional interaction vectors and optimized ordered cumulative predictions. Across three seeds the ordinal candidate scored 0.64496 NDCG@10 versus 0.64019 for the average of three degree-preserving swap controls. The 95% paired descriptive interval for the difference was [−0.00084, 0.01162]. The prespecified combined objective reached 0.65055 versus 0.65272 for the optimized GCN. This evidence leaves the incremental graph contribution uncertain. The 43 validation students had been used in prior selection. The study produced no new test estimate.

### Objective-matched controls for combined loss

The original randomized controls used ordinal loss alone. Comparing those controls directly with a model trained for ranking as well as rating prediction would confound the graph intervention with the training objective. The [supplementary plan](methodology/joint/supplement-plan.md) fixed the controls and training budgets before fitting them. The real model's validation results were already known.

We reused the frozen combined checkpoints. All controls minimized the same equal-weight average of cumulative binary cross-entropy and strict-pair ranking loss on the same 204 training students. The six standardized domains and six missingness flags entered a shared 32-dimensional projection. For seeds 42, 73 and 101 we fixed the training duration at 61, 60 and 62 updates respectively. The 20 rewired graphs, one graph-free input and one degree-only input across three seeds yielded 66 control fits. The checkpoint durations had been selected on the real graph, which may favor it.

| Graph input | NDCG@5 | NDCG@10 | MAE | RMSE | Real minus control NDCG@10 [95% interval] |
|---|---:|---:|---:|---:|---|
| Real | 0.63608 | 0.65055 | 0.77330 | 0.98757 | Reference |
| Randomized endpoints | 0.62756 | 0.64427 | 0.77332 | 0.98712 | +0.00628 [+0.00154, +0.01137] |
| Graph-free noise | 0.61193 | 0.63599 | 0.78025 | 0.99617 | +0.01456 [+0.00403, +0.02612] |
| Degree only | 0.63778 | 0.64778 | 0.77589 | 0.99399 | +0.00277 [−0.00578, +0.01158] |

All methods scored the same 2,056 observed ratings across 43 validation students and 48 provisionally mapped occupations. We computed metrics per student for each fit, averaged randomized draws within seed and then averaged seeds. We resampled whole students in pairs across methods 10,000 times with seed 42. The 2.5th and 97.5th percentiles describe uncertainty conditional on these fits. They exclude prior model selection uncertainty. The [complete tables](methodology/joint/supplement.md) include all paired intervals and the sensitivity analysis.

![Paired differences on 43 reused validation students](methodology/joint/supplement-paired.svg)

The primary intervention preserved relation types, endpoint degrees and job weights. On average 73.10% of the original panel pairs remained, limiting the contrast. The real model led the randomized average at each seed. For the 37 students with all 48 ratings, the difference was +0.00744 [+0.00247, +0.01270]. These students are a subset of the same cohort.

The graph-free model retained all 14,548 trainable parameters and replaced public observations with noise. Its larger deficit cannot be attributed solely to correct endpoints because several input properties changed together. The degree-only diagnostic retained 2,068 trainable parameters and led at K=5. Randomized endpoints slightly lowered RMSE. All paired error intervals included zero. The results do not establish a consistent rating-error advantage or a practically meaningful benefit beyond degree.

### Double cold start on the development cohort

Can the model rank occupations with no training ratings for a student also unseen during fitting? The [inductive extension](cold_start/README.md) retained student-conditioned attention and changed how the second interaction obtains its factor. For occupation $j$ with eligible messages $m_{je}$ and degree $d_j>0$,

$$
g_j=\tanh\left(W_g d_j^{-1}\sum_e m_{je}+b_g\right),\qquad
s_{ij}=w^\top[p_i\odot h_{ij}\,;\,p_i\odot g_j]+b .
$$

Only the context $h_{ij}$ depends on the student before multiplication. Removing 48 factors of width 32 and 48 intercepts, then adding a shared 32-to-32 affine map, changes the parameter count from 14,548 to 14,020. The centered ordinal thresholds and equal ordinal/pairwise loss remain. See the [architecture comparison](architecture.md#occupation-cold-start-research-only).

The [locked protocol](cold_start/protocol.md) assigned the 48 codes by hash to six blocks. Each fit used 204 students and 40 occupations. Predictions for 43 different students concerned only the eight excluded jobs. All 126 fits used 50 updates, with seeds 17, 29 and 53 and no validation selection. Each occupation appeared in one evaluation block. Outcome-dependent duplicate handling predates this protocol. Its contribution to the cohort cannot be removed retrospectively.

Method | NDCG@3 | NDCG@5 | MAE | RMSE
--- | --- | --- | --- | ---
Inductive joint | 0.53765 | 0.62443 | 0.88198 | 1.05255
Randomized endpoints | 0.47239 | 0.57195 | 0.89533 | 1.06800
Degree only | 0.51758 | 0.61543 | 0.88966 | 1.06627
Title only | 0.57606 | 0.66463 | 0.85004 | 1.03855
Description only | 0.57594 | 0.66889 | 0.85389 | 1.03941
Population ordering | 0.45118 | 0.54562 | 0.91441 | 1.08941

![Exploratory validation contrasts and training objectives](cold_start/comparison.svg)

The primary paired NDCG@5 gain over randomized endpoints was +0.05248 [0.01253, 0.09296]. The lower 95% bound missed +0.020. Resampling occupation blocks as well as students widened the interval to [0.00626, 0.10182]. The remaining contrasts are descriptive. Individualization helped relative to averaging predictions over training profiles (+0.07881). Degree alone was close (+0.00900 difference, interval spanning zero). Descriptions ranked highest on average. The study supports the feasibility of predicting interest without item-specific parameters. It does not demonstrate that a graph is preferable to simpler content features.

The [fold tables](cold_start/results.md) document varying eligibility and paired intervals. Eight-candidate NDCG@5 cannot be compared directly with 48-candidate NDCG@10. The separate fictional coverage check produced finite values for 923 of 1,016 occupations. The 875 scored beyond the panel have no validation evidence. No independent test was conducted for this extension.

### Incorporating KGIMCS into the existing architecture

Following [Xu and Gao, sections 2–3](https://doi.org/10.1007/s44163-026-00996-9), we separated graph link recovery from preference prediction. We compared random initialization to Word2Vec means for TransE. The 39,540 typed O*NET observations yielded 31,632 training triples and 3,954 each for validation and test. For a positive triple and its corrupted counterpart the hinge objective is $[1+d^+-d^-]_+$ with $d=\|E_h+R_r-E_t\|_1$. Filtered ranking removes other known positives. Pooled graph-test Hits@1, Hits@10 and MRR changed from 0.028326, 0.146687 and 0.074591 to 0.037430, 0.156677 and 0.082883. Only the public graph was tested. Inferred links never become occupational evidence.

Each sampled layer assigns neighbor slot $e$ weight $\operatorname{softmax}_e(p_i^\top r_{ve})$. Reverse traversal negates the relation. For the weighted neighbor mean $m$ and current vector $v$, Sum, Concat and Neighbor apply an affine transformation followed by sigmoid to $v+m$, $[v;m]$ or $m$. Two layers of eight sampled slots give a 32-dimensional personalized job vector. We compared a 64-input concatenated head to Eq. 10 with equal coefficients on 32-dimensional graph and GMF products. Our adaptation uses the shared academic projection, four ordinal logits and pairwise loss in place of a binary interaction target. The [model derivation](methodology/joint/translation/README.md) includes tensor dimensions and the worked prediction.

The [prespecified comparison](methodology/joint/translation/protocol.md) used three seeds, 50 full-batch updates per arm, 204 training students and 43 reused development students. All models used identical supervised objectives and six predictors with missing flags. On NDCG@10, two-hop Sum scored 0.64351 against 0.64423 for the corresponding 50-step MiniLM joint reference. The paired difference was −0.00072 [−0.00929, 0.00750]. The lower bound missed +0.020. Neighbor scored 0.64521, Concat 0.63980, and weighted Sum 0.63629. The self-only control scored 0.64347 and a degree-preserving randomized graph scored 0.64471. Generating factors without job intercepts scored 0.48872. This last comparison changes two components and cannot isolate their individual effects.

![Training curves for the public and supervised stages](methodology/joint/translation/loss.svg)

The [complete results](methodology/joint/translation/results.md) include the standalone models and paired intervals. Public representation learning and supervised prediction need separate validation. The different public graph subsets, fixed sampling realization, varying capacity and reuse of validation students limit attribution. After the study we selected weighted Sum for methodological alignment. This integration choice does not change the prespecified comparison or establish superior accuracy.

## 6. Limitations, future work and conclusion

Self-report, overlapping constructs, the skewed rating distribution and provisional crosswalk restrict interpretation. The official occupation taxonomy cannot supply unverified local licensing requirements. The résumé extractor lacks OCR and a permissioned real-world accuracy benchmark. Course mappings require ongoing review. An external provider can time out, and exact citation checks cannot measure educational usefulness.

Future evaluation should preregister the primary metric, minimum meaningful difference, precision target, seed aggregation and missing-data policy. Obtain institutional approval, instrument rights, independent occupation review and fresh respondents before measuring the frozen candidates. Separately, evaluate student-facing ranking with independently reviewed relevance labels, retrieval with evidence judgments, explanations with blinded human ratings and extraction with consented annotations. The [study protocol](../evaluation/study.md) and [production requirements](deployment.md) describe distinct gates.

The selected two-hop architecture jointly learns graph and GMF interactions. Earlier one-hop controls showed a small ranking gain over rewiring under combined loss. This finding cannot be transferred to the weighted architecture. The original student holdout remained sealed.
