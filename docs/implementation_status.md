# Implementation status

CC-SK4 is the only ranker exposed by the application. The student reviews manual or extracted claims, resolves conflicts and confirms canonical concepts. The API supports context lookup, scoring, score inspection and optional grounded explanations. Comparison, preparation guidance, gap review and learning plans follow ranking. Optional accounts support consent, saved outputs and deletion. Older snapshots can remain visible as history.

The application uses the frozen SK3 evidence checkpoint with the SK4 context overlay. No questionnaire, alternate model selector or research service is required. The [method](primary_methodology.md) describes the evaluation boundary. [Verification](verification.md) records the consolidation for review. Academic sign-off is pending.

## Student journey

Students can start with manual skills, review a PDF or DOCX, or browse occupations directly. The skills page separates confirmed context from optional background notes. Students review their self-reported skills before requesting matches. Each suggestion shows direct overlaps when available, with comparison and learning actions before the technical score inspection. The Home page links back to matches during the current exploration. Refreshing clears unsaved work.

The browser suite can use separate loopback ports while the application is running. Set TEST_WEB_PORT and TEST_API_PORT when invoking `bash frontend/tests/local.sh`. The test backend uses a temporary database and accepts the selected test origin.
