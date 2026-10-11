# Foundation and profile semantics verification

## Profile semantics milestone — 2026-10-11

**Story:** optional student input in the React form -> typed POST to `/profiles/validate` -> in-memory Pydantic normalization -> an unsaved summary with the same unknown/negative meanings. No database or AI provider is involved.

Before editing, searched current consumers and inspected the storage/configuration boundary: only the React client, route, tests and synthetic fixture consume profiles; no implemented persistence and no configured profile database/file were present. No profile migration was needed.

| Boundary / check | Evidence |
| --- | --- |
| Backend regression suite | **73 passed**. Includes incomplete/partial education, explicit unknowns, every possession/proficiency combination, old payloads, conflicting duplicates, optional activities/goals, strict preference booleans and jurisdiction without inference. Existing no-storage/startup/CORS/route/privacy checks retained. |
| Frontend build | TypeScript check and Vite production build passed after the form/type changes. No application dependency changes. |
| Static checks | Ruff lint/format and Prettier checks passed for the affected code. |
| Startup/health | Live backend started without `.env`, provider keys, AI packages or databases; `GET /health` returned 200 with foundation liveness. |
| Empty browser form -> API | 200; education level/field null, stage unknown, no skills, empty lists, null jurisdiction and preference booleans. “Profile validated” states it was not saved and no recommendations were generated. |
| Explicit absence -> API -> summary | `does_not_have_skill` preserved, proficiency unknown; rendered as “You say you do not have this skill” with self-reported provenance. |
| Optional proficiency / edits | `has_skill` accepted unrated, then accepted with intermediate proficiency. Switching to unknown cleared the rating and returned both enums as unknown. Deleting the row returned an empty skill list, not an absence claim. |
| Unanswered vs negative | Browser “No” relocation returned false while unanswered further-study remained null; displayed separately. |
| Suggested jurisdiction | Initially empty/null. “Use India” returned India; editing returned New Zealand; clearing returned null. No jurisdiction inferred from the product focus. |
| Optional lists | Activities/goals captured independently, whitespace-normalized and deduplicated; interests/subjects remained untouched. Controls are inside an optional collapsible section. |
| Invalid input and recovery | An answered skill with whitespace-only name returned 422 with a visible field error. Correcting it succeeded. Backend tests separately reject rated unknown/absent skills and rated old payloads lacking possession. |
| Loading/network failure | Delayed real request showed `aria-busy=true`, disabled submission and “Validating…”. Intentionally aborted request showed a useful connection error; retry after removing interception succeeded. |
| Navigation and refresh | Upcoming results remained a placeholder. Returning kept in-memory edits. Reload reset education/jurisdiction, unknown stage/possession and validation status. localStorage/sessionStorage were empty. |
| Browser/runtime/layout | No uncaught page errors; requests/preflights reached the real backend. Desktop 1440×1100 and mobile 390×844 were visually inspected; document width matched viewport. |
| Accessibility | axe-core 4.12.1 reported 0 violations and 0 incomplete checks in both tested layouts. This is an automated check, not a full accessibility certification. |

The same non-failing upstream HTTPX/Starlette deprecation warning from the foundation remains. It is not a profile-validation failure. Browser checks used synthetic inputs and temporary request instrumentation, with no provider calls or stored student records. Test servers were stopped after verification.

No recommendation-quality evaluation, dataset import, GCN/GMF training or deployment occurred. Undergraduate audience and India pathway scope remain provisional. The API compatibility change and remaining decisions are documented in [profile gap review](profile_gap_review.md) and [product definition](product_definition_draft.md).

## Historical foundation verification — 2026-10-02

Verified locally on **2026-10-02**. All required foundation checks completed; no deployment or push performed. These are software checks, not recommendation-quality metrics.

## Working environment

