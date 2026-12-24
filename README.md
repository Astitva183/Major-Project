# Career Compass

[Integration and behavior audit](docs/skill_model/behavior.md) · [Verification status](docs/verification.md) · [Source and demo restoration](docs/skill_model/restore.md). The frozen SK4 ranking is unchanged. Live Gemini availability remains unresolved. Use offline replay for a dependable demonstration.

**Start with the [deployed methodology](docs/primary_methodology.md)** for the two data-flow diagrams, KGIMCS equation comparison, checkpoint provenance, numerical walkthrough and verification limits. Select **Inspect score calculation** on a match or run `.venv/bin/python -m evaluation.primary_trace` with the prepared SK4 assets.

[CC-SK8](docs/skill_model/sk8/README.md) tested multiple plausible occupations per constructed profile. It fell behind the matched SK7 refit on hidden activity recovery. SK4 stays in service.

**Career Compass uses CC-SK4.** Confirm skills manually or from a locally reviewed résumé. Optionally confirm study areas, knowledge or career direction. The frozen CC-SK3 GCN–GMF score receives one bounded adjustment from verified O*NET knowledge and task relationships. No academic questionnaire is required.

[CC-SK7 research](docs/skill_model/sk7/README.md) scored occupations excluded from both graph and recommendation training. The joint model missed its promotion thresholds and remains offline.

[CC-SK6 research findings](docs/skill_model/sk6/README.md) show how graph-generated occupation factors improved standalone GMF for occupations without positive training examples. The joint model missed its adoption thresholds. CC-SK4 remains the application default.

[CC-SK5 research findings](docs/skill_model/sk5/README.md) explain why the context-conditioned neural candidate was evaluated offline and CC-SK4 retained.

