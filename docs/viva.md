# Project review script and viva bank

Start with [the SK4 walkthrough](#present-cc-sk4-first) and [deployed model questions](#deployed-model-questions). Questions under historical milestones refer to their own checkpoints. Use [the experiment index](README.md#experiment-index) to distinguish each evaluation population.

## Relevance and direction

**How can hidden activity retrieval rise while a policy fails?** In [SK9](skill_model/sk9/README.md), stronger direction support found more co-occurring activities but displaced confirmed skills and concentrated results within fewer families. Both safeguards were committed before comparison.

**Did the hidden activity give an independent test?** It was absent from the query. The jobs, activity co-occurrences and trained factors still came from a familiar catalogue. The paired intervals describe variation across constructed origins only.

**Why keep GMF and GCN if evidence dominates?** Both affect the joint score and have measurable gradients. Evidence plus context alone came close to SK4 on this proxy. Participation is established, and the practical incremental benefit remains uncertain.

**Would Wireshark force a security role?** No. A software example supplies preparation evidence only. An explicit hard activity constraint was simulated offline. In 128 masked cases it left fewer than five alternatives.

## Reliability questions

**Why did a writing-only profile return Judicial Law Clerks?** One matched input can fill the overlap fractions. The gate was near one. An occupation can score highly despite extensive preparation requirements.

**Does exact reconstruction establish accuracy?** It checks implementation consistency. The [20 cases](skill_model/behavior.md) have no independent human relevance labels.

**Why validate a schema-constrained response again?** Two valid values may come from different rows. The backend checks their shared reason, exact quote, focus and citation. An upstream 503 supplies no usable selection. The original recommendations remain available.

## Deployed model questions

**What is the graph convolution here?** The [actual equations](primary_methodology.md#training-lineage-and-mathematics) use cached reverse job means, typed forward messages and student-conditioned attention. There is no runtime neighbor sampler.

**Does GMF read the graph?** It uses the same graph-pretrained student encoding as GCN and an independently learned factor per known code. Generated job factors belong to later offline studies.

**Why can raw GCN exceed the displayed neural term?** Both raw branch logits enter one population z-score. Adding them again would double count. The example's evidence gate is .99523, not a success probability.

**Why retain Neo4j?** It supports repeatable graph inspection, import checks and queries. Local tensors serve ranking. MiniLM and Chroma retrieve source-backed passages.

**Does a high score qualify a student?** No. Job Zone guidance describes US preparation groups. Education, experience and licensing require separate review.

**What happens if Gemini changes a quote?** Validation rejects the selection. No provider response changes a rank.

## CC-SK8 · Why keep SK4?

**How can NDCG@5 be .96377 and .25446?** The first target reuses visible inputs. The second removes the origin and counts shared activities hidden throughout fitting. Both are occupational proxies.

**Did the neural branches work?** Both received gradients and changed ranks. The paired difference against graded GCN with evidence was −.00061 [−.00289, .00168]. Computation alone does not establish useful additional signal.

**Why avoid adopting the strongest ablation?** The [protocol](skill_model/sk8/protocol.md) fixed the candidate before scoring. The single-seed pairwise run and direct matching baseline inform future work. Choosing a winner here would reuse the assessment for selection.

## CC-SK7 · Generating both occupation representations

- **What was still fixed in SK6?** Its GCN needed a pretrained occupation root. SK7 C computes both root and GMF factor from eight typed neighbor means using separate shared matrices.
- **How strict was the split?** We excluded 92 development and 138 final occupations from graph fitting, corruption, recommendation optimization and training normalization. At evaluation we supplied only supported attributes. New concept IDs remain unsupported.
- **Why do candidate sets matter?** Standardization, IDF and degree discounts depend on membership. Reversing order changed scores by less than four millionths. Adding a candidate can legitimately change other scores.
- **What did we establish?** Six [numerical traces](skill_model/sk7/README.md#walkthrough-and-external-coverage) replayed without a root table. Strict MRR .61840 did not reliably exceed evidence or GCN with evidence. Two additional careers lacked matched learning resources. SK4 remains the application model.
- **What limits the evidence?** O*NET ratings describe occupations. A low importance observation can still identify a source. Strict exclusion of job IDs does not turn these observations into student relevance judgments.

## CC-SK6 · Can GMF generalize to occupations without training queries?

- **What changed?** A shared linear map transforms eight 32-dimensional neighborhood means into one 32-dimensional occupation factor. GMF still multiplies that factor coordinate by coordinate with the shared student vector.
- **How were held-out jobs protected?** Both score standardization and the recommendation loss used only the 509 supervised jobs. All 920 jobs participated in evaluation. We withheld 849 activity links before refitting the graph.
- **Did it work?** Standalone cold MRR improved from .0849 to .4044. In the complete system, the selected model scored .8950 against .8955 for ID factors. The paired interval included zero. The seen masked comparison also failed the safeguard.
- **Can the system recommend entirely new occupations?** We generated factors from public attributes for three out-of-panel codes. The complete scorer still requires a known GCN root. Demonstrate that boundary with the [worked trace](skill_model/sk6/README.md#numerical-walkthrough).
- **Why keep SK4?** SK6 did not meet the prespecified thresholds for added value beyond GCN and evidence. The ordinary application and its verified packages remain unchanged.

## Why retain SK4 after training SK5?

- **Where does context enter?** SK4 uses reviewed evidence after its frozen neural calculation. In the [SK5 experiment](skill_model/sk5/README.md), a role-modulated context vector also changes the student vector before relation attention and GMF multiplication.
- **How can we show both branches worked?** First-batch gradient norms for the two head slices were .395 and .388. With skills fixed, changing one activity changed both interactions. Removing GMF improved retrieval, so participation does not establish benefit.
- **Why was SK5 rejected?** MRR fell .05409. Context support, absent-context retrieval and one discipline safeguard also failed. The comparison uses public source queries and learned global evidence weights. The protocol had described those weights as fixed.
- **How did you hide activity evidence?** Collapse all task paths to each occupation–activity pair, remove 368 pairs before embeddings and scoring, then reject known positives during corruption. The activity-only SK4 reference ties after filtering. It is a weak benchmark.

## Present CC-SK4 first

Follow the [paired demonstration and worked example](skill_model/sk4/README.md#demonstration). Hold the skills fixed, change a confirmed activity and inspect the documented path and numeric adjustment. Then remove context and recover the original SK3 scores.

- **What was trained?** The retained Word2Vec, TransE, joint student-conditioned GCN–GMF and gated evidence head came from earlier work. Only a cap was selected on 399 development occupations. The new adjustment is transparent source matching.
- **Does a degree establish skills?** No. The student confirms an area separately. A direction outside the field is allowed. Typical preparation never gates eligibility.
- **Why is MRR .93268?** Four inputs and context were drawn from the visible source occupation. This is a consistency diagnostic. A separate masked check withheld the activity input and excluded the origin. The non-origin hit rate rose from 36.03% to 40.93%.
- **What is still weak?** Skill coverage fell slightly. Two fictional first choices lacked a matching task. Changing a ranking does not establish usefulness. Context cannot repair missing graph coverage.
- **What does Gemini do?** It selects public evidence under consent. The backend verifies quotes and references, adds preparation locally and leaves ranking unchanged. The latest test simulated the external transport.

## Historical CC-SK3

Follow the [SK3 supervisor demonstration](skill_model/sk3/README.md#demonstration). Show six confirmed terms, the 920-code ordering, a software source row and the mixed roadmap. Then show the electrical profile and explain the missing ngspice match.

- **What changed?** We preserved the jointly trained SK1 graph and GMF network and learned 40 extra parameters. The final score adds positive gated evidence to a standardized neural logit.
- **Why keep all candidates?** Shortlisting missed almost a quarter of two-term origins. Full warm scoring took about 0.8 ms.
- **Do both neural branches matter?** Removing GCN changed 158 of 164 full top-five orders. Removing GMF changed 130. This measures influence, not incremental accuracy.
- **Did gating help?** It narrowly won validation. It was nearly constant on demonstration cases. Exact matching slightly surpassed SK3 on visible support and omitted-term co-support.
- **Is 0.84747 an accuracy claim?** It is reciprocal rank averaged over constructed visible examples. The origin supplied the attributes. Hidden-link performance was weak and no students judged the recommendations.
- **What did Gemini verify?** The current run used real local retrieval with an offline provider fixture. Validated citations describe source facts. The language model cannot change ranks. Earlier live evidence belongs to its original version.

## CC-SK2 review questions

**Why retrain the reference?** The deployed checkpoint saw observations later withheld in this study. A matched reference puts every neural method on the same graph and query budget.

**Did the optimization work?** Mean MRR rose by 0.00750. The paired interval includes zero, standalone GCN led by 0.00936, and two occupational groups lost over 0.02. All gates were mandatory, so that study retained CC-SK1.

**Does the joint model need both branches?** Removing graph logits lowered MRR to 0.01666. Removing GMF lowered it only to 0.05331. Nonzero gradients establish participation. The GMF contribution remains uncertain.

**Why does direct overlap win the visible task?** The query consists of recorded links. Hiding those links eliminates exact matches for the origin by construction. Neither task directly measures student satisfaction. Show the [curves and tables](skill_model/sk2/README.md#experimental-findings).

## Historical SK1 comparison and demonstration questions

Use [the executed case ledger](skill_model/objective_audit.md). Confirm the six skills from projects, experience, certification and an explicit list. Compare the Docker citation against its source row. Select Python and Complex Problem Solving together. Show the electrical counterexample before discussing validation.

- **Why does MiniLM need confirmation?** Proximity can find an add-in instead of the requested tool. The candidate picker checks vocabulary membership and resets possession. The confirmed canonical name alone reaches the existing encoder.
- **Does the software list identify deficiencies?** No. Each example has a category, row and graph edge, without an IM rating. Unknowns and conflicts remain unknown. Even an explicit absence creates no automatic software priority.
- **What was verified live?** One fictional-adult Gemini response selected source-backed Programming and Docker evidence. Neo4j was independently verified. Retrieval runs against Chroma.
- **Can the ZIP run on any laptop?** The source needs compatible dependencies and matching assets. The asset ZIP supplies the catalogue, model and mapping. Local semantic evidence needs MiniLM and rebuilt Chroma. The historical lab is separate.

## Historical CC-SK1 walkthrough

Use the [five-minute walkthrough](skill_model/README.md#supervisor-demonstration) and [curves](skill_model/comparison.svg). Show the Docker source, manually repeat the confirmed skills, then compare Writing alone.

- **What is the label?** The occupation from which six observations were drawn. No student rated these examples.
- **Where do skills affect both branches?** The pooled vector sets the relation weights and multiplies both the aggregated graph vector and the learned job factor.
- **Why no ordinal head?** The target is a nominal code. Softmax cross entropy compares competing origins. The served score is a raw logit.
- **How was leakage limited?** Partition before embedding or query fitting, reject near duplicates and exclude all known links from noise. Support checks and the rejection mask use membership only.
- **Did fusion win?** No. GCN had higher mean MRR. The joint model met its functional gate. The no-job-graph comparison is inconclusive.
- **Why weak direct overlap?** The benchmark hides exactly those edges. Only one origin is credited, even if several careers share the skills.
- **Can it score new occupations?** No. The factor table covers 920 codes. The inductive SCIBS study remains separate.
- **What changed after seeing test scores?** We fixed absent-message masking, repeated the identical protocol and retained both records. We cannot claim fresh confirmation.
- **Can Gemini explain hidden factors?** No. It selects retrieved facts after consent. Its response cannot update scores.
- **What would validate the application?** Independently reviewed real student judgments with consent, fresh splits and short-input comparisons.

## Historical viva material

The previous answers and demonstration steps below describe research comparisons only.

## Defending the audited computation

- **What actually changes the order?** Supported profile paths add points. The optional questionnaire changes only the neural input and can change the combined order. Confirming a résumé skill changes profile points without altering the raw neural prediction.
- **Why two weights?** The neural head averages interaction vectors equally. Separately, profile and interest midranks get 70/30 by design. There was no search for those coefficients.
- **Why limit the combined view?** Unsupported occupations lack learned factors. Re-rank the common candidates before fusion, and retain the wider list separately.
- **What evidence do we have?** [The fictional example](profile_guidance.md#numerical-walkthrough) verifies arithmetic. SCIBS measured interest. A new blinded relevance study would be required to evaluate recommendation quality.
- **Where is retrieval used?** MiniLM maps profile text to concepts before ranking. MiniLM and Chroma also supply public passages after ranking. The 384-dimensional retrieval vectors are independent of the model’s 32-dimensional TransE vectors.
- **Which processes are required?** The browser development server and FastAPI. The historical simulator requires `--research`. Optional provider requests require `--gemini` and per-request consent in the launcher workflow.

- **Which checkpoint belongs to the historical weighted comparison?** `joint_kg_weighted`, seed 42. Follow [Mathematicians through the primary computation](methodology_audit.md#4-rehearsal-with-actual-parameters).
- **Were graph-test triples unseen?** Their positive labels and adjacency were withheld. A train-only rejection sampler can draw those links as negatives. Reconstructing its random stream found 3,896 distinct test positives among negatives. Evaluation filtering cannot reverse training updates.
- **Why verify panel order if the file hash matches?** Each factor row acquires its occupation name from a separate manifest in CC-KG1. An incorrect row name could yield a valid number for the wrong career. The loader now checks the ordered code digest too.
- **Does serving require Neo4j or a graph completion call?** The catalogue and frozen arrays carry the observed graph. Neo4j provides an independent inspection path. No missing-link prediction becomes a fact.

## Explaining the integrated KGIMCS comparison

- **Which graph did you complete?** We held out existing typed O*NET links and ranked their missing heads and tails. Filtered evaluation removes other true answers. The predictions never become facts or citations.
- **Why Word2Vec before TransE?** Text supplies initial entity positions. TransE then minimizes a translation ranking loss. MRR rose from 0.074591 to 0.082883 on one public graph test. This alone says nothing about student interest.
- **How does the student affect a neighbor?** The student's 32-vector is dotted with its signed relation vector. Softmax runs across eight sampled slots. Two neighbors of the same type get equal weight. Existing MiniLM attention can additionally distinguish content and observation values.
- **What are the two meanings of Concat?** Equation 7 concatenates self and neighbor representations within a layer. The joint prediction head can separately concatenate both student interaction vectors. Equation 10 instead adds weighted interaction vectors. The weighted option uses half of each and one ordinal head.
- **Did the architecture win?** No. Weighted Sum averaged 0.63629 NDCG@10 versus 0.64423 for matched MiniLM Joint. The preregistered contrast tested concatenated Sum. Choosing the weighted demonstration did not change that protocol.
- **How do I demonstrate this?** Open Research comparisons after submitting the spatial preset. Mathematicians ranks second with predicted interest 3.090495. The 3.309670 example belongs to concatenated Sum.

Use the [single supervisor demonstration](methodology/joint/supervisor.md). Present the graph observation and fictional student first. Keep the [complete technical report](methodology_audit.md) open for detailed questions.

## Defending occupation cold start

- **What is unseen?** Each fit excludes eight job columns from all training targets and strict pairs. The 43 evaluation students are also outside the 204 training rows. Public concept overlap is intentional.
- **What changed mathematically?** Replace the free job vector with tanh of a shared affine transform of the mean typed message. Remove the job bias. The personalized graph context still uses attention. Two 32-coordinate products still feed one head.
- **What prevents leakage?** A code hash fixes the folds. Only training features set scales. All fits start afresh, run 50 steps and finalize predictions before validation labels are selected. Historical outcome-based deduplication and validation reuse remain limitations.
- **Did the graph win?** Its 0.62443 NDCG@5 exceeded rewiring by 0.05248. The lower bound 0.01253 missed 0.020. Description alone scored 0.66889. Six folds reuse students and do not create six independent cohorts.
- **Can you show one prediction?** Open the [recorded walkthrough](cold_start/README.md#measured-walkthrough). Row 6511 links Financial and Investment Analysts to Mathematics/Statistics. Normalized value 0.75 contributed to a message with attention 0.269679. The two head terms and bias yielded −0.874616, then 2.267231 expected interest and rank four. The audit reconstructs the recorded arithmetic. Fold weights were never retained.
- **Can I use it for all careers?** The fictional coverage pass scored 923 jobs and excluded 93 empty neighborhoods. Accuracy outside the mapped panel is unknown. The live joint API serves the fixed 48-job model only.

## Proposed methodology questions

- **What does GCN mean here?** The proposed graph layer performs two student-conditioned Sum updates with signed relation attention. Only the historical conventional GCN applies a fixed symmetric normalization.
- **Where is fusion?** The shared 32-vector multiplies the attended context and a free job factor separately. Equal weighting produces 32 inputs to one head. A single loss updates both products and the shared projection.
- **Does the graph get zero weight?** Only the historical post-hoc score mixture selected that endpoint. The joint head applies the same 32 coefficients to the averaged interactions. Nonzero gradients establish participation, without establishing usefulness.
- **What does combined mean?** Joint combined training averaged ordinal and pairwise losses. The separate historical shared ranking averages positions of eligible semantic and GMF matches.
- **What did the original ordinal control show?** Real edges led degree-preserving swaps by 0.00477 NDCG@10. Its paired interval included zero. The later combined-loss comparison used its own matched controls.
- **Which number can be presented as a joint test score?** None. Both variants used 43 previously reused validation students. The original 44 held-out students evaluated earlier models. A fictional rating prediction has no observed outcome.
- **What would settle the next research question?** Freeze objective-matched controls and register the proposed 0.020 NDCG@10 improvement threshold before collecting an approved fresh cohort.

## Defending the supplementary comparison

**Historical MiniLM supplement.** “We held the training objective fixed and asked whether the correct occupation–concept links helped rank reported interest. On 43 reused validation students, the real graph scored 0.65055 NDCG@10 versus 0.64427 for randomized links. The paired gain was 0.00628. Its interval stayed below our proposed useful difference of 0.020. We found a small development signal, with no independent evidence of practical superiority.”

Use the [paired figure](methodology/joint/supplement-paired.svg) and [results table](methodology/joint/supplement.md) for follow-up questions.

- **Why repeat the controls?** Changing both the graph and the loss would mix two effects. Each new control used the same equal-weight ordinal and ranking objective as the frozen candidate.
- **How many runs and students?** Twenty randomized graphs plus graph-free and degree-only inputs across three seeds gave 66 control fits. We reused three frozen real checkpoints. The sample remained 43 validation students.
- **What did randomization preserve?** Swaps within relationship type preserved job and concept degrees and job weights. About 73% of original panel pairs remained. The intervention changed only part of the graph.
- **Why bootstrap students?** Each student contributes many correlated ratings. We averaged over draws and seeds within student and resampled the paired differences 10,000 times. The 95% interval was +0.00154 to +0.01137.
- **Can we claim the graph beats degree?** The gain over degree alone was +0.00277 [−0.00578, +0.01158]. Degree alone led at K=5 and had fewer trainable parameters. The contribution beyond degree remains uncertain.
- **What about equal capacity?** Replacing graph inputs with noise retained 14,548 parameters. The real graph gained +0.01456 NDCG@10. Noise also removes degree and relation information, so that gap cannot isolate endpoints.
- **What limits the conclusion?** The real model had already used these students for epoch selection. Even the 37 complete panels are a subset of this cohort. All paired MAE and RMSE intervals included zero. The original 44-person test stayed sealed.

## Viva questions and answers

### Purpose and requirements

1. **Who is the system for?** Students across disciplines who want to explore occupations and learning goals. A completed degree and employment history are unnecessary.
2. **What does the project contribute?** A traceable exploration workflow, evidence-gated explanation, explicit uncertainty in skill comparisons and an auditable empirical comparison on a distinct interest task.
3. **Why avoid a suitability percentage?** A matching rule measures overlap. There is no calibrated probability of satisfaction, employment or success.
4. **What happens with an empty profile?** Validation permits incomplete data. Ranking can abstain and direct the student to browsing.
5. **Can O*NET determine Indian eligibility?** No. The taxonomy describes US occupations. Local qualifications need separately verified jurisdictional sources.

### Architecture and retrieval

6. **Why use FastAPI and React?** Typed request validation separates the service contract from browser state. React can invalidate stale results as the profile changes.
7. **Why keep Neo4j optional?** The same generation of public observations supports local traversal and separate Cypher inspection. A database outage need not disable exploration.
8. **Why are the graph counts different?** The full graph preserves software and distinct observations. The primary projection has 39,540 directed triples among 1,142 entities. Sampled propagation uses only 31,632 training links and compacts to 573 entity rows. The historical conventional GCN symmetrizes the full projection.
9. **How do aliases differ from embeddings?** An alias is an explicit mapping. An embedding offers a continuous similarity signal that may confuse senses of a word.
10. **How is lexical ranking ordered?** Sort interest and activity evidence first, preparation second, then stable title and code. Each term contributes its best eligible fact.
11. **Why cap semantic candidates?** Limiting matches per input restricts noisy expansion. The chosen threshold and cap still require relevance evaluation.
12. **What is retrieval grounding?** Gemini selects verified evidence. The server checks the exact citation and renders it locally. The evidence can describe the occupation or a separate profile match. It cannot identify causes of a neural prediction.
13. **Can Gemini invent a citation?** It can propose an invalid one. The backend checks the exact tuple and rejects the selection before rendering.
14. **Does a correct citation prove a useful explanation?** No. It establishes source correspondence. Independent reviewers must assess relevance, support, clarity and usefulness separately.
15. **What happens on a timeout?** The interface reports an error, keeps matches available and requires renewed consent for another request.

### Student control and storage

16. **How are uploaded files handled?** Size, type and signature checks precede bounded subprocess parsing. The student reviews extracted proposals before merging.
17. **Why reject a scanned PDF?** The current parser reads text without OCR. A blank extraction is disclosed instead of manufacturing content.
18. **When does a skill become a learning need?** A qualifying important skill must have an explicit absence report. Students may also select voluntary goals.
19. **Does a résumé verify possession?** No. Confirming extracted wording creates a résumé-derived self-report.
20. **How are resources ordered?** Prerequisites are topologically sorted. The planner reuses selected resources, filters fees and uses time or format preferences. Greedy selection may miss a global optimum.
21. **Why use SQLite?** It simplifies a local single-host demonstration and supports transactions and cascading deletion. Concurrent production workloads require further testing.
22. **How is ownership enforced?** Session authentication, request checks and owner-scoped queries bind saved items to the signed-in student. Composite foreign keys protect dependent records.
23. **Does feedback become a training label?** No. Feedback has a separate consent purpose. A research study requires its own approval, consent and protocol.
24. **What is needed before deployment?** Access and abuse controls, HTTPS, operational isolation, privacy review, recovery and deletion testing, accessibility review and monitoring. See the [deployment gates](deployment.md).

### Experimental method

25. **What is the dependent variable?** An individual 1–5 reported occupation-interest rating. It is neither job placement nor a skill score.
26. **Why exclude some jobs?** Ambiguous, unsupported or colliding mappings would attach an outcome to an uncertain occupation. The retained 48 still require independent review.
27. **Why are there 291 analysis units?** One repeated modeled vector was collapsed among 292 IDs to reduce leakage. The two people could have been distinct.
28. **Why split by student?** A rating-level split would let the same student influence fitting and evaluation, measuring a different task.
29. **How were missing values handled?** Training means impute predictors with missing flags. Missing ratings are masked. Unknown outcomes never become negative labels.
30. **Why reverse two items?** They are negatively phrased. Raw agreement is keyed with eight minus the response. The archived items already use that direction.
31. **Why include ridge?** It estimates regularized per-job effects and tests whether extra neural complexity improves on a simple feature model.
32. **How does GMF handle new students?** A projection of questionnaire features replaces a learned student ID. It still relies on factors for known jobs.
33. **How does conventional GCN use the graph?** Normalized messages aggregate neighboring concept features. A student projection interacts with the learned occupation representation.
34. **What is oversmoothing?** Representations become too alike to discriminate jobs. The original high pairwise cosine values are consistent with this mechanism but do not prove causation.
35. **Why an ordinal head?** Four ordered thresholds preserve the order of the five levels. One plus the sum of exceedance probabilities yields an expected rating.
36. **Why combine ranking and ordinal objectives?** Pairwise loss emphasizes relative order while ordinal loss constrains rating magnitude. Pairwise-only fits showed larger rating errors.
37. **Why does legacy score fusion equal GMF?** Validation chose the endpoint with zero graph contribution. Displaying equality documents an unsuccessful attempt at improvement.
38. **How was propagation tested in the historical conventional GCN?** The matched model retains the trainable architecture and replaces propagation with identity. The mean validation difference was 0.0010 NDCG@10 and its direction varied.
39. **Why measure NDCG and errors?** NDCG emphasizes graded interests at high ranks. MAE and RMSE measure deviations in rating units and can favor different models.
40. **How were confidence intervals calculated?** The original evaluation resampled 44 students with replacement 1,000 times and took percentile limits. The same resampled students were used for paired contrasts.
41. **Why can’t 0.6572 be compared directly with 0.5830?** The former is a selected validation mean across seeds. The latter is a single original held-out result on different students.
42. **Why use three seeds?** To inspect initialization sensitivity. They do not triple the number of independent students.
43. **What did caching improve?** Fixed occupation vectors are computed once for a frozen snapshot. Warm latency excludes index loading, preprocessing and HTTP transport.
44. **How can another examiner reproduce the work?** Use the [public setup](../README.md), indexed figures and aggregate reports. Exact private inference requires the separately controlled bundle and matching graph digest.
45. **What would establish external validity?** A preregistered evaluation of the locked configurations with reviewed mappings, appropriate authorization, a fresh cohort and student-level uncertainty estimates.
46. **What changes if I edit a résumé skill?** The skill can affect preparation evidence, semantic matching, the shared view and planning. With academic answers fixed it cannot change a pure neural rating.
47. **Why do some occupations disappear?** Only 48 codes have a provisional model mapping. The shared view further requires an eligible semantic match. Return to full-catalogue matching for broader coverage.
48. **Is legacy score fusion a second vote for GMF?** No. The selected coefficient makes fusion identical to GMF. The shared view counts one fused position and one semantic position.
49. **Can Gemini explain the neural score?** It has no access to neural factors or ratings. A cited occupational fact provides context. It establishes no causal explanation of the score.
50. **What does exact parity prove?** The main interface and lab returned identical predictions for the tested inputs. A preprocessing error shared by both could still pass. Predictive validity requires independent outcomes.
