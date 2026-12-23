# SCIBS offline ordinal interest study

For further experiments follow the [development-only protocol and results](../docs/scibs_dev/README.md). Preserve the original private artifacts. Do not rerun preparation or final evaluation for development tuning.

**Exploratory run complete.** See the [measured results](scibs_results.md).
This study predicts self-reported occupation interest among unseen students.
No career suitability or production recommendation performance follows.
Documentary verification and independent mapping decisions remain required
for the formal route. See the [authorization record](acquisition.md).

## Documentation-only mapping

Use Python 3.12 with the existing [local catalogue and pinned MiniLM
index](../docs/semantic_graph_recommendations.md). From the repository root
activate the project environment. Install the training extra and defusedxml
(the latter is also in the résumé extra). No database, Gemini or web app runs.

```bash
python -m pip install -e '.[training,embeddings]' defusedxml==0.7.1
export HF_HUB_OFFLINE=1
source_dir=private/scibs
run_dir=private/scibs-audit
python -m ml.scibs map --source "$source_dir" --work "$run_dir"
```

Set source_dir to the actual private directory containing the JSR comparison
XLSX at top level and an extracted archive subdirectory with the SCIBS
dictionary and data file. The first stage reads only the two pinned XLSX
documents plus local public graph assets. A new output directory is preferred.
On this machine the audit has already been created. Use a fresh directory to
repeat it. The mapping command checks each proposed code has a usable edge in
the public GCN projection. It does not query a live Neo4j database.

- Dictionary sheet 1, variable positions 62–143 give 82 interest items.
  Each has the same ordered values from 1 (no interest) to 5 (highest interest).
  Match normalized job titles to the JSR comparison, sheet 1 rows 2–83.
  Three explicit aliases resolve spelling and wording. Never join respondents
  or use position to match the computing jobs.
- The [mapping rules](../ml/scibs/mapping.py) pin the source document hashes.
  The private mapping.json records original variable and job titles, source
  links, proposed code, current O*NET title, exclusions and catalogue generation.
  Crosswalk text referring to another job is resolved for collision detection.
  All four shared pairs are excluded, covering eight items. Examples include
  farmer/rancher and nutritionist/dietician. Also exclude unsupported
  specializations, mismatched roles such as dental assistant versus hygienist
  and missing single-code counterparts. No rating is replicated.
- The documentation-only run proposed **48** unique connected occupations and
  excluded **34**. These counts precede independent review. Have two reviewers
  work separately without ratings, using the questionnaire wording, definitions
  and current O*NET descriptions. Each fills a separate copy of blank-review.json
  as review1.json or review2.json. Supply the assigned reviewer pseudonym,
  keep the digest and all 82 keys, replace every REVIEW with the proposed
  code string if independently supported or JSON null otherwise. Exclusions
  must be null. Keep rationales separately. Reconcile before freezing. Remaining
  disagreements are dropped. At least ten distinct retained codes are needed.

## Exploratory reproduction

This opt-in path is restricted to the exact audited CSV and 48-code mapping
by SHA-256. The study owner confirmed reuse and explicitly requested a
provisional run. Use these flags only with actual authorization. No approval
manifest, documentary evidence or reviewer votes are created or inferred.
The default path still requires all formal checks. Do not reuse the formal
audit directory or copy exploratory checkpoints into it.

Use the environment above. Keep the original run and its lock intact. For
authorized reproduction use a fresh private directory and the exact source
layout. Keep the same commit and dependencies through final evaluation.
The shell commands below use Bash.

```bash
source_dir=private/neo-lab/scibs
run_dir=private/scibs-exploratory-reproduction
study=(--source "$source_dir" --work "$run_dir")
mode=(--exploratory --confirm-reuse)
python -m ml.scibs map "${study[@]}"
python -m ml.scibs prepare "${study[@]}" "${mode[@]}"
# Record the printed development_sha256 in DEVELOPMENT_SHA256.
python -m ml.scibs train "${study[@]}" "${mode[@]}" \
  --development-sha256 "$DEVELOPMENT_SHA256"
# Freeze the printed frozen_sha256 in FROZEN_SHA256 before a single final call.
python -m ml.scibs final "${study[@]}" "${mode[@]}" \
  --development-sha256 "$DEVELOPMENT_SHA256" --finalize-sha256 "$FROZEN_SHA256"
```

