# An Explainable Career Recommendation Framework

**Using Knowledge Graphs, Retrieval-Augmented Generation, and Large Language Models.**

Career Compass is a local undergraduate career exploration project. Start from an interest or browse occupations without an account, résumé or professional experience. Compare three source-backed ranking methods, inspect evidence, choose learning goals and optionally save progress. Suggestions do not establish career suitability.

**Start here** · [Local setup, feature inventory and three-minute demonstration](docs/professor_demo.md) · [Architecture diagrams](docs/architecture.md) · [Verification](docs/verification.md) · [Production gates](docs/deployment.md)

**Research lab** · [Run the local simulator and prepare for the viva](docs/research_demo.md). Open Research lab in the sidebar for archived results, interactive architecture diagrams and a fictional academic questionnaire. The optional loopback service compares experimental interest predictions across 48 occupations. No research model supplies student guidance.

Undergraduate students and India pathway guidance are **provisional** product assumptions. They do not restrict accepted disciplines or infer facts about a student. India is a visible, editable suggestion in the form, never an implicit server default.

## Optional résumé review

After importing the local catalogue, install `python -m pip install -e '.[resume]'`
in the backend environment. Open **Your profile → Start with a résumé**.
Choose a text-based PDF or DOCX up to 2 MiB and consent to local processing.
Edit qualifications, projects and certifications, confirm the skills you have
and add selected entries to your unsaved form. No file is retained or sent to
Gemini. You can always enter details manually. See [review and privacy
limits](docs/resumes.md), [skill extraction evaluation](evaluation/extraction.md) and [verification](docs/verification.md).

## Optional student dashboard

Explore anonymously or create a pseudonymous account under **Dashboard**.
After explicit consent, save and edit a profile, bookmark careers, revisit
recommendation evidence, save roadmaps and track activities and milestones.
Evaluation consent and Gemini processing consent are separate choices.
Install the updated backend dependencies and set `PROFILE_DB_PATH` to a
private, unsynced location. See [accounts, privacy and deletion](docs/accounts.md)
and [verification](docs/verification.md). Use fictional data for development.

## What works

- FastAPI `GET /health`, `POST /profiles/validate`, `GET /careers`, `GET /careers/{occupation_id}`, `POST /recommendations/preview`, and OpenAPI at `/docs`.
- Pydantic education, subjects, interests, skills, preferences, evidence, recommendation and feedback contracts.
- Whitespace normalization, case-insensitive duplicate removal, bounded fields, useful errors, and explicit unknowns. This is textual cleanup, not ontology-based skill matching.
- Responsive React form with typed API calls, loading/error/success states, and a normalized profile summary.
- Real occupation title/code search, paginated browsing and sourced detail views; exploration results link to personalized learning plans.
- Central backend environment configuration, repository-root path resolution, and explicit development CORS.
- Incomplete profiles, optional education, explicit unknown study status, separate skill possession/proficiency, optional activities/goals and target jurisdiction. Unanswered preferences remain distinct from explicit “No.”

`POST /profiles/validate` accepts `{}`. A named skill defaults to unknown possession/proficiency. A rating such as `beginner` requires explicit `possession: "has_skill"`; legacy rated payloads without possession return 422 and must be clarified rather than guessed. See [the current profile contract and compatibility notes](docs/profile_gap_review.md).

The lexical preview requires no SQLite writes, Neo4j connection, Chroma index, embedding download or LLM API key. See [implementation status](docs/implementation_status.md) before extending the code.

## Windows PowerShell setup

Use **Python 3.11–3.13** (verified on 3.13.1), **Node 24 LTS** (verified on 24.21.0), and npm. Vite requires Node 22.12+ on the supported newer Node line; do not use the machine's old Node 18 installation. Dependencies are pinned in `pyproject.toml`, `requirements-dev.lock` and `frontend/package-lock.json`.

Open PowerShell at the repository root:

```powershell
python --version
node --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Push-Location frontend
npm.cmd ci
Pop-Location
```

Activation is unnecessary; using the environment's Python avoids PowerShell execution-policy changes. The editable install supports `backend.app.main:app` from the repository root. The lock includes the build backend; optional AI/graph groups are not installed by these commands.

## Run the applications

Terminal 1, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2, from the repository root (with Node 24 available):

