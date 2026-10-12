# Read-only career browsing

Implemented 2026-10-11 using the O*NET 31.0 normalized catalogue imported in `09fbf3f`. No new data acquisition, profile changes, recommendations, graph/model, Indian entry requirements or deployment are included. Undergraduate students across disciplines and India as a future pathway target remain **provisional** assumptions.

## Run locally

Follow [README setup](../README.md), then [obtain and import the pinned official release](occupation_import.md#obtain-and-import-locally). Raw downloads and generated data are ignored and do not accompany a clone. The exact import command, from the root, is:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at YYYY-MM-DD
```

Replace `YYYY-MM-DD` with the actual acquisition date; retain that date on reruns. Start the backend and frontend as in README and choose **Browse careers**, or visit `http://127.0.0.1:5173/#career`. Search a title/code, open an occupation, and expand any relationship section or its source observations. Back to career search preserves the query/page; browser history works. Search covers titles and codes only, not descriptions or relationship names. No account, education, resume or profile submission is needed.

Optional backend `CATALOGUE_PATH` defaults to `data/processed/onet-31.0`, resolved from the repository root. Point it to the import output directory containing CURRENT.json, not a generation directory. Restart after changing configuration. The frontend uses the existing `VITE_API_BASE_URL`; no new dependencies or services are required.

## API contracts

`GET /careers?q=nurse&page=1&page_size=20`

- `q`: optional, maximum 120 characters; surrounding/repeated whitespace normalized; case-insensitive substring match on title **or** O*NET-SOC code. Empty means all occupations.
- `page`: 1 through 1,000,000. `page_size`: 1 through 50, default 20. Invalid parameters return 422.
- Stable ordering: Unicode case-folded title, then occupation ID; independent of query relevance. Total is the count after filtering.
- Response: `items`, `total`, `page`, `page_size`, `total_pages`, `has_next`, `has_previous`, normalized `query`, `generation`, `source`, `attribution`.
- Each item: `occupation_id`, `title`, nullable `description`, `source_file`, `source`. Empty queries with no matches return 200, `items: []`, `total: 0`, `total_pages: 0`, both navigation flags false. A page beyond the final page returns 200 with empty items and unchanged total/page information; it does not silently substitute another page.

`GET /careers/29-1141.00`

- Response: `career`, `generation`, `attribution`. Career includes the summary fields and nullable arrays `career_interest_types`, `specific_interest_areas`, `essential_skills`, `transferable_skills`, `work_activities`, `software_skills`.
- Rated observations include `element_id`, `name`, nullable element `description`, `source_file`, `source_row`, `scale_id`, `scale_name`, `value`, source `date`, `domain_source`, nullable `n`, `standard_error`, `lower_ci_bound`, `upper_ci_bound`, `recommend_suppress`, `not_relevant`. Statistics not present on an interest observation are explicitly returned as null.
- Software observations include element/source fields, `workplace_example`, nullable `hot_technology` and `in_demand`.
- `source` includes publisher, release/date, exact source URL, archive SHA-256, acquisition date, jurisdiction, unassessed India applicability and license URL. Every relationship inherits that occupation provenance and additionally retains its original source file/row/date. Generation is the manifest digest. Original scale values are retained, without normalization or suitability scores. The UI withholds values marked for suppression while retaining their source metadata; the API preserves the original observations.
- Null/empty relationship data is displayed as **No data reported**, never as proof that an occupation has no relevant skills/interests. Missing descriptions/statistics and unknown flags remain null, separate from explicit false or zero. The source refers to US occupational facts; it does not establish Indian eligibility or current local hiring demand. Observation dates can predate release 31.0. Full Pydantic contracts are in [careers.py](../backend/app/schemas/careers.py) and local OpenAPI `/docs`.

Errors use `{"detail":{"code":"…","message":"…"}}`:

| HTTP | Code | Meaning / recovery |
| --- | --- | --- |
| 404 | `career_not_found` | Unknown occupation ID in an available catalogue; return to search. |
| 503 | `catalogue_missing` | No CURRENT.json; obtain/import source data first. |
| 503 | `catalogue_corrupt` | Invalid pointer, missing generation/files, bad manifest or catalogue checksum/count, schema/provenance conflict, duplicate ID, malformed record or read failure; re-import validated data. |

When data is unavailable, both list and detail return 503, including requests for unknown IDs: absence cannot be established without an available catalogue. The browser shows the server message and a retry button; a network failure has a separate connection message. Health/profile validation remain operational. No data is downloaded, substituted or generated on demand.

## Loading and integrity boundary

[CatalogueRepository](../backend/app/repositories/catalogue.py) performs **no I/O at startup**. On first career access it reads CURRENT, verifies the manifest digest, schema version 1, catalogue digest/byte and occupation counts, all record contracts, unique IDs and matching provenance. A single streaming pass stores only summaries/title search text and byte offsets. Subsequent list calls filter cached summaries; detail seeks and validates one record rather than rescanning relationships. Each worker has its own locked, lazily populated index. First access is slower than subsequent requests.

CURRENT content and manifest/catalogue size and timestamp changes invalidate the cache. A verified import generation can become available without restarting; failed generations are cached until those inputs change. No stale valid generation is silently used when CURRENT is broken. This is a trusted local development catalogue, not tamper-proof production storage: after initial hashing, metadata-preserving adversarial edits are outside the cache detection guarantee. Do not edit generation files in place; use the importer. Broken relationship references are validated by the importer; the API checks the normalized schema/integrity rather than rerunning the raw-source import.

The additive routes/settings do not change the profile contract. The former `#career` placeholder becomes browsing, and `#career/{occupation_id}?q=…&page=…` opens detail. Raw/generated data stay outside Git. No profile migration is required. Verification evidence is recorded in [verification.md](verification.md).

## Remaining decisions

Choose and validate Indian qualification/pathway sources before entry guidance. The [exploration MVP](recommendation_preview.md) now implements provisional lexical factors, mappings and missing-information treatment; independent relevance evaluation remains open. Resolve suitable permissioned student-career labels, baselines/splits, academic proposal requirements and whether GCN/GMF are justified before training. Browsing is not evidence of recommendation quality or career-success prediction.
