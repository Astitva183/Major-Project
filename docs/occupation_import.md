# O*NET® occupation import and validation

Implemented 2026-10-11. The import milestone was offline and added no career API or frontend feature. The subsequent [career browsing milestone](career_browsing.md) now consumes its CURRENT generation read-only. Ranking, graph export and evidence retrieval now use the verified catalogue.

## Exact source and reuse record

- Release: **O*NET 31.0 Database, August 2026**; the release/date are also stated in the archive's `Read Me.txt`.
- Official release listing: https://www.onetcenter.org/db_releases.html
- Exact full text archive: https://www.onetcenter.org/dl_files/database/db_31_0_text.zip
- Downloaded 2026-10-11; observed size **13,183,034 bytes**.
- Observed SHA-256: `6883548adf5fde64cf6f801b35d15519c9225f2732c3cab0e281c652d16b23a9`.
- Release dictionary: https://www.onetcenter.org/dictionary/31.0/excel/
- Database terms: https://www.onetcenter.org/license_db.html
- License: https://creativecommons.org/licenses/by/4.0/

The checksum was computed from the official HTTPS download and pinned by this project. It is not a publisher-signed checksum. A different archive is rejected; changing releases requires review of files, schema, terms, fixtures and checksum, not editing a CLI release label.

The archive README advertises `https://www.onetcenter.org/dictionary/31.0/text/`; that URL returned HTTP 404 during implementation. The working release-specific Excel dictionary was inspected for fields, references, optionality and scale meaning, and actual TSV headers were inspected directly in the official archive. Excel includes denormalized Title/Scale Name columns that the text tables do not contain. The importer intentionally validates the text headers, not the Excel headers. Both dictionary URLs are retained in the manifest.

CC BY 4.0 permits reuse/adaptation with credit to the release and USDOL/ETA, a license link and indication of changes. The manifest includes these notices, the O*NET trademark notice and a non-endorsement statement. This license covers the downloadable database; it does not automatically cover other website content or career-exploration instruments. No Interest Profiler questionnaire was copied. See [reuse register](reuse.md).

## Obtain and import locally

Use the existing Python environment; no additional dependencies are required. From the repository root in PowerShell:

```powershell
# Download once from the official release archive; raw files are ignored.
Invoke-WebRequest -Uri 'https://www.onetcenter.org/dl_files/database/db_31_0_text.zip' -OutFile 'data/raw/db_31_0_text.zip'
Get-FileHash -Algorithm SHA256 'data/raw/db_31_0_text.zip'

# Substitute the actual download date. Keep it unchanged on subsequent imports.
.\.venv\Scripts\python.exe -B -m scripts.import_onet --source-zip data/raw/db_31_0_text.zip --output-dir data/processed/onet-31.0 --retrieved-at 2026-10-11
```

A teammate may instead download **31.0 → Text** from the official release listing into the same path. Do not unzip it. The importer performs no network access and does not silently obtain a newer release. Relative arguments resolve against the repository root. Module invocation assumes the root working directory; absolute script invocation also works from elsewhere.

Exit status is 0 on success and 1 on validation/import failure. Argument errors return argparse's nonzero status. Diagnostic messages identify table/row/category; source validation errors are counted with up to 20 examples. On failure, `validation_failure.json` is written in the output directory and an existing CURRENT pointer is preserved. A successful run removes a previous failure report. Filesystem permission failures can prevent writing diagnostics.

## Selected source scope and actual full-release counts

All rows of these nine tables were imported from the full archive, without occupation/discipline filtering or sampling:

| Source table | Source rows | Imported rows |
| --- | ---: | ---: |
| Occupation Data | 1,016 | 1,016 |
| Content Model Reference | 3,006 | 3,006 |
| Scales Reference | 33 | 33 |
| Career Interest Types | 8,307 | 8,307 |
| Specific Interest Areas | 73,062 | 73,062 |
| Essential Skills | 18,200 | 18,200 |
| Transferable Skills | 45,500 | 45,500 |
| Work Activities | 74,702 | 74,702 |
| Software Skills | 31,821 | 31,821 |

**Full-release validation failures: zero.** Counts are source observations, not numbers of distinct skills: a skill/activity may have separate importance and level observations. A broad interest may have a profile rating or a high-point code. No scale is converted into a recommendation score.

The milestone imports occupation-to-element relationships from the rated domains and software examples. General Work Activities are included. Tasks, intermediate/detailed activities, skill-to-activity crosswalks, illustrative-interest crosswalks, education, experience, job zones, abilities, knowledge, job titles and other release tables are outside this selected scope; their presence in the ZIP does not imply they were imported. In particular, no entry-requirements collection was created.

## Normalized local contract

