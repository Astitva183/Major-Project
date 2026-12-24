# Career Compass research demonstration and viva guide

**Archived research record.** Release and default-model descriptions below apply to the earlier study. For the current system use the [CC-SK4 specification](primary_methodology.md).

This guide covers the earlier application and historical models. Use the [final joint methodology](methodology_audit.md) and [supervisor demonstration](methodology/joint/supervisor.md) for academic review.

For the integrated walkthrough, run `.venv/bin/python -m scripts.start` and follow the [profile and method steps](../README.md#historical-interest-prediction-requirements). The lab adds numerical baselines, the graph-free control, archived metrics and architecture views. The two interfaces share scoring code and have independent input state.

On the prepared Mac, start the offline stack with `.venv/bin/python -m scripts.start --research`. Stop with Ctrl+C. The individual commands below are available for troubleshooting. See [current verification](verification.md) before enabling external generation.

## Submission claim

Career Compass supports undergraduate exploration using occupational evidence, optional profile and résumé inputs, skill comparisons and learning plans. Gemini can explain retrieved evidence separately from ranking. The [application diagram](architecture.md) and [guided student walkthrough](professor_demo.md) cover these features.

The research question is narrower. Can academic self-concept responses predict a new student's **reported interest** in a fixed occupation panel, and does occupational graph propagation add information beyond learned factors? We evaluated that question on SCIBS. The simulator illustrates the trained functions using fictional inputs. The student interface can display these experimental interest rankings. They cannot establish ability, hiring outcomes or career suitability.

## Rehearse locally

Prepare the [standard offline environment](professor_demo.md#reproduce-locally) including the pinned O*NET 31.0 catalogue and local MiniLM index. Use Python 3.12 from the project root. The research view loads separately. Its dashboard and interactive model walkthrough require no checkpoints, cloud access, research API or study files.

On the prepared project Mac the private bundle already exists. Start each command in its own terminal.

```bash
HF_HUB_OFFLINE=1 LLM_API_KEY='' LLM_MODEL='' .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.scibs_dev.demo serve
npm --prefix frontend run dev
```

Open [Research lab](http://127.0.0.1:5173/#research). Use fictional examples only. Keep all listeners on loopback. Stop each with Ctrl+C. For the production frontend build use `npm --prefix frontend run build` then `npm --prefix frontend run preview` on port 4173. The main backend runs its own copy of the predictor independently of the lab process.

### Four-minute review script

1. **0:00–0:45** Open Career exploration with a fictional profile from the [student demo](professor_demo.md). Show one attributable match and a learning resource. Explain that account storage is optional.
2. **0:45–1:35** Open Research lab. Point out the two different student groups. Ridge led the original test. Open Architecture comparisons and Training curves. Explain why selecting the peak validation epoch can make a score optimistic.
3. **1:35–2:25** Open Model walkthrough. Show three O*NET edges for Software Developers. Follow MiniLM inputs, GCN, GMF and fusion. The first view shows a public occupation example. Later views are model diagrams. Explain the matched control and the zero graph weight.
4. **2:25–3:40** Choose Try a simulation and Spatial thinker. Inspect Mathematics and change one negatively phrased item. Show the corresponding mean. Compare models and order by Ridge. Point out the O*NET code and six scores for the same occupation. Repeat with Language enthusiast. The occupation mean is constant for a given code, while the personalized predictions may change. Fusion and GMF agree by construction.
5. **3:40–4:00** Clear answers. Explain the next step of an independently approved cohort and the limit of provisional mappings.

### Demonstration questionnaire

The project uses newly written English prompts with ten repeated item roles in each of English, foreign languages, athletics, science, spatial reasoning and mathematics. In order, they cover past performance, usefulness, learning, perceived inability, work utility, peer comparison, boredom, ease, importance and enjoyment. This is original demonstration wording, with no independent psychometric review or claim of equivalence to the published instrument. The [reuse record](../evaluation/acquisition.md) covers exploratory analysis. It does not establish permission for participant recruitment or reproduction of a separate survey.

All 60 raw answers are required. Agreement ranges from 1 (completely false) to 7 (completely true). Positions 4 and 7 of every block use 8 minus the raw answer. Average the ten keyed scores per block. The archive already stores keyed values, so replay never reverses them again. Training checks matched all 1,219 observed composites. The six model columns are mathematics, spatial reasoning, English, science, foreign languages and athletics. The GMF additionally uses the keyed items in questionnaire order. Each set uses its own training means, population standard deviations and appended missing indicators. Complete demo inputs have zero missing indicators.

The presets are deliberately simple fictional scenarios. Each uses constant keyed values within a domain to make scoring easy to check. They are neither participant responses nor evaluation data. No answers, accounts, résumé content or model weights enter the dashboard. The browser holds the simulation in memory, clears stale predictions on edits and discards it when leaving the lab. Within the lab, only Compare models sends 60 integers to the loopback service. It omits cookies and does not invoke a provider. Local origin checks protect the demonstration. Deployment would require authentication.

## Methodology and result record

| Experiment | Student boundary | Interpretation |
|---|---|---|
| [Original study at 70be67d](../evaluation/scibs_results.md) | 204 train, 43 validation, 44 held out | Ridge led test NDCG@10 at 0.5830 (student bootstrap 95% interval 0.5127–0.6399). GMF and fusion each reached 0.5582. |
| [Development sweep at e21685c](scibs_dev/README.md) | Same 204 train and 43 validation only | Across three seeds, GMF with both input sets reached 0.6572 validation NDCG@10. Centered GCN reached 0.6527 and its graph-free counterpart 0.6517. |
| Frozen simulator | Fictional complete inputs only | Seed 42 predictions over 48 occupations. No labels, quality scores or new evaluation. |

Of 292 source respondents, one repeated modeled vector was collapsed before splitting. The 48 provisional mappings exclude 34 of the original 82 jobs. Only observed ratings enter metrics. For each student NDCG discounts later ranks and uses rating minus one as gain. MAE and RMSE give absolute and quadratic error summaries in rating units. Average student metrics with equal weight. See the linked tables for all metrics, baseline choices and uncertainty. Timings are local warm measurements under the specified benchmark conditions. They exclude UI requests and service startup.

The ordinal head estimates four ordered exceedance probabilities. The expected rating equals one plus their sum. Combined GCN training averaged ordinal and pairwise preference loss. Both fusion rules selected a GMF-only endpoint. The graph-free control retains the same projections, residual path, factors and bias with identity propagation. Its near-tie and mixed seed differences make a distinct graph benefit uncertain. Repeated validation, small sample size, low ratings, potentially overlapping academic and interest constructs, self-report, provisional mappings and a fixed job set limit interpretation. No evidence establishes generalization to a new institution or geography.

## Frozen reproducibility contract

The [manifest](../ml/scibs_dev/freeze.json) pins development and graph identities, model arguments, pre-update loss at each selected epoch, seed, ridge penalty, fusion endpoint and the private safetensors digest. All nine selected states, preprocessing and baselines are stored locally in one owner-only file. The display uses the first original seed consistently, with no ranking-based seed selection. Keep all seeds for a future prespecified replication.

| Configuration | Seed 42 | Seed 73 | Seed 101 |
|---|---:|---:|---:|
| GMF with both input sets | 30 | 25 | 23 |
| Centered GCN with combined loss | 52 | 46 | 55 |
| Matched graph-free control | 36 | 45 | 54 |

Only an authorized custodian rebuilding in a clean private workspace needs the following procedure. Use the [recorded development environment](scibs_dev/README.md) with PyTorch 2.10.0, PyG 2.8.1, safetensors 0.8.0 and the same CPU setup. The private inputs are the existing pinned development JSON and extracted source under `private/neo-lab/scibs`. The questionnaire join checks the original release hash and ID order, projecting only development predictors. The validation predictor sequence helps align the join. Only training rows supply fitted quantities. Never rerun split preparation, model selection or test evaluation.

```bash
.venv/bin/python -m pip install --no-build-isolation -e '.[training,embeddings]' defusedxml==0.7.1
HF_HUB_OFFLINE=1 .venv/bin/python -m ml.scibs_dev.demo replay
```

Replay uses deterministic single-threaded full-batch Adam and fixed epoch budgets. It checks the recorded losses and exact bundle digest before exclusive creation of `private/scibs-demo-v1.safetensors`. The service validates this digest and the public graph before loading cached occupation representations. Serving requires no raw participant files. Never distribute the bundle, raw files or private outputs with the submission.

* If replay refuses an existing file, use the prepared bundle. Keep the original experiment folders intact.
* If the graph, loss or bundle check fails, check catalogue generation, embeddings, platform and numerical package versions. Keep the pinned digests unchanged. Use the aggregate dashboard if the correct environment is unavailable.
* For connection errors check the research terminal and port 8011. Use the local Vite origins on 5173 or 4173. The simulator never substitutes an example response on failure.
* For regression verification stop the three services, set the Chrome and Playwright paths per [rehearsal instructions](professor_demo.md#rehearse-before-presenting) and run `RESEARCH_DEMO=1 bash frontend/tests/local.sh`. Without the flag the browser checks cover the static lab and unavailable-service case.

## Viva questions

**Why did ridge win the test while GMF leads validation?** Different models and respondents were involved. Ridge used penalty 1 in the original study. The development study searched many configurations and selected by validation ranking. The two numbers cannot establish a gain on independent data.

**What did the graph investigation reveal?** Occupation vectors became highly similar and original predictions tracked degree. Learned factors helped differentiate jobs. Removing messages from the optimized model had little consistent effect. This is a useful negative finding.

**Why retain fusion?** A weight of zero was a valid prespecified endpoint. Reporting it shows the search found no advantage in mixing branches. There is no extra learned signal at this endpoint.

**How is leakage controlled?** Students were separated before fitting, exact modeled duplicates grouped and scaling learned on training rows. Predictors exclude demographics, identifiers, job ratings and stereotypes. The original held-out partition remains closed.

**Can this be called an independent validation?** The original evaluation held out students within one dataset. The optimized candidates have development evidence only. Before a new study, secure approvals, independently review the instrument and mappings, register inclusion rules, sample size, endpoints, seed aggregation and comparisons, then evaluate the locked models on fresh respondents.

**What belongs in the submission?** Provide source, setup instructions, [diagrams](architecture.md), this guide, the two aggregate reports, [curves](scibs_dev/curves.svg), [parameter records](scibs_dev/parameters.csv), [verification](verification.md) and [deployment requirements](deployment.md). Keep live credentials and private artifacts off slides, screenshots and submission media.