Preparation treats blank cells as missing, rejects repeated IDs and collapses
exact copies of the six inputs and mapped ratings including missing positions.
Keep the lowest numeric ID per group before the deterministic student split.
Full-file QA covers all 292 original records. The retained 291 vectors supply
one unit each. Unmapped responses never affect grouping. Hash checks, train-only
preprocessing, selection rules, exclusive final-use lock and reporting follow
the procedures below. The paired fusion-minus-ridge intervals bootstrap
within-student differences on the same defined outcomes. Reproduction on
the same test students provides no new independent sample.

The original ignored directory is `private/scibs-exploratory-v1/`.
Open `report.md` with `curves.svg` and `comparison.svg` in place. Do not
publish the private working directory.

## Documentation preflight

The following approval and custody requirements apply to the formal workflow.

After mapping, run this read-only check with the actual source and audit paths.

```bash
python -m ml.scibs preflight --source "$source_dir" --work "$run_dir"
```

This rebuilds the mapping from the pinned workbooks and catalogue and checks
it against mapping.json. A blocked run exits with status 1. Missing, empty or
symlinked gate inputs are identified by filename. The four required files are
approval.json, authorization.evidence, review1.json and review2.json.
The generated approval.schema.json and blank-review.json are instructions
for their respective authors. They cannot substitute for completed inputs.
When all inputs exist, the same authorization and reviewer checks used by
preparation must pass before an agreed code count is returned. CSV bytes and
held-out records are never read by preflight. Release digest verification
occurs during preparation. Keep the two reviewer decisions independent.

## Steward gate and custody

Do not open participant files or run preparation until the institutional
decision and the applicable reuse basis cover deidentified offline training,
testing and aggregate publication. Obtain missing-value codes, verify that
RespondentID identifies one person once and confirm the six supplied composites
preserve the 1–7 scale. Underlying questionnaire items use seven response levels.
The composite bounds are an assumption to check against scoring documentation.
A changed source, scale or approved use requires review before adapting code.

Store the genuine supporting document or evidence bundle as authorization.evidence
in the private work directory. Create approval.json using approval.schema.json.
The steward records the actual reuse basis and institutional decision, SHA-256
of evidence, approved CSV release and mapping.json, two distinct reviewer
pseudonyms, and the four affirmative checks for scope, deidentification, key
uniqueness and coding. Include the empty string in missing_tokens and only
confirmed additional sentinels. The software checks attestations and integrity.
It cannot establish permission, verify independent judgment or authenticate
the human signers. Keep all inputs and outputs on private, unsynced storage.

```bash
python -m ml.scibs prepare --source "$source_dir" --work "$run_dir"
```

This steward-only step verifies approval and both reviews **before** reading
the SCIBS CSV. UTF-8 with optional BOM, comma delimiter, unique headers and
ASCII numeric IDs are required. Invalid values, repeated IDs and repeated
six-feature plus 82-rating vectors stop preparation for adjudication. No
automatic deduplication. Numeric IDs are canonicalized before sorting by the
SHA-256 of scibs-v1/42/ followed by the ID. Cut after round(0.70 N) and
round(0.85 N). Membership is independent of the targets and input row order.
No ID enters either tensor file. Each mapped item and feature needs training
observations. Missing ratings remain masked.

Keep the original release and sealed.json under separate steward control.
The latter holds test tensors and aggregate full-release QA. Retain the
printed development digest independently. Give the training operator only
development.json, approved supporting materials, reviews, mapping and the
two documentation workbooks with their original relative layout. Use
separate access permissions. A private Git exclusion or checksum is not an
access control. Preregister one split and analysis. Do not re-seed on failure.

