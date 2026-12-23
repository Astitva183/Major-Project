# Project review script and viva bank

## Seven-minute presentation

Prepare the [launcher and local indexes](../README.md#installation). Use fictional examples only. On the prepared Mac run `PROFILE_DB_PATH="$(mktemp -d)/review.sqlite3" .venv/bin/python -m scripts.start --research`. Keep external generation disabled for an offline review. Use a disposable account and delete it before closing. If a private bundle is unavailable, omit the research flag and use the static dashboard.

| Time | Action | Suggested narration |
|---|---|---|
| 0:00–0:40 | Show the landing page and Browse careers | “A student can begin with curiosity. Work experience, a résumé and an account are optional.” |
| 0:40–1:25 | Start a profile. Enter visual arts and illustration. Optionally review a fictional text PDF or DOCX with Skills and Education headings. Discard or correct a suggestion. | “The document stays local. I decide which claims become self-reports. An omitted skill stays unknown.” |
| 1:25–2:20 | Validate and explore. Show semantic matching first, then choose lexical and open a source row. | “Lexical ranking checks eligible facts. Graph ranking follows connections. Semantic similarity helps map wording to concepts. None of these scores is a hiring probability.” |
| 2:20–3:00 | Select Explore source evidence and Find evidence. Open a citation. Show the optional explanation consent panel. | “An explanation must trace back to a positive match. Provider failure leaves the ranking available.” Generate only in an authorized adult setting with confirmed cost controls. If unavailable, show the retrieved passage and identify it as local evidence. |
| 3:00–4:00 | Browse Registered Nurses, 29-1141.00. Compare skills, explicitly choose Writing as an objective and request a roadmap. | “An importance rating describes an occupation. Choosing to learn a skill is the student's decision. A missing resource is disclosed.” |
| 4:00–4:45 | Open Dashboard. Demonstrate storage consent, save a plan with an available step, update progress and reload. Withdraw consent and delete the disposable account. | “The server recomputes saved plans and scopes records to their owner. Progress does not verify skill mastery.” |
| 4:45–5:40 | Open Research lab, show both result groups and the GCN diagram. | “Ridge led the original test. GMF led the later validation sweep. Different students and selection methods prevent a direct improvement claim.” |
| 5:40–6:35 | Return to Your profile. Load Spatial thinker in the questionnaire, validate and explore. Switch between GCN, GMF, fusion and shared matches. | “These are predictions for fictional responses. Fusion equals GMF because selection assigned zero weight to GCN. The shared view averages positions only where both methods have evidence.” |
| 6:35–7:00 | Clear answers. Return to Research lab and show the paired graph control and close with the research limitation. | “The graph difference changed direction across seeds. We froze the candidates for an independent future study.” |

If time is short, use the [four-minute research walkthrough](research_demo.md#four-minute-review-script). A missing hosted response is a limitation to state. Do not present a stored screenshot or local extract as a fresh provider response.

## Viva questions and answers

### Purpose and requirements

1. **Who is the system for?** Students across disciplines who want to explore occupations and learning goals. A completed degree and employment history are unnecessary.
2. **What does the project contribute?** A traceable exploration workflow, evidence-gated explanation, explicit uncertainty in skill comparisons and an auditable empirical comparison on a distinct interest task.
3. **Why avoid a suitability percentage?** A matching rule measures overlap. There is no calibrated probability of satisfaction, employment or success.
4. **What happens with an empty profile?** Validation permits incomplete data. Ranking can abstain and direct the student to browsing.
5. **Can O*NET determine Indian eligibility?** No. The taxonomy describes US occupations. Local qualifications need separately verified jurisdictional sources.

### Architecture and retrieval

6. **Why use FastAPI and React?** Typed request validation separates the service contract from browser state. React can invalidate stale results as the profile changes.
7. **Why keep Neo4j optional?** The same generation of public observations supports local traversal and separate Cypher inspection. A database outage need not disable exploration.
8. **Why are the graph counts different?** The full graph preserves software and distinct observations. The GCN projection uses 1,142 nodes and 39,540 undirected edges after filtering and collapsing duplicate endpoints.
9. **How do aliases differ from embeddings?** An alias is an explicit mapping. An embedding offers a continuous similarity signal that may confuse senses of a word.
10. **How is lexical ranking ordered?** Sort interest and activity evidence first, preparation second, then stable title and code. Each term contributes its best eligible fact.
11. **Why cap semantic candidates?** Limiting matches per input restricts noisy expansion. The chosen threshold and cap still require relevance evaluation.
12. **What is retrieval grounding?** A claim is linked to a retrieved, canonical occupation passage and a reason that actually contributed to ranking.
13. **Can Gemini invent a citation?** It can propose an invalid one. The backend checks the exact tuple and rejects the selection before rendering.
14. **Does a correct citation prove a useful explanation?** No. It establishes source correspondence. Independent reviewers must assess relevance, support, clarity and usefulness separately.
15. **What happens on a timeout?** The interface reports an error, keeps matches available and requires renewed consent for another request.

### Student control and storage

16. **How are uploaded files handled?** Size, type and signature checks precede bounded subprocess parsing. The student reviews extracted proposals before merging.
17. **Why reject a scanned PDF?** The current parser reads text without OCR. A blank extraction is disclosed instead of manufacturing content.
18. **When does a skill become a learning need?** A qualifying important skill must have an explicit absence report. Students may also select voluntary goals.
19. **Does a résumé verify possession?** No. Confirming extracted wording creates a résumé-derived self-report.
20. **How are resources ordered?** Prerequisites are topologically sorted. The planner reuses selected resources, filters fees and uses time or format preferences. Greedy selection may miss a global optimum.
21. **Why use SQLite?** It simplifies a local single-host demonstration and supports transactions and cascading deletion. Concurrent production workloads require further testing.
22. **How is ownership enforced?** Session authentication, request checks and owner-scoped queries bind saved items to the signed-in student. Composite foreign keys protect dependent records.
23. **Does feedback become a training label?** No. Feedback has a separate consent purpose. A research study requires its own approval, consent and protocol.
24. **What is needed before deployment?** Access and abuse controls, HTTPS, operational isolation, privacy review, recovery and deletion testing, accessibility review and monitoring. See the [deployment gates](deployment.md).

### Experimental method

25. **What is the dependent variable?** An individual 1–5 reported occupation-interest rating. It is neither job placement nor a skill score.
26. **Why exclude some jobs?** Ambiguous, unsupported or colliding mappings would attach an outcome to an uncertain occupation. The retained 48 still require independent review.
27. **Why are there 291 analysis units?** One repeated modeled vector was collapsed among 292 IDs to reduce leakage. The two people could have been distinct.
28. **Why split by student?** A rating-level split would let the same student influence fitting and evaluation, measuring a different task.
29. **How were missing values handled?** Training means impute predictors with missing flags. Missing ratings are masked. Unknown outcomes never become negative labels.
30. **Why reverse two items?** They are negatively phrased. Raw agreement is keyed with eight minus the response. The archived items already use that direction.
31. **Why include ridge?** It estimates regularized per-job effects and tests whether extra neural complexity improves on a simple feature model.
32. **How does GMF handle new students?** A projection of questionnaire features replaces a learned student ID. It still relies on factors for known jobs.
33. **How does GCN use the graph?** Normalized messages aggregate neighboring concept features. A student projection interacts with the learned occupation representation.
34. **What is oversmoothing?** Representations become too alike to discriminate jobs. The original high pairwise cosine values are consistent with this mechanism but do not prove causation.
35. **Why an ordinal head?** Four ordered thresholds preserve the order of the five levels. One plus the sum of exceedance probabilities yields an expected rating.
36. **Why combine ranking and ordinal objectives?** Pairwise loss emphasizes relative order while ordinal loss constrains rating magnitude. Pairwise-only fits showed larger rating errors.
37. **Why does fusion equal GMF?** Validation chose the endpoint with zero graph contribution. Displaying equality documents an unsuccessful attempt at improvement.
38. **How was the graph effect isolated?** The matched model retains the trainable architecture and replaces propagation with identity. The mean validation difference was 0.0010 NDCG@10 and its direction varied.
39. **Why measure NDCG and errors?** NDCG emphasizes graded interests at high ranks. MAE and RMSE measure deviations in rating units and can favor different models.
40. **How were confidence intervals calculated?** The original evaluation resampled 44 students with replacement 1,000 times and took percentile limits. The same resampled students were used for paired contrasts.
41. **Why can’t 0.6572 be compared directly with 0.5830?** The former is a selected validation mean across seeds. The latter is a single original held-out result on different students.
42. **Why use three seeds?** To inspect initialization sensitivity. They do not triple the number of independent students.
43. **What did caching improve?** Fixed occupation vectors are computed once for a frozen snapshot. Warm latency excludes index loading, preprocessing and HTTP transport.
44. **How can another examiner reproduce the work?** Use the [public setup](../README.md), indexed figures and aggregate reports. Exact private inference requires the separately controlled bundle and matching graph digest.
45. **What would establish external validity?** A preregistered evaluation of the locked configurations with reviewed mappings, appropriate authorization, a fresh cohort and student-level uncertainty estimates.
46. **What changes if I edit a résumé skill?** The skill can affect preparation evidence, semantic matching, the shared view and planning. With academic answers fixed it cannot change a pure neural rating.
47. **Why do some occupations disappear?** Only 48 codes have a provisional model mapping. The shared view further requires an eligible semantic match. Return to full-catalogue matching for broader coverage.
48. **Is fusion a second vote for GMF?** No. The selected coefficient makes fusion identical to GMF. The shared view counts one fused position and one semantic position.
49. **Can Gemini explain the neural score?** It has no access to neural factors or ratings. A cited occupational fact provides context. It establishes no causal explanation of the score.
50. **What does exact parity prove?** The main interface and lab returned identical predictions for the tested inputs. A preprocessing error shared by both could still pass. Predictive validity requires independent outcomes.