| Component | Verified version |
| --- | --- |
| Windows / PowerShell | Windows host, PowerShell 5.1 |
| Python | 3.13.1 |
| Node (portable, SHA-256 checked against official release) | 24.21.0 LTS |
| npm (portable Node distribution) | 11.19.0 |
| FastAPI / Uvicorn | 0.142.2 / 0.54.0 |
| Pydantic / Pydantic Settings | 2.13.5 / 2.15.0 |
| React / React DOM | 19.3.0 / 19.3.0 |
| Vite / React plugin | 8.3.2 / 6.1.1 |
| TypeScript | 7.0.2 |
| pytest / HTTPX / Ruff | 9.1.1 / 0.28.1 / 0.16.10 |
| agent-browser (isolated verification tooling) | 0.38.2 |

`requirements-dev.lock` records the resolved Python foundation/dev environment; `frontend/package-lock.json` records the npm environment. Python dependencies were installed using `uv pip sync`, then the root package was installed editable without optional AI groups. A fresh standard Python venv can use the pip commands in the README. The lock was verified on this Windows/Python combination, not every supported interpreter/platform.

## Completed checks

- **Backend startup:** launched `backend.app.main:app` from the repository root. No `.env`, provider API key, Neo4j, Chroma, model download or SQLite database required.
- **Live HTTP health:** `GET /health` -> 200, `status: ok`, `milestone: foundation`.
- **Live valid profile:** POST synthetic example -> 200; whitespace normalized, duplicate subjects removed, `persisted: false`, explicit “not been saved” message.
- **Live invalid profile:** whitespace-only education level -> 422 with field path `education.level` and a useful message; no submitted value/body echoed.
- **Browser integration:** real browser OPTIONS preflight and POST to `127.0.0.1:8000/profiles/validate` -> 200. Arts-profile normalized summary displayed. Invalid form submission -> 422 and visible field error.
- **Error/loading states:** an intentionally aborted browser request produced a useful connection error; removing the interception and retrying succeeded. Artificially delaying the real fetch showed `aria-busy=true`, disabled submission and “Validating…” before the real success response. Interceptions were removed afterwards.
- **Navigation:** Results, Career Details and Learning Plan links showed their upcoming pages with no generated recommendations; return navigation preserved unsaved form entries.
- **Privacy/UI memory:** localStorage and sessionStorage remained empty. Reload cleared education, skills and the validation summary. No SQLite/index/artifact files were created.
- **Responsive rendering:** visually inspected desktop (1440×1100) and mobile (390×844); document width equalled viewport width on both. Mobile navigation and form controls remained usable.
- **Accessibility:** fixed low-contrast helper text found during review. Final axe-core 4.12.1 scans of the profile page reported **0 violations, 0 incomplete checks** at both tested viewport sizes. This automated scan is not a full accessibility certification.
- **Browser runtime:** no uncaught page errors or Vite error overlay. Expected connection errors were produced only during the deliberately aborted-request test.
- **Backend tests:** **27 passed**; cover normalization, minimal/unknown profiles, multi-discipline inputs, invalid/oversized/extra fields, conflicting skills, CORS allow/deny, root-relative paths, no side effects and route registration.
- **Static/package checks:** Ruff lint/format checks passed; `uv pip check` found all installed packages compatible.
- **Frontend:** TypeScript check and Vite production build passed. npm reported zero known vulnerabilities during install and the final production dependency audit.
- **Git hygiene:** initialized local `main` repository only. Reviewed publishable files and secret-pattern scan; only synthetic non-personal test/demo data present. Verified exclusions for `.env`, frontend local env, downloaded data, unreviewed demo fixtures, databases, model files, private folders, build output and portable tooling. Public `.env.example` files and the explicitly allowlisted fixture remain trackable.

## Limitations and warnings

The test suite emits one upstream `StarletteDeprecationWarning`: its HTTPX compatibility adapter recommends `httpx2` for a future test-client update. The current pinned environment passes all tests; this does not affect the running application. No required foundation check was blocked.

Optional integration dependency groups, full production browser matrix, deployment, catalogue import, recommendation quality and training performance have **not** been tested or implemented. They are future milestones, not missing foundation functionality.

The React review checked hook usage, labelled controls, explicit loading/unknown states, small dependency surface and separation of API calls from rendering. No external browser assets or provider credentials are bundled.
