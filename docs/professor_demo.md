# Professor demo — 3 minutes

Prepared 2026-10-12. Present this as an **unvalidated, deterministic career-exploration MVP**, not an aptitude test or predictor of success. Undergraduate audience and India pathway focus remain provisional. Profiles are fictional and unsaved.

## Start and preflight

From the repository root, using the existing installed environment:

```powershell
# Terminal 1
.\.venv\Scripts\python.exe -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2; portable Node exists only in this workspace
$env:Path = "$(Join-Path (Get-Location) '.dist\node-v24.21.0-win-x64');$env:Path"
npm.cmd --prefix frontend run dev
```

Fresh clone: follow [README setup](../README.md); Node 24 LTS and installed Python/frontend dependencies are needed. Obtain/import the ignored O*NET catalogue using [the exact import guide](occupation_import.md#obtain-and-import-locally). No AI key, graph service or download during the demo is needed. The local catalogue contains 1,016 O*NET 31.0 occupations.

Before presenting, open <http://127.0.0.1:5173>, then warm/check the catalogue in another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod 'http://127.0.0.1:8000/careers?page=1&page_size=1'
```

The second response should show total 1,016 and release 31.0. Health alone does not prove catalogue readiness. If careers returns 503, resolve the import/integrity issue before presenting; there is no demo fallback. Stop servers with Ctrl+C.

## Two fictional profiles to enter

| Field | A: exploring art outside a degree | B: agriculture exploration |
| --- | --- | --- |
| Education level | Undergraduate | Undergraduate |
| Field of study | Computer science | Agriculture |
| Current stage | Currently studying | Currently studying |
| Interests | `visual arts, illustration` | `agriculture, plants` |
| Subjects | Leave blank | Leave blank |
| Skill | Leave blank | `Writing`: **I do not have this skill**; leave proficiency unrated |
| Other fields | Leave unanswered | Leave unanswered |

Always **Validate profile**, then **Explore careers for me**. Editing invalidates the old preview; validate again before exploring. Changing degree alone does not filter careers. Do not accidentally retain subjects or skills when switching examples. For simultaneous comparison, enter A and B in two tabs; otherwise compare sequentially with these notes. There is no saved-history/comparison feature. Refresh clears tab state.

Expected v2 observations with this catalogue:

- A: 8 results, Fine Artists first, followed by Architects and Art Directors. “visual arts” matches a named source interest; “illustration” matches the explicit illustrator word variant in Fine Artists' title. An absence of preparation matches does not establish missing skills. Adjacent visual professions are exploration possibilities, not equivalent illustration careers.
- B: 8 results, Agricultural Technicians, Soil and Plant Scientists, then Conservation Scientists. Plant-related agriculture facts contribute; biomass power-plant results no longer occupy the top eight. Writing absence never lowers rank or excludes a career; reflected absence is not an entry requirement.
- Both: visible O*NET 31.0/USDOL source and US-scope warning; separate interest/activity and preparation sections; inspectable exact facts/source locators; links to real detail pages. Numeric source scales are occupational observations, not student suitability percentages.

## Timed walkthrough

1. **0:00–0:30:** State the problem: students can explore unfamiliar careers without a résumé or experience. Show A's optional form and explain that education does not lock the student into a discipline.
2. **0:30–1:20:** Validate, then explicitly explore. Point to Fine Artists, the separate preparation section and O*NET release. Expand **Check this match**, read the actual input/fact and source row. Open the career title, show description and source relationships, then **Back to your exploration**.
3. **1:20–2:20:** Choose **Edit your profile**, replace A with B, validate/explore. Compare the changed leading occupations. Expand a Writing absence reflection where present; explain its zero ranking effect and the difference between unknown and explicitly absent.
4. **2:20–3:00:** Show the limitations below. If time permits, clear interests and remove the skill, then validate/explore: insufficient information links to browsing rather than producing a generic personalized list. Learning plans are explicitly future work; do not present them as functioning output.

## Likely questions and honest answers

- **What is the algorithm?** Versioned lexical baseline v2: all meaningful input words must match one source fact; title 4, description 3, named element 2. Interest/activity sum orders first; subject exposure and self-declared named skills break ties; stable title/code ties. One representative per O*NET base code reduces repeated specializations. See [the exact policy](recommendation_preview.md).
- **Was it evaluated?** Thirteen fictional debugging profiles, before/after review and 140 source-reason consistency checks are recorded in [demo_evaluation.md](demo_evaluation.md). They informed the fixes and are not held-out labels, accuracy metrics or evidence of student outcomes. See [software verification](verification.md).
- **Which base paper was reproduced?** No verified base-paper citation or its contents are identified in the current repository. Bring the assigned paper and supervisor-approved proposal before describing a replication or comparing methods, datasets or results. Do not attribute this baseline to an unspecified paper.
- **Where are GCN/GMF, knowledge graphs, RAG and the LLM?** They are future placeholders/research options, not running models. No training or model accuracy is claimed. Confirm what the actual paper/proposal requires; establish suitable permissioned student–career labels, independent student-level splits and baselines before experiments. O*NET relationships alone are not student preference labels. This MVP's explanations are structured matches, not generated text.
- **Does this establish Indian eligibility or success?** No. O*NET is US occupational information. India-specific qualification/licensing sources, local coverage review and pathway validation are still needed. Degree details, goals, preferences and proficiency do not affect this baseline.

Known weaknesses to mention: painting can still match industrial/construction work; exact words miss paraphrases and languages; broad teacher/veterinary matches can be weak; advanced/licensed roles appear without entry checks; related roles with different base codes can still repeat. Small wording changes and alphabetical ties can alter order. At least five distinct supported base occupations and one discriminating term are required, so some valid narrow interests receive insufficient information. No psychometric, fairness or suitability claim is supported.