```powershell
Set-Location frontend
npm.cmd run dev
```

Open **http://127.0.0.1:5173**. Backend API docs: **http://127.0.0.1:8000/docs**. Stop either server with Ctrl+C. Ports are fixed; Vite fails rather than silently switching to an origin not allowed by CORS.

To browse, first obtain and import the ignored **O*NET 31.0** catalogue using [these exact commands](docs/occupation_import.md#obtain-and-import-locally), then choose **Browse careers**. Profiles and health work without that catalogue. Career requests return a clear 503 if it is absent or fails integrity/schema checks. See [browsing, endpoint contracts and limitations](docs/career_browsing.md). No student profile is required for browsing.

## Configuration

Root `.env` is backend-only. `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD` configure optional integrations. Leave secrets blank for local exploration. `PROFILE_DB_PATH`, `CHROMA_PATH` and `MODEL_MANIFEST_PATH` resolve from the repository root even when the process starts elsewhere. Reading configuration does not create files or connections.

`ALLOWED_ORIGINS` is a JSON array of explicit origins, defaulting to `http://localhost:5173` and `http://127.0.0.1:5173`. Only private account routes allow credentialed browser requests. Follow the [FastAPI CORS origin rules](https://fastapi.tiangolo.com/tutorial/cors/).

The frontend defaults to port 8000 on the matching loopback hostname. Only if changing the backend address, copy `frontend/.env.example` to `frontend/.env.local`, edit `VITE_API_BASE_URL`, and restart Vite. **All `VITE_*` values are public. Never put provider keys there.** Keep backend credentials out of the browser bundle.

## Verify

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
Push-Location frontend
npm.cmd run build
Pop-Location

# With the backend running:
Invoke-RestMethod http://127.0.0.1:8000/health
$profile = Get-Content data/demo/profile.example.json -Raw
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/profiles/validate -ContentType 'application/json' -Body $profile
# Expect HTTP 422 (PowerShell reports it as an error):
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/profiles/validate -ContentType 'application/json' -Body '{"education":{"level":" ","field_of_study":"Biology"}}'
```

Validation and ranking stay local. Refreshing clears unsaved form entries.
Optional Gemini explanations share matched occupational facts and input
categories only after separate consent. Keep the development server private.

## Optional dependency groups

Choose extras in `pyproject.toml` for the workflows you need.

| Extra | Intended milestone |
| --- | --- |
| `graph` | Neo4j graph import/query |
| `embeddings` | Sentence Transformers catalogue embeddings |
| `retrieval` | Chroma evidence retrieval |
| `llm` | Hosted Gemini grounded explanations using `google-genai` |
| `resume` | Optional PDF/DOCX parsing; never required for student entry |
| `training` | PyTorch and PyTorch Geometric GCN/GMF experiments |

Optional dependency ranges are not a complete platform lock. Pin and lock them per milestone after checking Python/platform compatibility. Choose PyTorch wheels for the actual CPU/CUDA environment. SQLite uses Python's standard library. Password hashing uses argon2-cffi. Do not install every extra to run lexical exploration.

## Project map and next milestone

- `frontend/`: React + Vite + TypeScript interface.
- `backend/`: FastAPI, schemas, services and repositories.
- `scripts/`: offline data and index builders. `ml/` contains gated research workflows.
- `data/`, `storage/`, `artifacts/`: data policy and ignored local outputs.
- `docs/`, `evaluation/`: architecture, decisions, data access, reuse, deployment and evaluation protocol.

See [implementation status](docs/implementation_status.md) and [verification record](docs/verification.md).

**Offline occupation import is implemented:** obtain the official O*NET 31.0 text archive and run:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at 2026-10-11
```

Use the actual download date for `--retrieved-at`. Read [the full acquisition/import guide](docs/occupation_import.md) for official URLs, checksum, terms, schema, counts and limitations. [Career browsing](docs/career_browsing.md) and the exploration preview consume this local catalogue. O*NET is a US source, not evidence of Indian entry requirements. Undergraduate audience and India pathway focus remain provisional. Suitable labels, independent ranking evaluation and academic GCN/GMF obligations remain unresolved. No deployment or paid provisioning is required.

## Initial career exploration

After validating a profile, choose **Explore careers for me**. This stateless preview returns 5–8 source-supported occupations, with separate interest/activity and preparation matches and links to career details. Sparse or overly broad input gets an insufficient-information response and browsing links. It does not save a profile or establish suitability or Indian eligibility. See [formula, API, limitations](docs/recommendation_preview.md) and [actual verification](docs/verification.md).

For a presentation, use the [three-minute professor demo](docs/professor_demo.md). The [13-profile fictional review](docs/demo_evaluation.md) records actual before/after suggestions, source reasons, defects and unresolved weak matches; it is not a validated relevance benchmark.

## Occupational knowledge graph

After importing the catalogue, run `python -m scripts.build_graph` to preview the graph schema and counts without a database. The optional Neo4j import and inspection commands are in [the graph guide](docs/knowledge_graph.md). Full-release construction and [local Neo4j import](docs/neo4j_lab.md) were verified. Ranking uses the local catalogue.

## Canonical skill lookup

`POST /skills/normalize` returns source-backed exact skill element IDs or optional lexical suggestions for review. It does not modify profiles, infer possession, or affect existing recommendation scores. See [the skill mapping guide](docs/skill_normalization.md).

## Graph and semantic career exploration

`POST /recommendations/graph` adds explicit graph-only and semantic graph strategies while preserving the existing lexical preview. See [setup and ranking contract](docs/semantic_graph_recommendations.md) for the local pinned encoder, index build and actual graph reasons. Choose a method in the Career exploration page; the lexical baseline remains the default.

## Independent research evaluation

The [evaluation protocol](evaluation/protocol.md) covers the seven ranking
methods, held-out study controls, ablations and offline reporting. The
[study proposal](evaluation/study.md) includes the dataset screen,
questionnaire and empty collection templates. See also the
[human evidence and explanation rubric](evaluation/human_review.md).
Run `python -m evaluation.verify --smoke` with the local catalogue, MiniLM
and Chroma artifacts for integrity checks. No participant relevance results
or trained model scores are claimed.

## SCIBS ordinal interest research

See [the separate offline workflow](evaluation/scibs.md) for the 82-item
occupation mapping, review gate, numeric predictors and sealed evaluation.
The [exploratory results](evaluation/scibs_results.md) use owner-confirmed reuse and provisional mappings. No SCIBS model serves the application.

The [development-only architecture study](docs/scibs_dev/README.md) compares 48 configurations and matched graph controls. The frozen test partition remains closed.

## Learned ranking research: GCN and GMF

Offline PyTorch/PyG model architectures, explicit-label data validation,
training, validation-selected fusion, held-out metrics and research-only
inference are implemented. See [the learned-model guide](docs/learned_models.md).
No trained binary relevance model is available yet.
Existing recommendation endpoints remain the supported exploration methods.

## Retrieval and source evidence

Run `python -m scripts.ingest_evidence` and
`python -m scripts.build_evidence_index` after the local catalogue and
pinned encoder are installed (optional retrieval/embeddings extras).
Both recommendation results pages now offer an on-demand evidence panel
with career-scoped Chroma retrieval, source citations and extractive
passages. See [setup and limitations](docs/evidence_retrieval.md).

## Optional Gemini explanations

After retrieval setup, install `python -m pip install -e '.[llm]'` and follow
[Gemini setup, consent and limitations](docs/gemini.md). The optional
**Why this career?** panel calls `POST /recommendations/explain` for one
result. It shows verified citations and local skill context without changing
scores. Leave the model and key blank to disable external generation.

## Skill comparisons

Open **Compare skills** on a recommendation or career detail. The local
`POST /careers/{occupation_id}/skill-gaps` endpoint compares canonical
self-reports with cited O*NET importance ratings. Only explicitly reported
absences can become possible learning needs. Works without Gemini or a
running graph database. See [API and interpretation](docs/skill_gaps.md).

## Personalized learning roadmaps

Choose **Build a learning plan** on a recommendation or career detail.
Confirm or change the suggested objectives and optionally specify weekly
hours, target weeks, INR budget and preferred resource format. The local
`POST /careers/{occupation_id}/roadmap` endpoint uses cited skill comparisons
and a reviewed starter catalogue. No Gemini key is needed. See the
[roadmap API, verification policy and resource refresh guide](docs/learning_plans.md).
