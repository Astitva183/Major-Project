# SCIBS architecture experiments on development data

**The strongest validation ranking came from ordinal GMF with the 60 items and six composites.** Both fusion searches chose zero GCN weight. Learned occupation factors helped the GCN rank occupations, but the matched controls give little evidence that the graph itself explains the improvement.

This exploratory study predicts self-reported interest on a 1–5 scale. It uses owner-confirmed reuse and 48 provisional occupation mappings under the [original study conditions](../../evaluation/scibs.md). The test partition and results from `70be67d` remain frozen. No production scorer, model registry or application setting changed.

## Measured validation results

| Method | NDCG@5 | NDCG@10 | MAE | RMSE |
|---|---:|---:|---:|---:|
| Occupation mean | 0.5370 | 0.5634 | 0.8615 | 1.0735 |
| Ridge, six composites, penalty 0.1 | 0.6170 | 0.6410 | 0.7812 | 1.0000 |
| Original GCN | 0.1328 | 0.1937 | 0.9171 | 1.1308 |
| Original GMF | 0.6112 | 0.6367 | 0.7893 | 1.0004 |
| GCN, centered, combined loss | 0.6318 | 0.6527 | 0.7661 | 0.9945 |
| Matched graph-free control | 0.6372 | 0.6517 | 0.7697 | 0.9970 |
| GMF, six composites | 0.6107 | 0.6432 | 0.7817 | 0.9942 |
| GMF, items and composites / selected fusion | 0.6260 | 0.6572 | 0.7763 | 0.9960 |

![Validation ranking across configurations](comparison.svg)

See the [complete comparison including unsuccessful runs and fusion weights](sweep.md) and [144 per-seed configurations and measurements](parameters.csv). The reference networks use the original single-seed training procedure. New neural results average three separately selected checkpoints. The GCN reference comparison changes multiple factors including checkpoint selection. Use the matched ablations below for attribution.

## Data boundary and scoring audit

The runner accepts only the pinned development artifact, with 204 training and 43 validation students and 9,763 and 2,056 observed ratings respectively. It verifies the release, mapping, mode and catalogue generation. The development file supplies all outcomes. There is no test or finalization option.

For the item comparison the runner hashes the original source CSV as bytes and uses IDs to restore the original deterministic order. It extracts only academic predictors from the first 248 rows in that order, including one previously collapsed duplicate. Removing either matching duplicate yields the identical item sequence and reproduces the complete 247-row development composite sequence. The join fails if removal is ambiguous in predictor space or could involve the end of the prefix. No questionnaire fields from the remaining rows or career responses from the source CSV enter the analysis. IDs, demographics, stereotypes and interest-derived features are excluded from student inputs.

The pinned codebook gives six ten-item blocks in English, foreign language, athletics, science, spatial and mathematics order. Within each block prompts 4 and 7 already have reversed response anchors. All 1,219 observed training composites agreed with available-item means. Counting paired missing values, 1,220 of 1,224 matched versus 158 after reversing those prompts again. We retained the supplied coding and original composite missingness. There were 86 missing training item cells and 9 in validation. Each feature uses its training mean for imputation and training population SD for scaling (unit fallback), with a missing indicator. Input widths are 12, 120 and 132. Some academic utility prompts may reflect interests, and the composites summarize the same items. The combined input adds redundancy and changes regularization.

## Why the original GCN struggled

* The public graph has 1,142 nodes and 39,540 undirected edges. All 48 surveyed occupations had distinct neighborhoods with 7–66 neighbors and mean pairwise Jaccard overlap 0.4410. Isolation does not explain the failure.
* Concept embedding minimum norm was approximately one. Mean cosine was 0.2377 within concept types and 0.1924 across types. This checks basic variation only. Occupation neighbor centroids already averaged 0.9167 cosine. The original fitted GCN reached 0.9992 after the first ReLU and 0.9996 after layer two. This is consistent with oversmoothing, with substantial compression already present at layer one.
* Mean within-student score SD was 0.0701. Across occupations the SD of mean predictions was 0.0700 versus 0.3307 for training means. Mean validation predictions correlated −0.9853 with degree and −0.3040 with training means, while training means correlated +0.2787 with degree. This suggests a strong dependence on connectivity. It does not establish causality.
* Overall signed error of +0.0036 concealed mean absolute occupation bias of 0.3358 versus 0.1644 for original GMF. This bias measure averages the absolute mean residual for each occupation. The CSV also records mean within-student score SD as spread.

## Experimental design

The reference fit uses seed 42 and validation ordinal loss over 60 epochs. The development sweep expanded from 34 to 44 to 48 configurations as controls were added. Shared configuration records reproduced across runs. For each configuration and seed (42, 73, 101), select the first highest validation NDCG@10 with 30 epochs of patience and a 140-epoch cap unless varied. Select each family by mean peak NDCG@10. The CSV distinguishes budget, selected epoch and actual stop. All training uses CPU. New networks use full-batch Adam with default learning rate 0.01 and weight decay 0.0001.

The full GCN uses symmetric normalization with self-loops, two width-32 layers, a residual connection, dropout 0.1, a 64-hidden-unit student MLP, learned occupation vectors and a bias initialized from training occupation means. Centering subtracts the surveyed mean graph vector before adding learned factors. GMF uses a linear student projection and learned occupation factors and bias. Both score elementwise interactions with a linear head and ordered thresholds. Expected ratings sum four cumulative probabilities plus one.

