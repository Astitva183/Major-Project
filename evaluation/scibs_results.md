# Predicting reported occupation interest from academic self-concepts

## Exploratory findings

Ridge regression had the highest average graded ranking scores and the
lowest average prediction errors on this split. Validation selected pure
GMF at the endpoint of the fusion grid. The experiment therefore provides
no evidence of an advantage from adding the GCN to GMF for this panel.
These results concern interest ratings for previously unseen respondents
on a fixed set of jobs. They cannot establish career suitability or the
quality of Career Compass recommendations.

The project owner explicitly confirmed dataset reuse authorization for the
exploratory experiment. No independent permission check, institutional
decision or reviewer sign-off is represented here. The [source record](acquisition.md)
and [protocol](scibs.md) describe the separate formal route.

## Sample and mapping

The supplied SCIBS CSV had 292 records, 292 distinct respondent IDs and
no identical full rows. Of 23,944 possible responses to the 82 jobs, 23,876
were observed. Counts for levels 1 through 5 were 13,549, 5,329, 1,896,
1,865 and 1,237, respectively. The 68 blank ratings affected 49 respondents.
Five blank predictor values affected four respondents. Treating blanks as
missing was an analysis assumption. All other observed values passed range
checks. The concentration at the bottom of the scale makes an unpersonalized
occupation baseline particularly useful.

| Self-concept | Observed | Mean | Population SD | Median | Range |
|---|---:|---:|---:|---:|---:|
| Mathematics | 292 | 4.627 | 1.482 | 4.700 | 1–7 |
| Spatial | 290 | 5.000 | 1.002 | 5.000 | 1.4–7 |
| English | 292 | 5.180 | 1.104 | 5.300 | 2.1–7 |
| Science | 292 | 4.680 | 1.474 | 4.700 | 1–7 |
| Foreign language | 290 | 4.345 | 1.423 | 4.300 | 1–7 |
| Athletic | 291 | 5.099 | 1.388 | 5.222 | 1.2–7 |

The provisional crosswalk retained 48 unique, connected O*NET 31.0 codes
and excluded 34 ambiguous, shared or unsupported mappings. No independent
reviewer validated the retained links. The descriptive counts above include
the original 82 items and precede duplicate handling. They were available
before splitting. They were never used to fit the transformations or models.

Two IDs shared one exact vector across all six predictors and the 82 responses.
Their complete records differed, so the underlying identity question remains
unresolved. Before splitting, group exact matches on the six predictors and
48 retained responses including missing positions. Give each group one vote
by keeping its lowest numeric ID. This collapsed one record. It prevents an
identical modeled example crossing splits or receiving double weight, at the
cost of potentially dropping a distinct respondent. No raw file was modified.

| Partition | Analysis units | Observed ratings | Blanks |
|---|---:|---:|---:|
| Training | 204 | 9,763 | 29 |
| Validation | 43 | 2,056 | 8 |
| Held-out test | 44 | 2,109 | 3 |

The 291 representatives were ordered by the fixed seeded ID hash and assigned
at the rounded 70% and 85% boundaries. Only training observations supplied
means, standard deviations, imputation values and occupation baselines. Models
saw the six standardized values and six missingness indicators. IDs, job-derived
features, demographic variables, spatial tests and stereotypes were excluded.
All methods used the same observed candidates per test student.

## Validation and freeze

The public graph projection contained 1,142 nodes and 39,540 undirected edges.
The GCN used two graph layers (388 to 64 to 32), dropout 0.1 and a 12 to 64
to 32 student projection. GMF used a 12 to 32 student projection and learned
32-dimensional occupation factors. Each used an elementwise interaction and
a scalar score with ordered thresholds. Both used full-batch Adam, learning
rate 0.01, weight decay 0.0001, seed 42 and 60 epochs. The objective averaged
binary cross-entropy across four cumulative thresholds of observed ratings.

| Model | Selected epoch | Training BCE | Validation BCE |
|---|---:|---:|---:|
| GCN | 60 | 0.42777 | 0.45305 |
| GMF | 60 | 0.37259 | 0.39581 |

Both minima were at the epoch budget. Convergence beyond that budget was
not tested. Ridge used an unpenalized intercept, one fit per occupation and
clipping to 1–5. Penalties 0.1, 1, 10 and 100 gave validation MSE 1.07493,
1.07381, 1.07448 and 1.09346. The selected penalty was **1**.

| GCN logit weight | GMF logit weight | Validation BCE |
|---:|---:|---:|
| 0 | 1 | 0.39581 |
| 0.25 | 0.75 | 0.39768 |
| 0.50 | 0.50 | 0.40739 |
| 0.75 | 0.25 | 0.42564 |
| 1 | 0 | 0.45305 |