[Current methodology](docs/skill_model/sk4/README.md) · [Results](docs/skill_model/sk4/tables.md) · [Worked example](docs/skill_model/sk4/workflow.json) · [Supervisor demonstration](docs/skill_model/sk4/README.md#demonstration) · [Restore the local assets](docs/skill_model/restore.md)

On 408 constructed public occupational queries, mean reviewed context support at five rose from .39354 to .67836. Skill support moved from .77010 to .76777. The test uses visible facts and does not validate real student suitability. Without reviewed context, ordinary scores match SK3. The source ZIP requires the separate local runtime pack.

## Historical academic research only

The frozen `joint_kg_weighted` component uses Word2Vec-initialized TransE, two student-conditioned Sum layers, equal graph and GMF interaction weights and an ordinal head. It receives six academic means and no résumé features.

**Why this interest component?** It demonstrates the paper’s weighted vector fusion directly. On 43 reused development students it scored 0.63629 mean NDCG@10 across three seeds, below concatenated Sum (0.64351) and the matched MiniLM joint model (0.64423). This is a methodology choice. The [full comparison](docs/methodology/joint/translation/results.md) preserves every outcome. Graph training withheld positive links but could sample them as negatives. The original 44-student test covered earlier models only.

[One-hop controls](docs/methodology/joint/supplement.md), the [inductive occupation study](docs/cold_start/README.md) and [previous audit](docs/final_audit.md) remain research records. The optional neural component has learned job factors and cannot score new occupations without a compatible refit.

## Student workflow

Explore occupations from any discipline, inspect source evidence, compare skills and plan what to learn. Browsing and exploration work without an account, résumé or employment history. Choose Research comparisons to inspect isolated predictions or inspect the experiments in Research lab. Neither workflow certifies suitability, hiring prospects or entry eligibility.

[Setup](#installation) · [Start](#start-and-stop) · [Methodology](docs/skill_model/sk4/README.md) · [Dissertation](docs/dissertation.md) · [Figure register](docs/figures/README.md) · [Demonstration and viva](docs/viva.md) · [Verification](docs/verification.md) · [Deployment gates](docs/deployment.md)

[SK1 historical training curves](docs/skill_model/comparison.svg) · [SK2 optimization study](docs/skill_model/sk2/README.md)

## Architecture and technology

[Primary data-flow diagram](docs/skill_model/sk4/README.md#data-flow)

| Layer | Technology and behavior |
|---|---|
| Student UI | React 19, TypeScript, Vite, responsive forms, explicit consent and source inspection |
| Local API | Python, FastAPI, Pydantic, validated requests, no-store responses and optional isolated PDF/DOCX parsing |
| Ranking | CC-SK4, Word2Vec and TransE features, student-conditioned GCN and GMF, standardized neural logit plus gated graph evidence and bounded context support |
| Evidence | [MiniLM and ChromaDB vector retrieval](docs/evidence_retrieval.md) over verified O*NET facts. Gemini can select evidence after consent. Neo4j is outside the retrieval path |
| Accounts | SQLite, Argon2id, session cookies, owner-scoped records, consent withdrawal and deletion |
| Research | Joint inference in the API and historical models with a separate loopback simulator, PyTorch, PyG, safetensors, ordinal prediction and numerical baselines |
| Graph lab | Optional Neo4j Community import and Cypher verification. The application uses the in-memory projection |

See [architecture and data boundaries](docs/architecture.md), [database schema](docs/figures/schema.sql) and [project file index](docs/repository_tree.txt). The main implementation lives under `frontend/src`, `backend/app`, `scripts`, `ml` and `evaluation`.

## Installation

Use Python 3.12, Node 22.12+ on a supported Vite line, npm and a local browser. The Apple Silicon release check used Python 3.12.16 and Node 26.15.0. Run commands from the repository root. The first installation and encoder download require internet access.

```bash
git clone https://github.com/navadeep-17/Major-Project.git
cd Major-Project
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
npm --prefix frontend ci --no-audit --no-fund
```

This core setup runs profile validation, accounts, the static research dashboard and the UI. Add the catalogue for career workflows. For the complete release environment install the optional groups below. For a lightweight setup choose just the groups you need. The core lock and npm lock do not pin every optional transitive package.

```bash
python -m pip install --no-build-isolation -e '.[resume,embeddings,retrieval,llm,training,graph]'
python -m pip check
```

On Apple Silicon with Python 3.12 the [tested constraints](constraints-macos-arm64.txt) can be applied with `python -m pip install -c constraints-macos-arm64.txt '.[dev,training,embeddings,retrieval,llm,graph,resume]'` in a fresh virtual environment. Transformers 5.27.1 declares Tokenizers ≥0.23.1 and <0.24.0. The embeddings extra pins 0.23.3. Check the worker with `python -IB -c "import pypdf, defusedxml, psutil"`. User-site packages are excluded. See [restoration](docs/skill_model/restore.md).

### Windows PowerShell setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m scripts.start
```

Use the same interpreter for the optional extras and [PowerShell catalogue import](docs/occupation_import.md#obtain-and-import-locally). Windows was not part of this release rehearsal.

### Public data and indexes

1. Obtain the [official O*NET 31.0 text archive](https://www.onetcenter.org/dl_files/database/db_31_0_text.zip) as `data/raw/db_31_0_text.zip`. Review the [source, checksum and licence](docs/occupation_import.md). Set the actual acquisition date. Skip rebuilding verified artifacts on a prepared machine.
2. Import the catalogue for browsing, ranking, skill comparison and plans. Lexical and graph modes need no encoder.
3. Install training extras and restore the matching [CC-SK4 bundle](docs/skill_model/restore.md). A source checkout alone cannot rank. MiniLM supports historical comparisons and [local evidence](docs/evidence_retrieval.md). Rebuild old evidence indexes for software support. Omit `--allow-download` when the encoder is cached.

```bash
export RETRIEVED_AT=YYYY-MM-DD  # replace with the archive's actual download date
python -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at "$RETRIEVED_AT"
python -m scripts.embed_catalogue --allow-download
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
```

The catalogue generation hashes the acquisition date, importer and outputs. The frozen generation used the original archive retrieved on 2026-12-23. Record the true date of any new download. A different date yields a different generation even with identical source bytes. For frozen API demonstrations use the matching prepared installation. For the historical SCIBS comparison only, run `python -m ml.joint.kg_frozen spatial` and inspect `joint_kg_weighted`. This historical diagnostic also prints comparison arms. For CC-SK4 use `python -m evaluation.skills_audit` instead.

For the exact **private research runtime** on Apple Silicon, the original public concept vectors were built with Torch 2.16.0. In a fresh setup use these two commands in place of the ordinary embedding build above. Keep the application and PyG runtime on Torch 2.10.0. Changing numerical libraries can change the vector digest. Never overwrite a prepared research index or change a frozen digest to accept a mismatch.

```bash
python -m pip install --no-deps --target .venv/index-only torch==2.16.0
PYTHONPATH="$PWD/.venv/index-only" python -m scripts.embed_catalogue --allow-download
```

### Configuration

No credentials are required by default. For optional integrations copy [.env.example](.env.example) to the root `.env` only if absent. Keep it local.

| Setting | Purpose |
|---|---|
| `CATALOGUE_PATH`, `EMBEDDING_PATH`, `EVIDENCE_PATH`, `CHROMA_PATH` | Local public data and index locations, resolved from the repository root |
| `PROFILE_DB_PATH` | Private, unsynced SQLite file. Use a disposable file for demonstrations |
| `GUIDANCE_PROFILE_PERCENT` | Historical comparison only. Backend integer 51–99, default 70. The remainder weights academic rank in the shared panel. Keep fixed during evaluation |
| `ALLOWED_ORIGINS` | JSON list of trusted UI origins. Keep the loopback defaults for the launcher |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY` | Optional backend-only Gemini configuration. Confirm audience, authorization, billing and quota before use |
| `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` | Only for an authorized [separate graph lab](docs/neo4j_lab.md) |

Vite variables are public. Never place credentials in the frontend. The launcher fixes the UI's API address to loopback. For manually managed development servers see [frontend configuration](frontend/.env.example).

## Start and stop

From an activated virtual environment run **one** command.

```bash
python -m scripts.start
```

Open [Career Compass](http://127.0.0.1:5173/) and [local API documentation](http://127.0.0.1:8000/docs). Wait for the ready line. Press **Ctrl+C once** in that terminal to stop all child services. Port conflicts and failures of required services stop the launch. A simulator process that exits leaves the main application available. Readiness means the listeners started. Use the smoke checks for data readiness.

| Command | Services |
|---|---|
| `python -m scripts.start` | API on 8000 and frontend on 5173 only. External generation and historical simulation are disabled |
| `python -m scripts.start --no-research` | Skip 8011. Main application inference still runs locally on demand |
| `python -m scripts.start --research` | Explicitly request the simulator on 8011. Requires the existing private bundle and exact graph index |
| `python -m scripts.start --gemini` | Allows [consented Gemini requests](docs/gemini.md) with configured credentials |
| `python -m scripts.start --research --gemini` | All three processes plus the optional provider. Startup does not request generation |

On macOS without activation use `.venv/bin/python` in place of `python`. Keep the services on loopback. This local academic release has no public deployment approval.

## Feature walkthrough

1. Browse the [occupation catalogue](docs/career_browsing.md) or enter education, interests, activities, subjects and skills. A sparse profile can trigger a request for more information.
2. Optionally import a [text PDF or DOCX](docs/resumes.md). Review proposed skills, education, projects and certifications. Confirm, edit or discard. Imported claims are self-reports. Scans require a text export.
3. Use **Find supported concepts** to review uncertain labels locally, then confirm possession. Confirm Programming, Python, PostgreSQL, Git, Django and Docker for the fictional demonstration. Validate and select **Find career matches**. Inspect direct overlaps separately. Optionally consent as an adult to Gemini evidence selection.
4. [Compare skills](docs/skill_gaps.md) and choose [roadmap objectives](docs/learning_plans.md). Unknown information stays unknown. The reviewed set covers 21 resources across 14 general skills and five technical tools. Software goals are opt-in. Unsupported objectives remain visible.
5. Use the [dashboard](docs/accounts.md) for optional saving, bookmarks, progress, feedback and deletion. Account information and feedback are excluded from research training.

## Historical interest prediction requirements

For historical reproduction only, expand the research section beneath the profile form, choose a fictional preset and open **Research comparisons** on results. Select the historical blend to inspect the previous 70/30 policy. These prompts are unvalidated. [Earlier example](docs/profile_guidance.md#numerical-walkthrough).

Historical weighted inference needs `private/scibs-kg1.safetensors`. The historical blend also needs the semantic index. None of these inputs are required for CC-SK4 ranking.

**Research comparisons** exposes lexical, graph, semantic, conventional GCN, standalone GMF, legacy blends, the earlier MiniLM joint models and sampled ablations. The MiniLM joint comparisons use `private/scibs-joint-v1.safetensors`. The historical simulator uses `private/scibs-demo-v1.safetensors` and its pinned graph index. Return to career matches or submit a new profile to leave comparison mode. See the [API contract](docs/architecture.md#unified-career-exploration).

## Research lab and datasets

![Earlier research dashboard before profile integration](docs/figures/frontend/after-research-1280.png)

| Evidence | Scope | Supported conclusion |
|---|---|---|
| O*NET 31.0 | 1,016 occupations, 10,050 graph entities and 251,592 observations | US occupational facts and exploration evidence. Local qualification requirements remain unverified |
| [CC-SK4](docs/skill_model/sk4/README.md) | 399 development and 408 evaluation origins | Explicit context matching and masked activity diagnostic |
| [CC-SK3](docs/skill_model/sk3/README.md) | 3,025 head-fitting profiles, 165 validation and 164 final | Visible exploration and 154 masked stress probes |
| [CC-SK1](docs/skill_model/README.md) | 2,753 training queries, 460 validation and 460 test | Exploratory retrieval only. No SCIBS students |
| [Original SCIBS comparison](evaluation/scibs_results.md) | 292 source records, 291 after duplicate handling, 48 provisional mappings, 44 held-out students | Ridge led original test NDCG@10 at 0.5830 |
| [Development comparison](docs/scibs_dev/README.md) | 204 training and 43 validation students, 48 configurations, three seeds | GMF with 66 predictors plus 66 missingness flags led validation NDCG@10 at 0.6572. No new test comparison |
| [Historical weighted Sum](docs/methodology/joint/translation/results.md) | Three seeds, 43 reused validation students | NDCG@5 0.61919, NDCG@10 0.63629, MAE 0.77653 and mean student RMSE 0.99446 |
| [Historical MiniLM joint study](docs/methodology/joint/results.md) | Same 204 training and 43 reused validation students, six composites, three seeds | Ordinal 0.64496 and combined 0.65055 mean NDCG@10. Optimized conventional GCN reached 0.65272 on these inputs |
| [Historical research simulator](docs/research_demo.md) | Fictional questionnaire scenarios, seed 42, six columns of predictions | Demonstrates local model behavior. The selected fusion equals GMF. No assessment or independent evaluation |

The [reuse decision](evaluation/acquisition.md) records owner-confirmed exploratory permission. SCIBS records and checkpoints are excluded. No new cohort was recruited. The [separate binary study](evaluation/study.md), [independent evaluation protocol](evaluation/protocol.md) and [résumé benchmark](evaluation/extraction.md) have their own approval and data requirements.

Contains adapted information from the O*NET® 31.0 Database by USDOL/ETA under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected files were normalized and reorganized. O*NET® is a trademark of USDOL/ETA. USDOL/ETA has not approved, endorsed or tested the modifications. See [reuse register](docs/reuse.md).

## Verify and troubleshoot

```bash
python -m pytest
ruff check .
ruff format --check .
npm --prefix frontend run build
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
# Prepared machine with CC-KG1 public tensors, pinned index and private model
HF_HUB_OFFLINE=1 python -m evaluation.verify_translation
# Historical one-hop bundle
HF_HUB_OFFLINE=1 python -m evaluation.verify_joint
```

For browser checks stop running servers and follow [Chrome setup](docs/professor_demo.md#rehearse-before-presenting). Run `bash frontend/tests/local.sh` or, on the prepared research Mac, `KG_DEMO=1 JOINT_DEMO=1 RESEARCH_DEMO=1 bash frontend/tests/local.sh`. The separate [live browser check](docs/gemini.md#repeat-the-live-browser-regression) requires explicit authorization and does not run by default.

| Symptom | Action |
|---|---|
| Cannot bind 5173, 8000 or 8011 | Stop the previous launcher or your own conflicting process. Do not terminate unrelated services |
| Catalogue missing or corrupt | Confirm the pinned archive and rerun the verified import in a fresh location |
| Semantic mapping or evidence unavailable | Check the matching catalogue generation, cached encoder and indexes. Lexical browsing remains available |
| Missing research bundle or digest mismatch | Check the relevant checkpoint and catalogue. Browse independently while predictions are unavailable. Follow the [custodian guide](docs/research_demo.md) for authorized inference |
| Gemini disabled, busy or timed out | Use local evidence. Check provider settings privately before any separately consented retry |
| SQLite unavailable | Check the private directory permissions and free space. Avoid deleting an existing student database |

[Release audit and known limitations](docs/release.md) · [Current implementation status](docs/implementation_status.md) · [Demonstration script](docs/viva.md)
