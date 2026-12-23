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

The existing frontend and ranking preview have not yet been integrated
with this endpoint. Next: evaluate non-exact mapping with reviewed examples,
develop an optional versioned semantic encoder, and confirm mappings before
using them in ranking or gap analysis.
