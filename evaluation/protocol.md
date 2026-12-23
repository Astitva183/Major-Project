# Independent evaluation protocol v2

Before considering a definitive release, follow the [pilot run sheet](pilot.md).
The steward-only `--pilot-check` flag validates included forms, reports
aggregate feasibility and flags missing splits or insufficient training
coverage without publishing any release. It does not authorize fitting.

**Proposed, pending approval.** No student quality experiment has run. See the [dataset screen, questionnaire and study design](study.md), [human review rubric](human_review.md) and [software verification](../docs/verification.md). These tools run outside FastAPI and never read account storage.

## Register the estimand

This experiment asks whether rankings surface more careers an unseen undergraduate explicitly wishes to explore among the reviewed panel. Primary proposed comparison is the mean within-student NDCG@5 difference between semantic graph and graph. Register that contrast, the smallest meaningful effect, power calculation, exclusions, split policy, panel, seed, code revision and all analysis decisions with the supervisor before enrollment. Other comparisons are descriptive unless separately prespecified with multiplicity control. Record the machine, dependency lock, thread settings, model and prompt revisions, planned strata and timing conditions. Preference does not establish aptitude, employability, eligibility in India or educational outcomes.

## Isolate research data

Use separate steward and developer environments with restricted, encrypted storage. Keep the consent ledger and identity mapping separate. Never mine accounts, UI events, completion, saved feedback or résumé files for labels. Do not put participant data in the graph, Chroma, embedding cache, prompts, Git, telemetry or public reports. Run with the cached pinned encoder offline. No identities or private edges enter the public graph. Identical public career facts may be shared under the frozen transductive design.

The steward collects and reviews responses using the [study contract](study.md). Use a fresh directory. Run from the repository root with the existing catalogue and Python environment.

```bash
python -m evaluation.panel prepare private/study
# After reviewers complete every eligibility decision
python -m evaluation.panel select private/study
# After panel sign-off, approved collection and completion of the steward files
python -m evaluation.import_study private/study
```

Preparation writes a new screening.csv with blank decisions. Selection returns the catalogue generation and deterministic panel for approval.json. Record the screening file hash and selected IDs independently. The importer recomputes the selection and rejects deviations. A shortfall below ten eligible groups stops the workflow. Document excluded groups. The panel is a study sample only and leaves career browsing unrestricted.

The importer validates separate research and model consent, the frozen panel, assignment, known career IDs, complete responses, distinct people and split compatibility. It atomically publishes release/steward and release/development under the input directory. Only the latter may go to developers. The full copy contains all three splits so the evaluator can verify disjointness and reconstruct training provenance. Release hashes bind both exports to the same study. Only the steward copy includes test missingness and overall exclusion counts. Training and scoring recheck the split hash assignment, panel membership and that judgments plus unsure and skip counts equal exposed slots by split. The full report includes the steward's exclusion counts. Old release manifests without screening metadata require a new approved import. Never infer additional permissions from earlier forms. These checks cannot detect fraudulent attestations or two identifiers for one person. The steward must enforce access controls and record the hashes independently.

## Fit and compare

Install optional dependencies as in [learned models](../docs/learned_models.md). The following commands assume approved data. Set DEV to the development export available to the researcher. No development command needs the steward file.

```bash
export HF_HUB_OFFLINE=1
DEV=private/development
python -m ml.prepare_dataset --development --dataset "$DEV/judgments.jsonl" --study "$DEV/study.json"
python -m evaluation.compare --dataset "$DEV/judgments.jsonl" --study "$DEV/study.json" --output evaluation/results/validation-baselines
python -m ml.train --dataset "$DEV/judgments.jsonl" --study "$DEV/study.json" --output artifacts/frozen
python -m evaluation.compare --dataset "$DEV/judgments.jsonl" --study "$DEV/study.json" --artifact-dir artifacts/frozen --output evaluation/results/validation-all
```

Fit transforms and item rates on training students only. Use validation for hyperparameters, checkpoints, fusion alpha, thresholds and prompt iteration. Do not change the split after tuning. No implicit negatives or held-out interaction edges. Freeze weights, manifest, source data, graph, encoder, configuration and code. After sign-off the independent steward runs **once** on the untouched test split.

