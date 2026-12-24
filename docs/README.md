# Career Compass study guide

**CC-SK4 is the deployed recommendation method.** Start with the first four readings. The SCIBS questionnaire, profile blend and experimental candidates have separate tasks and results.

## What to study

| Order | Read | Be able to explain |
|---|---|---|
| 1 | [Objectives and workflow](../README.md) and [current status](implementation_status.md) | How a student can begin without an account, résumé, work experience or questionnaire |
| 2 | [Authoritative architecture and methodology](primary_methodology.md) | Training versus inference, Word2Vec, TransE, student pooling, personalized relation attention, GMF, joint fusion, normalization and evidence |
| 3 | [Numerical walkthrough](primary_methodology.md#numerical-review) and [recorded trace](skill_model/primary_trace.json) | How one occupation receives a score and why it is not a confidence percentage |
| 4 | [Behavior audit](skill_model/behavior.md) and [SK9 decision](skill_model/sk9/README.md) | Why an activity can lose to preparation, why stronger intent matching failed adoption and why catalogue recovery cannot validate suitability |
| 5 | [Source graph](primary_methodology.md#graph-lineage), [base import](occupation_import.md), [overlay](skill_model/sk4/README.md#versioned-occupational-graph) and [reuse](reuse.md) | Which facts can be attributed to O*NET, what is missing and why the graph exceeds the ranking panel |
| 6 | [Service boundaries](architecture.md), [résumé review](resumes.md), [concept mapping](skill_normalization.md) and [accounts](accounts.md) | Confirmation, provenance, optional persistence, consent and deletion |
| 7 | [Retrieval](evidence_retrieval.md), [Gemini](gemini.md), [gap analysis](skill_gaps.md) and [plans](learning_plans.md) | How citations are validated, what stays available during an outage and why an unmentioned skill is unknown |
| 8 | [Installation](../README.md#installation), [asset restoration](skill_model/restore.md), [supervisor script](professor_demo.md#three-minute-primary-demonstration) and [verification](verification.md) | How to run the offline demonstration and identify its prerequisites |
| 9 | [Dissertation](dissertation.md), [figure register](figures/README.md) and [viva](viva.md) | Present the deployed model first. Identify historical figures by study and avoid comparing different targets as one leaderboard |

## Repository map

| Location | Responsibility |
|---|---|
| [frontend/src](../frontend/src) | React UI. [ResultsPage](../frontend/src/pages/ResultsPage.tsx) selects the [skills view](../frontend/src/pages/SkillResults.tsx) for ordinary matching. Research lab is loaded separately |
| [backend/app](../backend/app) | [Routes](../backend/app/routes/recommendations.py), [skills ranking](../backend/app/services/ranking/skills.py), [reviewed context](../backend/app/services/context_rank.py) and [score inspection](../backend/app/services/ranking/inspection.py) |
| [ml](../ml) | Shared inference code and isolated study modules. [SK1 network](../ml/skills/model.py) and [SK3 evidence](../ml/sk3/model.py) are runtime dependencies. Keep their package locations |
| [scripts](../scripts) | Local launcher, graph and evidence construction, asset allowlist and offline tools |
| [evaluation](../evaluation) | Frozen verification, public diagnostics and separately governed [study protocol](../evaluation/protocol.md). [Backend](../backend/tests) and [browser](../frontend/tests) regressions are separate |
| [data](../data/README.md), [storage](../storage/README.md), [artifacts](../artifacts/README.md) | Data policy, local indexes and local packages. Ignored private files and credentials stay outside Git |
| [docs](.) | [Cleanup report](file_audit.md), [release record](release.md), [historical milestone log](milestones.md) and the studies below |

For an exact checkout inventory run `git ls-files` at the root. For an exported ZIP use `unzip -Z1` with its filename. The ZIP comment identifies the source revision.

## Experiment index

Use the linked report for each study's protocol, results, limitations and reproduction commands. Run only the inference checks for a demonstration. Preserve frozen data and do not rerun training.

| Study | Implementation | Role today |
|---|---|---|
| [SCIBS original](../evaluation/scibs_results.md) and [development](scibs_dev/README.md) | [ml/scibs](../ml/scibs), [ml/scibs_dev](../ml/scibs_dev) | Historical interest prediction on a restricted panel. The original test remains sealed |
| [Joint study](methodology/joint/README.md), [supplement](methodology/joint/supplement.md) and [translated graph](methodology/joint/translation/README.md) | [ml/joint](../ml/joint) | Historical ordinal models and controls. The [translation utilities](../ml/joint/translation.py) also support occupational representations |
| [Occupation cold start](cold_start/README.md) and [profile-first policy](profile_guidance.md) | [ml/cold_start](../ml/cold_start), [comparison services](../backend/app/services/ranking) | Earlier experiments and explicitly selected comparisons |
| [SK1](skill_model/README.md) | [ml/skills](../ml/skills) | Frozen joint backbone |
| [SK2](skill_model/sk2/README.md) | [ml/sk2](../ml/sk2) | Offline optimization and shared verification utilities |
| [SK3](skill_model/sk3/README.md) | [ml/sk3](../ml/sk3) | Frozen gated evidence head |
| [SK4](skill_model/sk4/README.md) | [ml/sk4](../ml/sk4) and backend context service | Selected context cap and graph overlay for the active model |
| [SK5](skill_model/sk5/README.md) | [ml/sk5](../ml/sk5) | Offline learned context |
| [SK6](skill_model/sk6/README.md) | [ml/sk6](../ml/sk6) | Offline graph-generated GMF factors |
| [SK7](skill_model/sk7/README.md) | [ml/sk7](../ml/sk7) | Offline inductive occupation representations |
| [SK8](skill_model/sk8/README.md) | [ml/sk8](../ml/sk8) | Offline graded supervision |
| [SK9](skill_model/sk9/README.md) | [evaluation/sk9](../evaluation/sk9) | Offline calibration, intent and diversification. No fitted checkpoint |
