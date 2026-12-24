# Canonical skill normalization

The endpoint `POST /skills/normalize` accepts a bounded list of skill names.
The verified catalogue snapshot builds a deduplicated index of O*NET essential
and transferable skill element IDs, labels and descriptions, independent of
their occupational importance/level observations. No student text is cached.

Example request:

```json
{"skills": ["Writing", "critical thinkng", "unrecognized skill"]}
```

The response returns the catalogue generation, source and attribution,
with one mapping per input. Mapping statuses:

| Status | Meaning |
| --- | --- |
| exact | Unique canonical label after Unicode, case and whitespace normalization; returns its element ID. |
| ambiguous | Multiple IDs have the same normalized label; ID remains null. |
| candidates | Up to five lexical suggestions, ranked by similarity; ID remains null until reviewed. |
| unmapped | No supported suggestion; ID remains null. |

Approximate suggestions use label token Jaccard overlap of at least 0.6,
or character sequence similarity of at least 0.86 (minimum five characters).
Punctuation is not removed for exact matching. Descriptions are returned for
review, but not searched, to avoid incidental words in definitions.
Ties use normalized label and ID. These provisional thresholds are not
calibrated confidence estimates. This is a lexical baseline, **not**
embedding-based semantic matching and not a proficiency or possession test.

The endpoint does not change the student profile contract, rank careers,
write to Neo4j, or imply external skill verification. It returns the same
503 catalogue error as the browse/preview endpoints when the catalogue
is unavailable. Requests and responses are stateless with no-store headers.
Only catalogue skills are indexed; technologies and specific software are
not automatically mapped to broader skills.

## Supported lookup for CC-SK1

Select **Find supported concepts** for one entered term. POST /skills/normalize?supported=true checks the frozen bundle and filters to its 35 general skill names and 8,601 software examples. Exact labels, reviewed abbreviations and ambiguous Java choices are handled before semantic search. Unmatched terms of at least three characters use the pinned local MiniLM encoder over names only. Return up to five suggestions at cosine ≥ .55. This is an exploratory filter without calibrated precision. Negated requests return no candidates. No profile body or query embeddings are cached. The 8,636 × 384 public matrix is cached by generation and checkpoint, separate from the historical 126-row graph label index.

The reviewed response never selects an ID automatically. Choosing a label resets possession and proficiency to unknown, invalidates any earlier result and requires confirmation. In the local trial “Python programming language” suggested Python, but “spreadsheet analysis with Excel” ranked a specialist product above Microsoft Excel. Review name and category carefully. No broader skill is inferred from a tool. Exact entry remains available if semantic extras are absent.