## Training and freeze

```bash
python -m ml.scibs train --source "$source_dir" --work "$run_dir" \
  --development-sha256 "$DEVELOPMENT_SHA256"
```

- Sole inputs are Math_SVI, Spatial_SVI, English_SVI, Science_SVI, ForLang_SVI
  and Athletic_SVI. Fit population means and scales on training students only.
  Use scale one for constants, mean imputation and six missing flags. Exclude
  demographics, stereotypes, spatial tests, IDs, job answers and job composites
  from the predictors. Self-concept does not verify possession of a skill.
- Baselines use the training rating mean per occupation and per-occupation
  ridge regression with unpenalized intercept, clipped to [1,5]. Select a
  shared penalty from 0.1, 1, 10, 100 by observed validation pair MSE.
- Reuse the [GCN and GMF](../docs/learned_models.md) with 12 input dimensions.
  Public graph message passing includes no respondent nodes. Each scalar
  interaction score becomes four ordered logits for rating greater than
  1, 2, 3 and 4 using learned positive softplus threshold gaps and centered
  cut points. Minimize observed pair threshold BCE. Expected rating is one
  plus the sum of the four exceedance probabilities.
- Deterministic single-thread CPU, seed 42, Adam with learning rate 0.01 and
  weight decay 0.0001, 60 full-batch epochs. Retain the first minimum validation
  BCE checkpoint separately per model. Select GCN logit weight from 0, .25,
  .5, .75, 1 by validation BCE with complementary GMF weight. First minimum
  wins. Endpoints are permitted and mean only one component contributes.
- Private outputs are ordinal.pt, curves.svg and frozen.json with split sizes,
  graph, code and package provenance, validation objectives and selection.
  Register the frozen digest externally before releasing the test data.
  The application and binary-study tools never load this checkpoint.

## Independent final evaluation

The steward verifies the preregistration and restores sealed.json only for
the following one-time operation on the frozen environment.

```bash
python -m ml.scibs final --source "$source_dir" --work "$run_dir" \
  --development-sha256 "$DEVELOPMENT_SHA256" --finalize-sha256 "$FROZEN_SHA256"
```

The final stage checks the two digests, graph, code, dependencies and weight
integrity, creates an exclusive opened.lock before reading held-out bytes and
checks their digest. Preserve this lock even if evaluation fails. Document any
recovery under independent oversight. Local files cannot prevent a custodian
from copying or deleting an experiment. Never select models on final output.

Report equal-student means. For each student all five methods score the same
panel, restricted for quality scoring to observed answers. Rank by descending
prediction then ascending O*NET code. Graded DCG uses gain rating minus one
and discount 1/log2(rank+1). Normalize against the best observed ordering.
Skip NDCG at each cutoff when fewer than K ratings exist or ideal gain is zero.
Compute MAE and RMSE within person then average over students with ratings.
This macro RMSE differs from pooled RMSE. Measure median of five warm CPU
calls per student after one warmup per method, including numeric transforms
where applicable, graph convolutions and output conversion, excluding loading,
sorting and transport. Report 95% percentile bootstrap intervals over students
(1,000 draws, seed 42) and effective counts. Undefined values remain absent
from means. One contributor gives no interval. These intervals condition on
the fitted model and single split.

Private report.json includes counts, duplicate checks, missingness, feature
statistics (min, median, max, mean, population SD), all-item and per-item
rating histograms, model configuration and aggregate metrics. The private report.md separates full-cohort
statistics and rating counts from mapped held-out outcomes. It includes selected
epochs and losses, ridge and fusion choices, intervals and links to curves.svg
and comparison.svg. Render these files together after final evaluation. Review small cells before releasing
any aggregates. Limitations include selection into the survey, ordinal scale
spacing assumptions for errors, mapping loss, self-report bias, unobserved
answers and fixed-career coverage. No real study output belongs in Git.
