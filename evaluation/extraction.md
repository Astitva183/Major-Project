# Résumé skill extraction protocol

Evaluate the software's suggestions before any student selection. This is
separate from career relevance, proficiency, document layout analysis and
education, project or certification transcription quality.

## Collection and annotation

1. Freeze the code revision, catalogue generation, supported languages, sampling
   frame, target sample size and inclusion rules **before** running the parser.
   Use one independent author per document and separate development cases from
   the final set by author. Exclude related versions and near-duplicates manually.
   Record format, eligibility, exclusions and failures in a private study log.
2. Use only text-based PDF or DOCX up to 2 MiB. For real documents obtain
   supervisor/institutional approval and separate informed permission for
   de-identification, independent annotation, local processing, retention and
   aggregate reporting. Honour withdrawal before running. Never repurpose
   uploads, saved profiles, dashboard data or study enrolment for this task.
   Remove contact details and third-party information before freezing bytes.
3. Two reviewers independently inspect each rendered document without seeing
   predictions. Using the pinned skill names, descriptions and element IDs,
   mark explicitly claimed skills, including unambiguous equivalents. Exclude
   negations, aspirations, job requirements and skills merely inferred from a
   course, credential or project title. Record ambiguous phrases privately,
   resolve disagreements with an adjudicator and freeze the agreed unique ID
   set. An empty list means reviewed and no qualifying mentions. Never use
   empty lists for missing reviews. Keep the evidence spans and decisions
   private. Reviewers should document the same rubric for independent replication.
4. Store documents and manifest in an access-controlled unsynced directory
   outside the checkout or under ignored `private/`. Use random lowercase
   filenames without personal identifiers. Never publish the manifest, mapping,
   keys or files. Check permission and approved destruction dates manually.
   The CLI checks attestations, not their truth.

## Reproduction

Install the résumé extra and import the catalogue. From the repository root
run these commands in the project environment.

```sh
python -m evaluation.extraction --schema
python - <<'PY'
from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
s = CatalogueRepository(get_settings().catalogue_path).snapshot()
print(s.generation)
for c in s.skill_concepts:
    print(c.element_id, c.name, c.description)
PY
```

Create `manifest.json` beside the approved files with these fields.

| Field | Meaning |
|---|---|
| purpose | `approved_study` for approved research or `designed_cases` for reviewed fictional software cases only |
| approval_ref | Private approval identifier for a study, JSON null for designed cases |
| catalogue_generation | Exact printed generation |
| references | Nonempty list of objects with the fields below |
| document | Unique basename ending in .pdf or .docx |
| sha256 | Lowercase SHA-256 of the frozen bytes, e.g. obtained with shasum -a 256 |
| permitted, independently_reviewed | Both JSON true only after the corresponding checks |
| skills | Adjudicated list of unique catalogue element IDs |

```sh
python -m evaluation.extraction --folder private/extraction --output evaluation/results/extraction-v1
python -m pytest backend/tests/test_extraction.py
```

Use a fresh output directory for each frozen run. Invalid records, duplicate
hashes, unsupported input, catalogue changes or parse failures stop the run.
Report failure counts separately. Never silently drop failures or tune on a
held-out set. Report coverage of the eligible set alongside any conditional
quality results. JSON and Markdown contain aggregates. Preserve the private
manifest matching its reported digest, dependency versions and code revision.

## Estimand

For each document count each ID once. Primary predictions are unique exact
mappings. The secondary set also includes every ambiguous and approximate option,
so an extra alternative incurs a false positive. This measures the review burden.
A match is a true positive, an extra ID a false positive and a missed ID a false
negative. Sum counts across documents for micro precision TP/(TP+FP), recall
TP/(TP+FN) and F1 2TP/(2TP+FP+FN). Empty predictions with positive references
score zero recall and F1. Zero denominators are undefined (JSON null). Macro
means use defined document values only and include denominators and a descriptive
95% bootstrap interval when at least two contribute (1,000 replicates, seed 42).
Designed cases test implementation and cannot estimate real-world accuracy.