```bash
FULL=private/study/release/steward
python -m evaluation.compare --held-out --dataset "$FULL/judgments.jsonl" --study "$FULL/study.json" --artifact-dir artifacts/frozen --output evaluation/results/final
```

Omit the artifact argument for a preregistered four-method study without trained models. A requested unavailable checkpoint fails the run. Never tune on the final report, rerun for a preferred seed or compare results across incompatible panels. The operator must restrict repeat access. Any necessary correction requires a logged deviation and a fresh holdout for confirmatory claims.

## Scoring contract

- Each method receives the same profile and sorted IDs of that student's explicitly judged careers. Test and validation careers must have training observations. Require at least ten distinct judgments, including both classes. Unjudged candidates are outside the estimand. Report panel size, missingness, exclusions and the number of distinct candidates alongside the student and judgment counts.
- Non-personalized prior ranks by the training fraction of yes judgments for each career. Lexical v2 and graph v1 with and without semantic concept retrieval share production scoring, specificity gates and base-occupation diversity. Restrict the resulting full order to the panel **before** the eight-card UI cap. Unmatched and suppressed careers leave empty slots. This is a restricted ranking experiment. It cannot estimate full-catalogue relevance, and an empty intersection counts as panel abstention.
- Frozen GCN, GMF and weighted logit fusion score the same panel with the pinned feature extractor. Use occupation ID ties for the prior and learned methods. Preserve native title and code tie rules for the public methods. Compare semantic graph against graph, and fusion against each component with paired NDCG@5 differences. Fusion can coincide with a component at endpoint weights.
- At K = 5 and 10, precision divides relevant hits by K, recall divides by all positive judgments, and binary NDCG divides discounted gain (weight 1/log2(rank+1)) by ideal gain. Reciprocal rank uses the first positive in the returned order. Empty results score zero for all four. Average equally over students, including abstentions. Coverage counts distinct surfaced occupations divided by all catalogue occupations and separately by the judged union. These descriptive ratios depend on panel sampling.
- Report mean and percentile 95% intervals for per-student measures with 1,000 resamples of whole students, seed 42, paired differences before resampling. Omit intervals below two units. Small or dependent samples and common panels constrain inference. Monitor uncertainty across additional preregistered training seeds separately. Intervals condition on the fitted models.
- All evaluated students are unseen and provide no résumé. Overlapping cold-start strata cover at most one supported input, no declared possession, and absent or wholly unknown skill reports. Empty cohorts are omitted. Blank unsupported profiles remain a software test. Unseen careers cannot be assessed fairly with this GMF. Report broad discipline representation separately with disclosure review and minimum cell sizes.
- Measure elapsed local time per student via perf_counter, including profile encoding and ordering, excluding setup, stored graph projection and network. Report mean, median and nearest-rank p95. Public methods traverse the catalogue while learned methods score the panel. Hardware, caching and fixed method order affect timings. These are descriptive measurements, not service capacity benchmarks.

Each run creates a new ignored results directory with report.json and report.md. The ranking table and bar chart use computed observations only. JSON includes hashes, versions, denominators, confidence intervals, coverage and paired contrasts. The [separate review evaluator](human_review.md) handles evidence and grounding without Gemini calls. Treat small-cell reports as private. Leave all unavailable measures missing and explain why.

## Integration checks without research data

```bash
python -m evaluation.verify --smoke
python -m ml.export_graph
python -m evaluation.verify --neo4j --database neo4j
```

The first two commands use public data and the reviewed demo fixtures. The last requires a configured authorized local direct Bolt connection and a previously imported generation. It is read-only. If an import is separately authorized, use the [graph importer](../docs/knowledge_graph.md). A blocked message means no live verification. For Gemini follow the [provider guide](../docs/gemini.md) only with an eligible adult setting, approved non-personal test context, supported model, credentials and authorized costs. Preserve failures separately from evidence abstention.

See the [separate résumé skill evaluation protocol](extraction.md) for independent document annotation and scoring.
