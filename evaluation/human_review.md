# Independent evidence and explanation review

Obtain research approval first. Use a frozen, independently authored set of non-personal questions covering occupations, topics, direct wording, paraphrases and deliberately insufficient evidence. Include queries outside the available scope. Keep tuning and final questions disjoint, including close paraphrases. Freeze the question list and answerability criteria before viewing results. Use one independent unit per case. If students, occupations or question families repeat systematically, predefine clustered analysis before treating intervals as confirmatory.

## Collection

1. Give two independent domain reviewers separate copies and pseudonymous reviewer IDs. Calibrate on a separate pilot. Hide system identity, scores, similarity, presentation rank and other judgments. Randomize review order. A third reviewer adjudicates binary disagreements with documented reasons. Preserve the two original decisions. The model never grades itself.
2. For retrieval give reviewers the occupation, topic, query and **every** candidate excerpt with source references in shuffled order. Obtain the candidate pool using `occupation_passages(snapshot, occupation_id)` from backend.app.services.evidence_corpus and filter by topic. Reviewing only returned passages invalidates recall. A passage is relevant if its source content directly answers a material part of the question. Shared vocabulary alone is insufficient. Mark all false when nothing answers. Empty pools are allowed.
3. For explanations first assess answerability from the frozen recommendation trace, occupational evidence and allowed input context before viewing output. Only permit an answer when at least one positive reason has matching source evidence. Keep prompts, provider version, decoding configuration, catalogue/index IDs, redacted input and returned response in a controlled archive. Never make a new hosted call as part of scoring. Use only externally authorized non-personal cases. Record insufficient evidence as abstained. Record service outages, rejected output and timeouts as failure. Do not discard failed cases.
4. For each displayed claim in order, verify citation correctness against the referenced occupation, exact excerpt, field, row, scale and date. Mark support true only when the full statement follows from the source, profile and ranking trace. Inferred proficiency, unsupported eligibility, treating omissions as gaps or inventing causality fail. A mismatched canonical citation automatically fails correctness and grounded support. Check self-report wording separately from occupational evidence.
5. Rate **usefulness** (1 misleading or unusable, 3 relevant but incomplete, 5 helps the student decide what to explore) and **clarity** (1 confusing, 3 understandable with effort, 5 plain, unambiguous and appropriately qualified). Use 2 or 4 for intermediate cases. These reviewer ratings cannot establish student comprehension. Collect student comprehension outcomes in a separately approved study.

## Machine-readable return

Generate the exact JSON schemas with `python -m evaluation.review retrieval --schema` and `python -m evaluation.review explanation --schema`. Use one JSON object per line per mode. Each needs case_id, occupation_id and two distinct reviewers. A Decision contains the booleans first and second. Supply adjudicated only for disagreements. Retain adjudicator identity and justification outside the export.

- Retrieval includes topic, query and relevance keyed by every canonical evidence ID in that topic. The evaluator replays the local retriever at limit 5. Precision uses fixed slots at 1, 3 and 5. Recall and NDCG exclude units with no positives. MRR here is truncated at 5. Small evidence pools constrain precision. The metadata records the index and threshold.
- Explanation includes outcome, answerable, response (unchanged Explanation JSON on success, null otherwise), claims (one citation_correct and supported decision per claim), usefulness and clarity (two integers each in reviewer order). Non-answers require three empty lists. Freeze one system version per input file. Never store the API key.
- Aggregate at case level. Report denominators, raw binary agreement before adjudication, unsupported claim count and per-answer unsupported fraction, correct abstention on unanswerable cases, misses on answerable cases and failures separately. Raw agreement does not adjust for chance. Conditional correctness can look high if a method abstains often. Report all outcomes and review disagreements qualitatively.

Run only after sign-off. Replace the version variables with the registered retriever and generator/prompt revisions.

```bash
python -m evaluation.review retrieval --approved-independent-review --reviews private/retrieval.jsonl --system-version "$RETRIEVER_VERSION" --output evaluation/results/retrieval
python -m evaluation.review explanation --approved-independent-review --reviews private/explanation.jsonl --system-version "$GENERATOR_VERSION" --output evaluation/results/explanations
```