`CURRENT.json` identifies one complete generation by hash and records the manifest hash. Resolve it before reading any data. That generation contains:

- `catalogue.jsonl`: one record per unique occupation ID, sorted by ID. Fields: `occupation_id`, `title`, `description`, `source`, `source_file`, `career_interest_types`, `specific_interest_areas`, `essential_skills`, `transferable_skills`, `work_activities`, `software_skills`.
- `elements.json`: source element IDs, names and nullable descriptions.
- `scales.json`: source scale IDs/names and numeric minimum/maximum.
- `coverage.json`: selected source/imported row counts, missing counts for every source column, validation failures, occupations lacking each relationship family, and examples/counts for all observed SOC major groups.
- `manifest.json`: release, publisher, source URL, archive checksum, actual acquisition date, US scope, unassessed India applicability, dictionary/terms/license links, attribution, transformation list, importer checksum, selected member checksums and output checksums/sizes.

Each occupation carries source/release provenance. Relationships retain element ID/name/nullable description, source file and row. Rated observations retain original `scale_id`, scale name, value, update date, domain source and available sample/statistical fields. Suppression and relevance flags remain true/false/null. Software records preserve workplace examples and hot/in-demand flags separately from ratings.

Whitespace is normalized; source blanks and `n/a` become null. A family with no source rows is null, **not** an assertion that the occupation needs no skills or that a student lacks them. Explicit zero ratings remain zero. Null statistics are not zero or false. No student profile or skill assertion is processed.

Checks reject changed/reordered/extra headers, wrong row widths, absent/empty required tables, missing required values, duplicate occupation/element/scale IDs, duplicate relationship keys, dangling occupation/element/scale references, inconsistent element names, wrong element/scale domains, invalid/nonfinite numbers, ratings outside source ranges, invalid flags and malformed update dates. Optional missing statistics/descriptions are reported without inventing values.

## Repeatability and publication

Validation finishes before publication. Files are written into a temporary sibling generation and renamed as a complete directory; CURRENT is then replaced atomically. Repeated source bytes, acquisition date and importer code reuse the same generation, verifying existing output bytes rather than appending records. Different source/code/provenance creates a separate generation; consumers must read CURRENT, not concatenate directories. Old generations are retained for inspection; no automatic recursive cleanup occurs. Do not run competing writers against one output directory. This is local development publication, not a production durability/locking guarantee.

Source ZIP and generated records/reports are ignored under `data/raw/` and `data/processed/`. No real occupational dump is committed. Reviewed, authored, nonpersonal test tables are in `backend/tests/fixtures/onet31_synthetic.json`; their README explains their synthetic status. They are not student relevance labels.

## Missingness, coverage and inspected examples

All occupation IDs, titles and descriptions were present. Source element descriptions were missing in **2,419 / 3,006** rows. Essential/transferable skills each have `Not Relevant` missing on importance observations: **9,100** and **22,750**, respectively. In Work Activities, missing counts were: N **738**; standard error **21,074**; lower/upper confidence bounds **21,098 each**; suppression flag **20,418**; relevance flag **37,351**. Other selected source columns had no missing values. The full generated coverage report includes zero counts too.

| Relationship family | Occupations with no source rows |
| --- | ---: |
| Career interest types | 93 |
| Specific interest areas | 125 |
| Essential skills | 106 |
| Transferable skills | 106 |
| General work activities | 105 |
| Software skills | 93 |

The catalogue spans **23 SOC major groups**. Representative records inspected include `27-1013.00` Fine Artists, Including Painters, Sculptors, and Illustrators; `29-1141.00` Registered Nurses; `19-1013.00` Soil and Plant Scientists; `23-1011.00` Lawyers; `17-2051.00` Civil Engineers; `25-2021.00` Elementary School Teachers, Except Special Education; and `11-1011.00` Chief Executives. Each inspected record has 9 broad-interest, 82 specific-interest, 20 essential-skill, 50 transferable-skill and 82 general-activity observations, plus occupation-specific software examples. These examples demonstrate imported breadth; they do not establish a validated academic-discipline coverage threshold.

O*NET describes the US economy. Occupational associations and ratings are not Indian licensing rules, admissions criteria, qualification equivalences or individual eligibility decisions. Observation dates vary and can predate the release by years (the inspected fine-artist skill rating dates to 07/2017). Source interest data can have machine-learning/expert provenance; that is not a model trained by this project or a validated assessment of this application's students. Some occupations lack source observations. Preserve source scope, dates, flags and unknowns in any later feature.

Undergraduate audience and India pathway guidance remain provisional. Canonical mappings from student language, India-specific entry sources, ranking rules, labels/evaluation and academic GCN/GMF requirements remain future decisions.
