# Milestone: GCN, GMF and weighted fusion (offline research)

**Historical record.** For the current default, see [CC-SK1 training, inference and supervisor walkthrough](skill_model/README.md). Descriptions of primary ranking below refer to earlier versions.

This guide covers the earlier application and historical models. Use the [final joint methodology](methodology_audit.md) and [supervisor demonstration](methodology/joint/supervisor.md) for academic review.

## Development-only SCIBS variants

The [architecture study and reproduction instructions](scibs_dev/README.md) cover the separate `ml.scibs_dev` runner, controlled graph ablations, questionnaire scoring and inference caching. The [research simulator](research_demo.md) and [student interface](architecture.md#unified-career-exploration) load the same private demonstration bundle in separate processes. The student interface exposes experimental GCN, GMF and fusion orders plus a shared-panel rank comparison. The sweep has no test evaluation path. Keep the original experiment at `70be67d` frozen.

## Separate SCIBS ordinal pipeline

[Protocol and gated commands](../evaluation/scibs.md) cover the adapted
numeric GCN and GMF, validation-selected fusion, mean and ridge baselines,
independent student splits, bootstrap reporting and private charts. The
[exploratory experiment](../evaluation/scibs_results.md) used 48 provisional
mappings and an owner-confirmed release. Ridge had the best held-out point
estimates. Fusion selected GMF alone. All checkpoints remain private and
separate from the binary workflow and production services.

## Binary student exploration study

See the [external data decision](../evaluation/acquisition.md) before
adapting the feature encoder or loss. SCIBS interest ratings and KGIMCS
interactions cannot enter the current binary importer as-is.

The architectures and executable research workflow are implemented. No permissioned
binary student–career relevance dataset has been supplied. **No binary trained weights,
recommendation quality results, or live binary recommendations exist**. The
existing lexical, graph and semantic graph APIs remain unchanged.

## Architecture and assumptions

This is an adaptation inspired by KGIMCS
([base paper](https://doi.org/10.1007/s44163-026-00996-9)), not an exact
reproduction. The paper's data availability statement directs requests to the
corresponding author. O*NET occupational facts are not relevance judgments.

- Public node features: 384-dimensional pinned MiniLM vectors for skills,
  interests and activities, plus a four-dimensional node-kind indicator.
  Occupations have zero semantic dimensions; no student identity/edge/label
  is inserted in the graph. Exclude software (no compatible vectors); select
  the existing graph ranker's eligible rating edges; deduplicate and
  symmetrize them. GCNConv adds self-loops.
- Profile features: separately normalized means of the same encoder's
  interests/activities, subjects, and explicitly possessed skills; three
  presence masks. Missing or unsupported input is not a negative label.
  Education, goals, preferences and proficiency are not used in this model.
- GCN: two PyG GCNConv layers (388→64→32), ReLU and dropout 0.1 between
  layers. Student projection 1155→64→32. Elementwise interaction and linear
  prediction head.
- GMF: profile projection 1155→32, learned occupation factors of size 32,
  elementwise product and linear head. Unlike ID-only student embeddings,
  this supports unseen students; unknown/never-trained career factors are
  not eligible for inference.
- Train separate models with Adam and BCE-with-logits on explicitly judged
  pairs. Select each checkpoint by validation BCE; select alpha from
  0, .25, .5, .75, 1 on validation BCE. Fusion = alpha × GCN logit +
  (1-alpha) × GMF logit. Neither logit nor fusion is a calibrated suitability
  probability. No end-to-end GNN/GMF joint objective is claimed.
- Fixed public catalogue transductive; unseen students inductive, no
  unseen-career evaluation yet. CPU implementation; large studies may need
  batched profile storage and accelerated graph training.

## Run locally

From the repository root, in the project's Python environment:

```bash
python -m pip install -e '.[training,embeddings]'
python -m scripts.build_graph
python -m ml.export_graph
```

First import O*NET and build the pinned semantic index as described in
[semantic graph setup](semantic_graph_recommendations.md). No model or student
data is downloaded by the experiment commands.

## Data gate and study contract

Obtain approved, deidentified, independently collected student–career
judgments. Define relevance (preference or another validated objective, not
inferred suitability), population, recruitment, consent, candidate sampling,
label collection and split strategy before fitting. The data steward should
keep the test labels under independent control. Use the [steward import and evaluation protocol](../evaluation/protocol.md).
Training now requires a separate development-only export containing train and
validation. The full sealed release stays with the evaluator. Each manifest
includes development_only and release_sha256. Protocol v2 also requires the
screened panel, screening digest and split-level skip and unsure totals.
Only the steward receives test counts and overall exclusion totals. Previous
exports cannot establish the two separate consent decisions. Reimport from
approved sources before fitting. A fingerprint of the study,
development payload and split membership binds frozen checkpoints to this
release. Earlier combined files can be inspected with ml.prepare_dataset
but cannot be used directly for fitting. Access controls remain operational.

JSONL records have fields:

| Field | Contract |
|---|---|
| student_id | Study pseudonym, 8–80 alphanumeric/underscore/hyphen |
| split | train, validation, or test, preassigned by study steward |
| profile | Existing StudentProfile schema, at least one usable positive input |
| judgments | List of occupation_id (catalogue SOC code) and relevant (integer 0 or 1) |

Each student has a single record and at least one explicit positive and negative
judgment; unjudged pairs are omitted, never treated as negatives. Each required split
must be nonempty, and validation/test judged occupation IDs must be observed
in training. Duplicate student or occupation judgments, unknown occupations,
invalid labels and incompatible source digests fail closed.

A separate study JSON manifest requires schema_version =
`student-career-judgment-v1`, dataset_sha256, catalogue_generation (both
64-character lower-case hex), source (documentary description), label_protocol
(study method), permissions_confirmed, deidentified_confirmed and
independent_splits_confirmed (true). These attestations are necessary but
do not independently prove that consent or study quality is adequate.
Keep both inputs outside Git, e.g. under ignored private/. No actual dataset
or example labels are distributed.

```bash
python -m ml.prepare_dataset --development --dataset private/development/judgments.jsonl --study private/development/study.json
python -m ml.train --dataset private/development/judgments.jsonl --study private/development/study.json --output artifacts/gcn-gmf-run1
python -m ml.infer --research-only --artifact-dir artifacts/gcn-gmf-run1 --profile private/profile.json
```

Only run training when the study is actually authorized. Defaults: 20 epochs,
batch size 128, learning rate .001, seed 42. Artifacts are ignored and include
a weights-only checkpoint, SHA-256, graph/index fingerprints, split digests,
hyperparameters, library versions, validation loss/metrics and fusion weight.
No raw profiles, IDs or per-student outputs are written by training.
Treat checkpoints and aggregate item rates as sensitive research assets.
Local inference prints at most 10 experimental scores for train-observed
careers; it does not save the input or serve a user-facing endpoint.

## Evaluation

Use [evaluation.compare](../evaluation/protocol.md) for the seven-method
comparison and its independent student-level protocol. The narrower
evaluation.run_metrics remains a steward-only diagnostic for Recall and
NDCG against the item-rate and public concept cosine baselines. Do not
use the diagnostic for model selection. No approved study, trained weights
or measured relevance results are available.
