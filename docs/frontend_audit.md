# Frontend review and demonstration guide

Historical frontend at `a164f87`. For current navigation and ranking see [the CC-SK4 workflow](primary_methodology.md).

The comparison starts at `ad2b209`. This revision changes the browser experience, documentation and browser checks. The API clients, server, model bundles, research results and release tags are unchanged.

## Rehearse the primary journey

1. Start the prepared local installation using `.venv/bin/python -m scripts.start`. Add `--research` only for the historical simulator. Leave external generation off for an offline demonstration.
2. Open **Your profile**. Add the fictional interest mathematics and explicitly report Writing as absent. Optionally review a fictional text résumé. Check each proposed claim before merging. Validate the profile and choose **Continue to questionnaire**.
3. Choose **Spatial thinker** or complete the six domains in order. Use **Next incomplete domain** to revisit missing answers. **Explore careers for me** requires a valid profile and 60 answers. Starting with the questionnaire also works. Validate at the end and choose **View my ranking**.
4. Check Aerospace Engineers at 3.19 / 5 and Mathematicians at 3.09 / 5 for that preset. These rounded values illustrate [frozen inference](methodology_audit.md#4-rehearsal-with-actual-parameters). Only the six scored means feed this ranking. A predicted interest is neither a suitability estimate nor a probability.
5. Open a title, inspect the work description and source observations, then return to the ranking. Open **Explore source evidence**, select a topic, retrieve local passages and inspect references. MiniLM and ChromaDB search source-backed O*NET facts. No live Neo4j traversal occurs. Gemini can select evidence only after explicit adult consent. Its selections cannot modify ratings or explain neural factors.
6. Compare skills and build a roadmap. Reported absence qualifies as a possible need at occupational importance ≥ 3/5. Unknown skills remain unassessed. Use a disposable account with storage consent to rehearse saving and tracking milestones.
7. Open **Research lab** for weighted fusion, recorded losses and the numerical example. The earlier simulator uses its own questionnaire. The six-fold occupation study remains offline. The 44-student test applies to earlier methods only. The primary results use 43 reused development students.

## Findings and changes

| Original observation | Resolution and affected frontend files |
|---|---|
| Home and the profile emphasized typed interests. The essential questionnaire was collapsed, and validation could lead to an empty ranking. | `App.tsx`, `HomePage.tsx`, `ProfilePage.tsx`, `Academic.tsx` and `ResultsPage.tsx` expose the three steps, an always-open second section, direct jump, previous/next, counts and a completion gate. Partial entries can explicitly access research comparisons. Independent browsing stays available. |
| Leaving the profile unmounted the questionnaire and reset the active section. | Keep the section mounted in the tab. Changing an answer invalidates prior predictions while retaining separately validated skills. Form edits still invalidate the profile. Reload clears unsaved work. Question wording, order, reverse keying, presets and API shape are preserved. |
| Rank was repeated, the source block preceded the first prediction and each anonymous card showed two sign-in prompts. | `LearnedResults.tsx` groups model provenance, shows one sign-in hint and puts the 1–5 value beside rank. `EvidencePanel.tsx` and `ExplanationPanel.tsx` separate local passages, consent, checked citations and service errors. |
| Mobile catalogue details buried the job description beneath general notices and planning controls. | `CareerBrowsePage.tsx` and `OccupationDetails.tsx` put the description first, retain attribution in a disclosure and reuse the existing evidence panel. Screenshot inspection caught duplicate keys during this change. Unique keys and a return-to-search assertion prevent stale detail content. |
| Skill groups had the same visual weight and resource instructions ran together. | `SkillGapPanel.tsx`, `LearningPlanPage.tsx` and `DashboardPage.tsx` put skill review before planning, retain text for all three statuses, distinguish practice from prerequisites and milestones, and highlight completed activities. |
| The lab described historical GCN and GMF score mixing without showing the deployed model. | `Research.tsx` and `Simulator.tsx` lead with the weighted representation model, [measured comparison](methodology/joint/translation/results.md), archived curves and a fictional trace. The earlier interactive diagrams and GMF-only fusion remain labeled historical. [Cold-start results](cold_start/README.md) did not meet their practical criterion. |
| Repeated slogans, a second decorative compass, small mobile controls and superseded rules crowded the layout. | `styles.css`, `research.css` and the shell remove those decorations and obsolete selectors, consolidate button rules, improve focus cues and compact navigation. Tables and charts keep local scroll regions. No standalone component, API client, dependency, historical diagram or model artifact was deleted. |

## Verification

Run from the repository root on the prepared Mac with local models, catalogue, index, Chrome and Playwright Core available. Set `NODE_PATH` to the installed module directory if necessary.

```sh
(cd frontend && node_modules/.bin/tsc --noEmit --noUnusedLocals --noUnusedParameters)
export CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
KG_DEMO=1 JOINT_DEMO=1 RESEARCH_DEMO=1 bash frontend/tests/local.sh
```

The production build and all six offline Chrome suites passed. The harness uses a disposable database. Checks covered 1280, 768, 390 and 320 CSS pixels with no document overflow in the tested states. Desktop and mobile captures below use 860-pixel viewport height. Keyboard checks covered Enter, heading focus, source disclosure and browser history. This is a Chrome review, without physical-device, screen-reader or formal accessibility certification.

- `journeys.cjs`, `resumes.cjs` and `accounts.cjs` exercised three disciplines, catalogue return, explicit research access, local parsing, rejected documents, edits, comparison, storage, progress and deletion.
- `learned.cjs` exercised manual 59/60 blocking, navigation to the missing domain, completion, clearing and back/forward state. Before and after, all 48 codes in order and full-precision ratings equaled the same frozen primary reference for each of three fictional profiles. The larger 1,440 comparison checks included rounded CLI outputs and reached a maximum absolute difference of 4.97 × 10⁻⁷.
- `research.cjs` verified historical tables, primary values, archived charts, simulator failure and three local simulation profiles. `learned-gemini.cjs` used real frozen inference and local retrieval with simulated provider transport, then replayed the validated response. Two displayed claims were checked and all 48 displayed ranks and ratings stayed unchanged. The separate live-only `gemini.cjs` navigation was updated but no live provider was contacted.

## Browser captures

The views use fictional test inputs and public facts. The progress example uses a historical lexical comparison. Dashes indicate no paired baseline capture. Open a link for the full viewport.

| View | Before · 1280 | After · 1280 | Before · 390 | After · 390 |
|---|---|---|---|---|
| Home | [Before](figures/frontend/before-home-1280.png) | [After](figures/frontend/after-home-1280.png) | [Before](figures/frontend/before-home-390.png) | [After](figures/frontend/after-home-390.png) |
| Profile | [Before](figures/frontend/before-profile-1280.png) | [After](figures/frontend/after-profile-1280.png) | [Before](figures/frontend/before-profile-390.png) | [After](figures/frontend/after-profile-390.png) |
| Résumé review | [Before](figures/frontend/before-resume-1280.png) | [After](figures/frontend/after-resume-1280.png) | [Before](figures/frontend/before-resume-390.png) | [After](figures/frontend/after-resume-390.png) |
| Guided entry | — | [After](figures/frontend/after-guide-1280.png) | — | [After](figures/frontend/after-guide-390.png) |
| Completed domain | [Before](figures/frontend/before-questions-1280.png) | [After](figures/frontend/after-questions-1280.png) | [Before](figures/frontend/before-questions-390.png) | [After](figures/frontend/after-questions-390.png) |
| Ranking | [Before](figures/frontend/before-ranking-1280.png) | [After](figures/frontend/after-ranking-1280.png) | [Before](figures/frontend/before-ranking-390.png) | [After](figures/frontend/after-ranking-390.png) |
| Catalogue | [Before](figures/frontend/before-browse-1280.png) | [After](figures/frontend/after-browse-1280.png) | [Before](figures/frontend/before-browse-390.png) | [After](figures/frontend/after-browse-390.png) |
| Occupation | [Before](figures/frontend/before-details-1280.png) | [After](figures/frontend/after-details-1280.png) | [Before](figures/frontend/before-details-390.png) | [After](figures/frontend/after-details-390.png) |
| Evidence references | [Before](figures/frontend/before-evidence-1280.png) | [After](figures/frontend/after-evidence-1280.png) | [Before](figures/frontend/before-evidence-390.png) | [After](figures/frontend/after-evidence-390.png) |
| Offline explanation | [Before](figures/frontend/before-explanation-1280.png) | [After](figures/frontend/after-explanation-1280.png) | [Before](figures/frontend/before-explanation-390.png) | [After](figures/frontend/after-explanation-390.png) |
| Skill priorities | [Before](figures/frontend/before-skills-1280.png) | [After](figures/frontend/after-skills-1280.png) | [Before](figures/frontend/before-skills-390.png) | [After](figures/frontend/after-skills-390.png) |
| Roadmap | [Before](figures/frontend/before-plan-1280.png) | [After](figures/frontend/after-plan-1280.png) | [Before](figures/frontend/before-plan-390.png) | [After](figures/frontend/after-plan-390.png) |
| Sign in | [Before](figures/frontend/before-dashboard-1280.png) | [After](figures/frontend/after-dashboard-1280.png) | [Before](figures/frontend/before-dashboard-390.png) | [After](figures/frontend/after-dashboard-390.png) |
| Progress | — | [After](figures/frontend/after-progress-1280.png) | — | [After](figures/frontend/after-progress-390.png) |
| Research dashboard | [Before](figures/frontend/before-research-1280.png) | [After](figures/frontend/after-research-1280.png) | [Before](figures/frontend/before-research-390.png) | [After](figures/frontend/after-research-390.png) |
| Training curves | — | [After](figures/frontend/after-curve-1280.png) | — | [After](figures/frontend/after-curve-390.png) |
| Walkthrough | — | [After](figures/frontend/after-trace-1280.png) | — | [After](figures/frontend/after-trace-390.png) |
| Historical simulation | [Before](figures/frontend/before-simulation-1280.png) | [After](figures/frontend/after-simulation-1280.png) | [Before](figures/frontend/before-simulation-390.png) | [After](figures/frontend/after-simulation-390.png) |