Ordinal loss uses observed threshold binary cross-entropy. Pairwise logistic loss counts every strictly ordered observed occupation pair once per student, excluding ties. Combined loss averages the two losses equally. Ranking uses observed candidates, stable catalogue code order for ties, gain equal to rating minus one and logarithmic discounts. All 43 students qualified at both cutoffs with enough ratings and positive ideal gain. MAE and RMSE are computed per student then averaged, as are ranking metrics.

![Training and validation curves](curves.svg)

Training loss precedes each update with dropout active where configured. Validation loss and ranking follow the update in evaluation mode. Compare losses within a common objective.

## Controlled findings

* **Depth and factors.** Plain one-, two- and three-layer NDCG@10 was 0.5702, 0.2877 and 0.2037. Centering alone reached 0.3420. Adding only residuals, occupation bias or factors to two layers reached 0.5670, 0.5731 and 0.6408 respectively. Removing factors from the full model reduced 0.6418 to 0.6043. Removing residuals gave 0.6415 and removing bias gave 0.6429.
* **Optimization.** Widths 16 and 64 gave 0.6417 and 0.6445. Dropout 0 and 0.4 gave 0.6393 and 0.6388. Learning rates 0.003 and 0.03 gave 0.6393 and 0.6370. Zero decay gave 0.6436 and decay 0.005 fell to 0.5677. Extending full training to 240 epochs retained the same peaks at 75, 45 and 66. Mean fixed-epoch NDCG@10 at epochs 10, 30, 60, 120 and 240 was 0.5891, 0.6099, 0.6320, 0.6271 and 0.6157. Longer training did not sustain the peak.
* **Objectives.** Full GCN rose from 0.6418 to 0.6467 with pairwise loss and 0.6499 with combined loss. Pairwise MAE worsened from 0.7758 to 0.9189. Six-composite GMF followed a similar pattern with 0.6432, 0.6516 and 0.6520 and pairwise MAE of 0.8810. Ranking alone weakly constrains absolute ratings.
* **Graph contribution.** The centered combined GCN peaked at epochs 52, 46 and 55. Keeping identical trainable layers and replacing propagation with identity gave 0.6517 versus 0.6527 with edges. The graph lost on seed 42 and won on the other two. Removing semantic coordinates gave 0.6512, permuting them within concept types gave 0.6515 and reassigning occupation neighborhoods gave 0.6515. Permutations used one fixed seed (481). In the full ordinal model even shuffled and reassigned controls exceeded the public graph (0.6431 and 0.6437 versus 0.6418).
* **Questionnaire and GMF.** For six, items and both, ordinal GMF scored 0.6432, 0.6441 and 0.6572. Both peaked at epochs 30, 25 and 23. An MLP reduced the combined-input score to 0.6334 and combined loss gave 0.6541. With six inputs a width-16 GMF scored 0.6410. Full ordinal GCN scored 0.6418, 0.6362 and 0.6379 across the three feature sets. Best ridge scores were 0.6410, 0.6376 and 0.6375. The item benefit was model-dependent.
* **Fusion.** Pairing the selected branches by seed, we varied GCN weight from 0 to 1 by 0.1, mixing either threshold logits or expected ratings. The best interior blend was 0.6542 at 90% GCN on logits. Both searches selected GMF alone. The endpoint duplicates its predictions.

## Inference measurements

For seed 42 on Darwin arm64, median warm single-student latency across 43 preprocessed rows fell from 0.6627 to 0.0170 ms for full GCN logits with cached occupation vectors. Selected fusion fell from 0.6685 to 0.0182 ms by skipping GCN and caching the active branch. Standalone GMF logits showed no benefit (0.01175 to 0.01188 ms). The cache belongs to a frozen evaluation snapshot. Rebuild it after training. Full-batch outputs were checked for exact equality before timing. These local timings exclude preprocessing, cache construction, startup and network overhead.

## Reproduction and interpretation

Use the [offline training setup](../../evaluation/scibs.md) with the existing O*NET 31.0 generation, local MiniLM index, authorized extracted source and original private development file. The latter must match SHA-256 `8a2a4135172003f9bea449bf252525162c93c07f0501394425af156911059c5a`. Leave the original experiment directory unchanged. The recorded environment used Python 3.12.16, PyTorch 2.10.0 and PyG 2.8.1. From the repository root use a fresh private output directory.

```bash
export HF_HUB_OFFLINE=1
.venv/bin/python -m ml.scibs_dev.experiment --source private/neo-lab/scibs --out private/scibs-dev-repeat
.venv/bin/python -m ml.scibs_dev.charts --run private/scibs-dev-repeat
```

The recorded run used private/scibs-dev-v3. Setup, diagnostics, curves, timings and selection records stay private. Only aggregate tables and SVGs are published. Checkpoints remain in memory.

Repeated selection on 43 students makes these estimates optimistic. Seeds measure initialization sensitivity and share the same respondents. Neither small differences nor the selected configuration establish generalization or career suitability. Freeze a candidate and matched controls before collecting an independently authorized fresh cohort with reviewed mappings. Keep the earlier test partition closed.
