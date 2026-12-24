# Career Compass

**Start with the [end-to-end methodology audit](docs/methodology_audit.md).** The primary research candidate is `joint_combined`. The [paired numerical walkthrough](docs/methodology_audit.md#4-rehearsal-with-actual-parameters) compares it with the sampled TransE variant. Graph holdouts were excluded as positives but could be sampled as negatives.

**KGIMCS methodology update.** The [new joint comparison](docs/methodology/joint/translation/README.md) uses Word2Vec, TransE, personalized two-hop propagation and optional weighted fusion. Word2Vec initialization improved filtered link MRR in this run. The primary Sum variant did not improve development NDCG@10. The original models remain available and semantic exploration stays the default. With the separate owner-only `private/scibs-kg1.safetensors` installed, use the existing questionnaire and select a TransE joint variant. [Measured results](docs/methodology/joint/translation/results.md) · [Verification](docs/verification.md#kgimcs-methodology-integration)

[Final audit and limitations](docs/final_audit.md) · [Submission package](docs/release.md)

## Proposed methodology · student-conditioned relation-aware GCN–GMF

**Can occupational relationships improve the ranking of self-reported interests beyond learned job factors?** A shared student vector queries typed O*NET observations and interacts with learned occupation factors. Both products feed one ordinal head. The two frozen variants differ in training loss. The historical score blend selected GMF alone.

[Start with the complete technical report](docs/methodology/joint/README.md) · [Eight-minute supervisor demonstration](docs/methodology/joint/supervisor.md) · [Original comparisons](docs/methodology/joint/results.md) · [Supplementary results](docs/methodology/joint/supplement.md) · [Future independent evaluation](docs/methodology/joint/independent.md)

![Joint forward pass](docs/methodology/joint/joint.svg)

**Submission summary.** On the same 43 reused validation students, the real graph led randomized endpoints by 0.00477 NDCG@10 under ordinal loss (interval includes zero). With combined ordinal and ranking loss, the [objective-matched supplement](docs/methodology/joint/README.md#10-objective-matched-supplement) found **0.65055 versus 0.64427**, a gain of **0.00628** [0.00154, 0.01137]. The gain fell below the proposed 0.020 practical margin. The comparison with degree alone was inconclusive. The original 44-person test evaluated earlier methods only.

The [occupation cold-start extension](docs/cold_start/README.md) tests eight unseen occupations per fold. It scored 0.62443 NDCG@5 versus 0.57195 after rewiring and 0.66889 with descriptions alone. This offline study has no application strategy. The [targeted verification](docs/verification.md#targeted-corrective-audit) covers frozen model parity and the subsequent Unicode résumé correction. The original academic-v1.0.0 tag and ZIP remain intact.

Semantic graph remains the ordinary exploration default. The tables and charts are ready to review offline without private data or training.

**An explainable career exploration framework for undergraduate students**

Explore occupations from any discipline, inspect source evidence, compare skills and plan what to learn. Browsing and exploration work without an account, résumé or employment history. Compare frozen interest predictions directly in career exploration or inspect the experiments in Research lab. Neither workflow certifies suitability, hiring prospects or entry eligibility.

[Setup](#installation) · [Start](#start-and-stop) · [Methodology audit](docs/methodology/README.md) · [Dissertation](docs/dissertation.md) · [Figure register](docs/figures/README.md) · [Demonstration and viva](docs/viva.md) · [Verification](docs/verification.md) · [Deployment gates](docs/deployment.md)

![Student home in Chrome](docs/figures/home.png)

## Architecture and technology

![System architecture](docs/figures/01-stack.svg)

| Layer | Technology and behavior |
|---|---|
| Student UI | React 19, TypeScript, Vite, responsive forms, explicit consent and source inspection |
| Local API | Python, FastAPI, Pydantic, validated requests, no-store responses and optional isolated PDF/DOCX parsing |
| Ranking | Deterministic lexical and in-memory graph traversals, MiniLM semantic default and optional frozen SCIBS interest models |
| Evidence | Local Chroma index and verified O*NET passages. Optional Gemini selection with citation checks |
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
python -m pip install --no-build-isolation -e '.[resume,embeddings,retrieval,llm,training,graph]' chromadb==1.5.9 sentence-transformers==6.3.0 transformers==5.27.1
python -m pip check
```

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
3. Add the pinned [MiniLM encoder](docs/semantic_graph_recommendations.md) for semantic mapping and the local [evidence index](docs/evidence_retrieval.md) for retrieval. Omit `--allow-download` when the model is already cached.

```bash
export RETRIEVED_AT=YYYY-MM-DD  # replace with the archive's actual download date
python -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at "$RETRIEVED_AT"
python -m scripts.embed_catalogue --allow-download
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
```

The catalogue generation hashes the acquisition date, importer and outputs. The frozen generation used the original archive retrieved on 2026-12-23. Record the true date of any new download. A different date yields a different generation even with identical source bytes. For frozen API demonstrations use the matching prepared installation. The [standalone joint command](docs/methodology/joint/README.md#8-freeze-and-standalone-reproduction) only requires its authorized bundle and runtime.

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
| `python -m scripts.start` | API and frontend with external generation disabled. Automatically adds the simulator on 8011 when the private bundle exists |
| `python -m scripts.start --no-research` | Skip 8011. Main application inference still runs locally on demand |
| `python -m scripts.start --research` | Explicitly request the simulator on 8011. Requires the existing private bundle and exact graph index |
| `python -m scripts.start --gemini` | Allows [consented Gemini requests](docs/gemini.md) with configured credentials |
| `python -m scripts.start --research --gemini` | All three processes plus the optional provider. Startup does not request generation |

On macOS without activation use `.venv/bin/python` in place of `python`. Keep the services on loopback. This local academic release has no public deployment approval.

## Feature walkthrough

1. Browse the [occupation catalogue](docs/career_browsing.md) or enter education, interests, activities, subjects and skills. A sparse profile can trigger a request for more information.
2. Optionally import a [text PDF or DOCX](docs/resumes.md). Review proposed skills, education, projects and certifications. Confirm, edit or discard. Imported claims are self-reports. Scans require a text export.
3. Validate the profile and compare [lexical](docs/recommendation_preview.md), [graph and semantic graph](docs/semantic_graph_recommendations.md) suggestions. Review each contribution and source. Optional adult-only Gemini explanations cannot reorder occupations.
4. [Compare skills](docs/skill_gaps.md) and choose [roadmap objectives](docs/learning_plans.md). Unknown information stays unknown. The reviewed starter set covers 17 learning resources across 14 skills. Unsupported objectives remain visible.
5. Use the [dashboard](docs/accounts.md) for optional saving, bookmarks, progress, feedback and deletion. Account information and feedback are excluded from research training.

## Compare interest predictions in career exploration

Use fictional walkthroughs only. In **Your profile** add interests such as writing and mathematics. Open the optional academic questionnaire and choose **Spatial thinker**, **Language enthusiast** or **Sports enthusiast**. Edit any response, validate the profile and explore. This original wording is experimental and has no psychometric validation.

**Recommendation method** starts on semantic graph across 1,016 occupations. Lexical and graph matching remain available. Choose **Joint GCN–GMF · ordinal** or **Joint GCN–GMF · ordinal + ranking** for estimated 1–5 interest within 48 provisional mappings. Both learn one shared head. Conventional GCN and standalone GMF are comparators. Only legacy score fusion selected 0% GCN and 100% GMF. Choose **Legacy GMF + semantic graph · shared ranks** to average positions on shared matches only. The [ranking contract](docs/architecture.md#unified-career-exploration) explains coverage and missing inputs. No suitability probability is calculated.

![Combined view with a fictional profile](docs/figures/integration.png)

The main API checks the matching catalogue and authorized `private/scibs-joint-v1.safetensors` for joint inference. The historical strategies and simulator use `private/scibs-demo-v1.safetensors` and the matching graph index. Port 8011 is unnecessary for joint predictions. No participant files are required. Use a catalogue strategy when the bundle is absent. Inspect sources, compare skills and build a plan on the same career card. Saving a result with consent retains the prediction and match evidence. Questionnaire answers stay out of saved profiles and history.

## Research lab and datasets

![Research dashboard with separate test and validation panels](docs/figures/research.png)

| Evidence | Scope | Supported conclusion |
|---|---|---|
| O*NET 31.0 | 1,016 occupations, 10,050 graph entities and 251,592 observations | US occupational facts and exploration evidence. Local qualification requirements remain unverified |
| [Original SCIBS comparison](evaluation/scibs_results.md) | 292 source records, 291 after duplicate handling, 48 provisional mappings, 44 held-out students | Ridge led original test NDCG@10 at 0.5830 |
| [Development comparison](docs/scibs_dev/README.md) | 204 training and 43 validation students, 48 configurations, three seeds | GMF with 66 predictors plus 66 missingness flags led validation NDCG@10 at 0.6572. No new test comparison |
| [Joint study](docs/methodology/joint/results.md) | Same 204 training and 43 reused validation students, six composites, three seeds | Ordinal 0.64496 and combined 0.65055 mean NDCG@10. Optimized conventional GCN reached 0.65272 on these inputs |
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
# Prepared machine with public embedding index and authorized joint bundle only
HF_HUB_OFFLINE=1 python -m evaluation.verify_joint
```

For browser checks stop running servers and follow [Chrome setup](docs/professor_demo.md#rehearse-before-presenting). Run `bash frontend/tests/local.sh` or, on the prepared research Mac, `JOINT_DEMO=1 RESEARCH_DEMO=1 bash frontend/tests/local.sh`. The separate [live browser check](docs/gemini.md#repeat-the-live-browser-regression) requires explicit authorization and does not run by default.

| Symptom | Action |
|---|---|
| Cannot bind 5173, 8000 or 8011 | Stop the previous launcher or your own conflicting process. Do not terminate unrelated services |
| Catalogue missing or corrupt | Confirm the pinned archive and rerun the verified import in a fresh location |
| Semantic mapping or evidence unavailable | Check the matching catalogue generation, cached encoder and indexes. Lexical browsing remains available |
| Missing research bundle or digest mismatch | Use `--no-research` for the dashboard walkthrough and switch to catalogue matching. Follow the [custodian guide](docs/research_demo.md) for authorized inference |
| Gemini disabled, busy or timed out | Use local evidence. Check provider settings privately before any separately consented retry |
| SQLite unavailable | Check the private directory permissions and free space. Avoid deleting an existing student database |

[Release audit and known limitations](docs/release.md) · [Current implementation status](docs/implementation_status.md) · [Demonstration script](docs/viva.md)