Selection minimized validation loss. No test score influenced checkpoint,
regularization or weight selection. A deterministic second fit matched all
parameters, baseline coefficients, preprocessing, selections and curves before
the single final evaluation. The test split was held out within the same
project and cohort. There was no external replication or independent operator.

## Held-out comparison

Entries give equal-student means and 95% percentile bootstrap intervals
(1,000 resamples of 44 students, seed 42). All 44 contributed to every metric.
Graded NDCG uses rating minus one as gain, logarithmic rank discounts and
ascending O*NET code to break prediction ties. Errors use rating units,
with RMSE computed per student before averaging. The paired row subtracts
ridge from fusion within each student before resampling. Differences use
unrounded values.

| Method | NDCG@5 ↑ | NDCG@10 ↑ |
|---|---:|---:|
| Occupation mean | 0.5503 [0.4882, 0.6143] | 0.5583 [0.5088, 0.6087] |
| Ridge | 0.5609 [0.4796, 0.6270] | 0.5830 [0.5127, 0.6399] |
| GCN | 0.1906 [0.1242, 0.2651] | 0.2467 [0.1791, 0.3200] |
| GMF | 0.5139 [0.4339, 0.5847] | 0.5582 [0.4961, 0.6212] |
| GCN–GMF fusion | 0.5139 [0.4339, 0.5847] | 0.5582 [0.4961, 0.6212] |
| Fusion minus ridge | -0.0470 [-0.0772, -0.0168] | -0.0248 [-0.0491, -0.0009] |

| Method | MAE ↓ | RMSE ↓ |
|---|---:|---:|
| Occupation mean | 0.8787 [0.8310, 0.9370] | 1.1034 [1.0346, 1.1760] |
| Ridge | 0.8604 [0.7991, 0.9246] | 1.0887 [1.0143, 1.1660] |
| GCN | 0.9044 [0.8360, 0.9756] | 1.1416 [1.0529, 1.2365] |
| GMF | 0.8776 [0.8156, 0.9427] | 1.0978 [1.0255, 1.1746] |
| GCN–GMF fusion | 0.8776 [0.8156, 0.9427] | 1.0978 [1.0255, 1.1746] |
| Fusion minus ridge | 0.0172 [0.0108, 0.0243] | 0.0092 [0.0027, 0.0163] |

| Method | Warm latency in milliseconds ↓ |
|---|---:|
| Occupation mean | 0.0011 [0.0011, 0.0012] |
| Ridge | 0.0058 [0.0057, 0.0059] |
| GCN | 9.0155 [8.9062, 9.1565] |
| GMF | 0.0232 [0.0231, 0.0233] |
| GCN–GMF fusion | 13.8051 [13.1635, 14.4370] |

The NDCG@10 difference for fusion minus ridge was −0.0248. The paired
interval narrowly excluded zero. With four exploratory contrasts, no
multiplicity adjustment, one split and 44 test respondents, the direction
is more informative than a claim of general superiority. The intervals
condition on this training run and provisional panel. They omit uncertainty
from remapping, retraining or changing the student population.

Warm latency is the mean of per-student medians over five CPU calls after
warmup. It includes scoring all 48 jobs and conversion to a list. Loading,
network time and sorting are excluded. GCN recomputed graph representations
per student. Fusion executed both branches even at zero GCN weight, explaining
why its cost differs from GMF despite identical scores. Times are local
implementation measurements and are sensitive to machine load.

This study assumes numeric spacing for prediction errors and graded gain.
Missing answers could be informative. Unseen occupations, actual career
choices, qualifications, subgroup robustness and long-term outcomes were
not evaluated. A confirmatory study should independently review the crosswalk,
resolve respondent uniqueness with the steward and use untouched participants.
Keep this test partition closed for further model selection.

## Reproduction record

Follow the [exploratory commands](scibs.md#exploratory-reproduction). The
run used macOS arm64, Python 3.12.16, PyTorch 2.10.0, PyG 2.8.1, NumPy 2.5.5
and one deterministic CPU thread. The public catalogue generation was
`9cbedaf6d58a7e1df82a9f61e0416ccbfb9197aaf99f3dbad4695c2ac515b5bd`.
The frozen manifest SHA-256 was
`4d005246c078baa5d0f2b2074843ba18b7c9c6bb2b1203b79d0bf71cbb815e94`.
Private artifacts include the test-use lock, checkpoint, split files,
machine-readable results and Markdown report with loss and comparison plots.
Only aggregate findings are reproduced here.
