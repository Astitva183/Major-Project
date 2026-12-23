# Fresh-cohort evaluation protocol · proposed before recruitment

**Status.** Design only. This protocol does not authorize data collection. No prospective result exists. Log the reviewed protocol, executable version, analysis code, artifact digests and ethics decision in a timestamped registry before any confirmatory outcome is opened. Preserve all original SCIBS partitions and checkpoints unchanged.

## 1. Claim and estimand

Can the true assignment of typed occupational neighbors improve the ordering of **self-reported interest among known occupations** for new students? The primary candidate is the locked combined-loss joint model. Its control has the same architecture, input width, optimization schedule and **combined loss**, with endpoint swaps within relation. The ordinal candidate and its ordinal controls form a separate secondary family. Never compare the combined candidate against an ordinal-only null to attribute a difference to the graph.

The primary estimand is the equal-student mean of paired differences in graded NDCG@10, averaged over three fixed seeds and all prespecified randomized graphs. Use predictions from each fit separately, not a ranking of ensemble-averaged ratings. For student u, objective o and control family C,

$$
D_{u,o,C}=\frac13\sum_{s\in\{42,73,101\}}
\left[N_{u,o,s}^{\rm real}-\frac1{|C|}\sum_{c\in C}N_{u,o,s,c}\right].
$$

**Proposed minimum useful difference δ = +0.020 absolute NDCG@10.** This requires two percentage points of the ideal discounted gain, roughly 3% relative to a .65 reference. For intuition, moving a gain-3 job from rank 10 to 3 while moving a gain-1 job the other way adds about 0.422 DCG. At the maximum possible ideal DCG@10 of 18.174 this is about 0.023 NDCG. This is a mathematical illustration of the scale, not a participant observation or a universal utility threshold. Have the supervisor and student representatives review this choice before registration. Record any change before recruitment, never after seeing outcomes.

## 2. Cohort and governance

1. Obtain documented instrument rights, data reuse permissions for prospective comparator fitting, institutional approval and explicit consent for independent evaluation. Use a licensed, reviewed instrument with compatible anchors, coding and six-domain scoring. Fictional prompts and presets are excluded. If equivalence cannot be established, stop the confirmatory comparison and register a separate transportability study.
2. Recruit consenting adult undergraduate students across disciplines and institutions independently of the development sample. Exclude earlier participants and feasibility pilots. Use steward-held pseudonyms and recruitment records to remove duplicates before analysis. Do not deduplicate students using test outcomes. Keep the identity key separate. Document retention, access, withdrawal and deletion deadlines. No production accounts, saved profiles or feedback are research inputs.
3. Two independent reviewers must verify the job wording, uniqueness, current codes and panel coverage before recruitment. Resolve disagreements without model scores. An incompatible mapping requires a new version and a separately planned refit, not silent replacement of jobs.
4. Record questionnaire answers before showing job prompts. Follow the approved scoring manual and lock missing-domain rules. Use existing training means, scales and missing flags only. Randomize the presentation order of the same 48 jobs per student and log exposure. Use explicit 1–5 interest ratings with an option to skip. Do not reveal any rankings until all labels are locked. No recruitment or participation is required for ordinary career exploration.

## 3. Comparator lock before new data

Prepare all missing controls using only authorized training data and freeze them **before** the independent evaluation. No new controls were fitted during consolidation. For each objective use the corresponding epochs per seed, identical initialized trainable parameters where applicable, 12 features, width 32, full-batch Adam and the [locked schedule](../../../ml/joint/freeze.json). No selection on new outcomes. The fixed epochs control training duration but may favor the previously selected real graph. Report this limitation.

| Control | Prospective specification for each objective |
|---|---|
| Randomized endpoints, primary null | Twenty draws using seeds 481–500. Cross each graph with all three model seeds. Use the original ten attempts per edge within each relation on the full graph, then select the panel. Preserve job weights, concept and job degrees. Report overlap, accepted swaps and between-draw dispersion. Keep every draw |
| Equal-size graph-free input | 40 fixed independent noise slots per code with generator 481. Same 14,548 trainable parameters. Also compare a degree-only control to separate endpoint semantics from popularity |
| Mechanism controls | Individually mask relation offsets, continuous edge terms and concept coordinates. Replace conditional attention with uniform pooling separately. Keep eligibility and masks fixed. Report the reduced effective parameter counts |
| Parsimony controls | Same-feature GMF and conventional optimized GCN under each corresponding objective. Report mean and ridge as numerical baselines. Include the legacy zero-weight score blend as a duplicate of matched GMF, not independent corroboration |

For degree-only input repeat the same fixed unit vector and a single type and value per valid slot. Softmax pooling identical vectors would erase degree. Supply log(1 + degree) as the first message coordinate instead, standardized across the 48 public occupations, with all other coordinates fixed. State explicitly that this comparator is capacity-unmatched. It must not replace the equal-parameter null.

## 4. Precision and analysis

* Before enrollment specify eligible sample size using an independently approved pilot excluding future participants. For a one-sided 2.5% test against δ, 90% power and design alternative Δ = .035, start with $n=\lceil((1.960+1.282)s_D/(.035-.020))^2\rceil$, where $s_D$ is the pilot SD of paired student differences. Also target a 95% interval half-width of .010 via $\lceil(1.96s_D/.010)^2\rceil$. Use the larger requirement across primary and gatekeeping contrasts. Inflate for site clustering and expected exclusions, and verify power by simulating the planned paired analysis. No sample size is asserted without pilot variance. Freeze a recruitment cap and calendar cutoff. No outcome-driven early stopping.
* Score blindly. A steward withholds outcomes until predictions for all methods and subjects are immutable. Use identical observed jobs for all methods per student. Rank by descending expected rating and ascending code. Gain is rating minus one with logarithmic discounts. Primary analysis requires ≥10 observed jobs and positive ideal DCG@10. Record incomplete questionnaires, skipped jobs, ineligible students, all-minimum responses and abstentions. Report a complete-panel sensitivity analysis. Treat system failures as missing coverage and give a worst-case sensitivity analysis assigning zero NDCG to failed rankings.
* Report paired mean differences and two-sided 95% percentile intervals from 10,000 resamples (seed 42), retaining every prediction and comparator together for a given student. For multisite clustered recruitment resample sites then students within site, preserving the student-weighted estimand. Require adequate independent sites in the pilot design. Seeds, jobs and graph draws are never independent participants.
* Use fixed-sequence gatekeeping. First require the lower 95% bound for combined versus randomized to exceed +.020. Only then test combined versus equal-parameter graph-free at the same margin, then combined versus matched GMF at the same margin. Report every estimate even when testing stops. Only passing all gates supports practical incremental utility. Require also ≥95% complete model coverage for eligible students and no more than .05 increase in MAE against GMF for a deployment discussion. No automatic promotion follows.
* Treat ordinal, ablations, NDCG@5, per-student MAE/RMSE, threshold calibration, coverage, latency and subgroup analyses as secondary descriptive findings. Report uncertainty, withdrawals and missingness by group where disclosure permits. Do not claim a positive graph result from an isolated draw, seed, subgroup or unregistered cutoff. Publish aggregate results even if negative. Interest prediction cannot establish downstream career outcomes.
