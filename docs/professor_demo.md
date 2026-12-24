# Career Compass project review

## Demonstrating the relevance decision

Open [fictional case 12](skill_model/sk9/tables.md#fictional-leaders) and the [source walkthrough](skill_model/sk9/README.md#diagnostic-walkthroughs). Show why the activity match moved from 145 to first while retaining only Excel. Compare the US preparation group with the actual student claims. Then show the two failed gates and explain why the live interface still returns Bioinformatics Technicians for the original three inputs and crop activity. The second list is an archived experiment. Run `python -m evaluation.sk9.diagnose` to verify it locally.

## Reliability demonstration

Use `python -m evaluation.discipline_audit` on the prepared checkout. Compare the Wireshark-only and mixed examples in [the audit](skill_model/behavior.md). Explain why software presence cannot establish occupational intent. Run `python -m evaluation.primary_workflow` with local retrieval ready. Identify the provider transport as simulated and show that a forged quote and an outage leave the ranking unchanged. Do not promise a live response. The most recent bounded check returned an upstream 503.

## Three-minute primary demonstration

1. Run `.venv/bin/python -m evaluation.primary_trace` in the prepared checkout. Show [the projection](primary_methodology.md#numerical-review) from Transferable Skills.txt row 6274 to Programming, entity 988. Use the saved trace if private assets are unavailable and identify it as recorded output.
2. Launch `.venv/bin/python -m scripts.start`. Confirm Programming, Python and SQL. Under context confirm “Design software applications.” as preferred activity and “Computers and Electronics” as field. No questionnaire is needed.
3. Open **Inspect score calculation** for Blockchain Engineers. Show how 16.09949 and −.70594 become 2.10343 after panel standardization. Add 30.06997 and 7.812 once. Explain the gradient check and the separate source overlaps.
4. Review US group preparation, technical examples and the distinction between unknown and absent skills. Choose a learning goal. Use the offline evidence browser. Explain why the live generation rejection left the ranking unchanged. Stop the launcher with Ctrl+C. Keep the SK8 comparison below separate.

## Current review · SK4 deployment and SK8 investigation

Start with the [SK4 workflow](skill_model/sk4/README.md). Confirm manual or résumé preparation and optionally select an activity. Explain that retrieval supports the explanation after ranking. Then open the [SK8 walkthrough](skill_model/sk8/README.md#numerical-demonstration-and-reproducibility). Follow Programming, Python and SQL from typed concept IDs through both interactions to 16.77075. Compare the no-context ranking. Show the mechanical and electrical counterexample and the [masked comparison](skill_model/sk8/tables.md). Close with the decision to keep SK4. SK8 runs offline only.

**Historical record.** For the current default, see [CC-SK4 context and supervisor walkthrough](skill_model/sk4/README.md). Descriptions of primary ranking below refer to earlier versions.

For the primary system use the [weighted model demonstration](methodology/joint/supervisor.md). This earlier script demonstrates catalogue comparisons.

This guide covers the earlier application and historical models. Use the [final joint methodology](methodology_audit.md) and [supervisor demonstration](methodology/joint/supervisor.md) for academic review.

For the academic presentation see the [final script](viva.md) and [release setup](../README.md). For the private simulator use the exact original index build described there.

For the separate [research presentation and viva](research_demo.md), the results dashboard and model walkthrough work without study files. Only the fictional simulator requires the private checkpoint service. Include port 8011 in the preflight for a live simulation.

Demonstrate on loopback with fictional profiles only. Show the source of
each suggestion and an honest abstention. No cloud provider, live Neo4j
service or trained student model is required for the core walkthrough.

## Reproduce locally

On macOS use Python 3.12, a current supported Node installation (22.12+
required by the project), npm and Chrome. Run from the repository root.
For Windows see [PowerShell setup](../README.md#windows-powershell-setup).
For the complete local check install the résumé, retrieval and embedding
extras. The optional groups use ranges, so retain the installed package
versions with any experiment.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation -e '.[resume,embeddings,retrieval]'
npm --prefix frontend ci
```

Obtain the exact [O*NET 31.0 text archive](occupation_import.md) under its
terms and place it at `data/raw/db_31_0_text.zip`. Set the actual download
date. Skip import and index creation if the matching artifacts already pass
the smoke check. Building embeddings the first time downloads the pinned
public encoder. The two evidence commands create local index data.

```bash
python -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at "${RETRIEVED_AT:?Set RETRIEVED_AT to YYYY-MM-DD}"
python -m scripts.embed_catalogue --allow-download
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
```

Check the [resource review window](learning_plans.md) before demonstrating
a saved roadmap. The reviewed file ships with the repository. An active local
file can override it. Review any stale or unreachable links before use.

### Rehearse before presenting

Stop other listeners on ports 5173 and 8000. The runner rebuilds the frontend,
starts both loopback servers, disables Gemini, uses temporary SQLite storage
and cleans up on exit. It expects the full offline preparation above.

```bash
tools_dir=$(mktemp -d)
npm install --prefix "$tools_dir" playwright-core@1.66.1
export NODE_PATH="$tools_dir/node_modules"
export CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bash frontend/tests/local.sh
```

### Start the demonstration

In one terminal run the following commands. Keep the temporary directory
private and discard it after the session. Do not override an existing student
database. Start with a fresh browser context.

```bash
demo_dir=$(mktemp -d)
PROFILE_DB_PATH="$demo_dir/demo.sqlite3" HF_HUB_OFFLINE=1 LLM_API_KEY='' LLM_MODEL='' \
  .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal run `npm --prefix frontend run dev`. Open
<http://127.0.0.1:5173/>. Confirm that **Browse careers** shows 1,016
occupations. Stop both servers with Ctrl+C after deleting any demo account.

## Three-minute script

| Time | Action and narration |
|---|---|
| 0:00–0:30 | “A student can start with a question, without a résumé or account.” Open **Start with my profile**. Use Undergraduate, Agriculture, interest `agriculture` and Writing marked absent. Leave other skills unanswered. |
| 0:30–1:10 | **Validate profile** then **Explore careers for me**. Open **Research comparisons** for this historical exercise, then select **Lexical matching (baseline)**. Open a match reason. “This is the occupational fact behind the suggestion. The ranking doesn’t predict success.” Switch to graph matching, show a concept and inspect its source row. Return to lexical matching. |
| 1:10–1:50 | Open **Explore source evidence** and **Find evidence**. Show the excerpt, source reference and ID. “The model can select evidence for an explanation only after separate consent. Ranking stays independent.” Skip live generation in the default demo. |
| 1:50–2:30 | Expand **Compare skills** on the first lexical result. “Unknown skills stay unknown.” Open **Build a learning plan**, check objectives and create a roadmap. Show a reviewed source and its practice milestone or explain a resource abstention. |
| 2:30–3:00 | Show a second pre-rehearsed dashboard in a separate browser context, using a disposable account with storage enabled, a saved roadmap and one completed activity. “Progress records practice. It does not certify proficiency.” End with the evidence still needed for research validation. |

For a second discipline use a fresh context and the nursing example from
[the fictional fixtures](../evaluation/fixtures/professor_profiles.json).
Compare lexical and graph results. Explain why graph matching can abstain.
For optional upload use only the [fictional software workflow](resumes.md).
For an authorized adult-only provider demonstration follow the separate
[Gemini checks](gemini.md). Never expose configuration on screen.

## Optional trained-model demonstration

Use the [one-command launcher](../README.md#start-and-stop) with the authorized bundle. Add writing, mathematics, biology and teaching as interests. Select the fictional **Spatial thinker** scenario and validate again. Open **Research comparisons** and compare GCN and GMF on the same panel. Switch to fusion and show the identical GMF order. Switch to shared matches and read the two component positions before showing the mean. Open one career, inspect occupational evidence, compare skills and save a learning objective with a disposable account. Return to full-catalogue matching to show occupations outside the panel. Show the Research lab for the separate test and validation tables.

## Verified feature inventory

| Capability | Evidence and boundary |
|---|---|
| Home, catalogue, profile, validation, navigation | Chrome search, back link, keyboard focus, validation errors and preview invalidation |
| Optional résumé | Generated PDF and DOCX, consent, rejection, editing and merge in Chrome. No OCR or accuracy claim |
| Lexical, graph, semantic graph | Browser method changes, graph abstention, offline fixture smoke. See [graph visualization](neo4j_lab.md) for the separately verified database |
| Retrieval and explanations | Local MiniLM and Chroma source inspection plus separate consented real Gemini browser verification |
| Skill comparison and learning | Self-report groups, unknowns, resource-backed roadmap and progress checks |
| Private dashboard | Disposable signup, cross-tab changes, explicit saves, feedback, withdrawal and deletion |
| Research tooling | [Protocol](../evaluation/protocol.md) and [extraction scoring](../evaluation/extraction.md). Frozen SCIBS models support exploratory demonstrations only |

See [run records](verification.md), [architecture](architecture.md) and
[production gates](deployment.md).

## Troubleshooting

- **API offline** — check `/health` at port 8000. A successful response proves
  process liveness only. Check `/careers?page=1&page_size=1` for catalogue readiness.
- **Login fails** — use the same loopback hostname in both terminals and the
  browser. Check explicit origins, cookies and that SQLite is writable. Restart
  Vite after changing a public API setting. Never put secrets in Vite variables.
- **No matches** — try specific positive interests, check the selected method
  and inspect unmatched terms. Editing invalidates previous results.
- **Semantic or retrieval unavailable** — verify the pinned model cache and
  matching generation, then rebuild the corresponding local artifacts. Allow
  for first-request model loading. Lexical exploration is independent.
- **No plan steps** — check explicit goals, fees, prerequisites, review dates
  and availability. Do not bypass stale-resource checks.
- **Upload rejected** — use a text export within 2 MiB, install the parser
  extra or enter information manually.
- **Gemini unavailable** — the default rehearsal disables it intentionally.
  Use the original source panel. Never present a mock as provider output.
