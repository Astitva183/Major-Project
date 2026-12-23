# Initial career exploration preview

Historical design record. See [current capabilities](../README.md) and [release verification](verification.md) for subsequent implementation.

Implemented 2026-10-12. This is a deterministic, **unvalidated exploration baseline**, not an assessment, career assignment, suitability percentage or prediction of success. Undergraduate students across disciplines and India for future pathway guidance remain **provisional** product assumptions. The preview uses US O*NET occupational facts; it cannot establish Indian entry requirements or individual eligibility.

## Run and student journey

Use the existing [README setup](../README.md) and [O*NET 31.0 acquisition/import command](occupation_import.md#obtain-and-import-locally). The ignored catalogue is not included in a clone. No new packages, credentials or services are needed. Start FastAPI and Vite as before.

1. Complete any optional profile details and choose **Validate profile**. Inspect the normalized, unsaved response.
2. Choose **Explore careers for me**. Only this separate action sends the validated profile already held in tab memory to the preview endpoint.
3. Review 5–8 possibilities with interest/activity alignment separate from existing preparation. Expand **Check this match** for the complete source fact, input mapping and source locator. No numeric matching points are displayed as a student score.
4. Open a linked occupation in the existing detail view; **Back to your exploration** restores the in-memory list. Editing a profile invalidates its old preview; validate again and explore again. A reload clears profile/results, and opening Results directly prompts for a profile.
5. Sparse, ambiguous, unmatched, overly broad or insufficiently supported input gets a helpful response and browsing links. Errors offer retry and editing without losing form entries. No suggestions are padded with unrelated catalogue rows.

All student input and output is request-scoped on the backend. Only occupation-source features are cached. Profiles, previews and profile bodies are not persisted or logged; no hosted provider receives them. HTTP responses remain `no-store`. Education, resumes and professional experience are not requirements.

## Request and response

`POST /recommendations/preview` accepts **StudentProfile directly**, with exactly the validation/normalization and old-payload handling used by `/profiles/validate`; there is no new profile wrapper. `{}` remains valid but is insufficient for exploration. Invalid combinations return the existing privacy-aware 422 errors, without echoing invalid input bodies.

```json
{"interests":["visual arts","illustration"],"skills":[]}
```

The [preview response contract](../backend/app/schemas/preview.py) contains:

- `status`: `ready` or `insufficient_information`; `persisted: false`; `message`; versioned `method: lexical-exploration-v2`.
- `suggestions`: 5–8 supported occupations for ready, otherwise empty. Each has `occupation` (the existing career summary/source), sequential `rank`, `interest_alignment`, `existing_preparation`, `reported_absence_context`, and separate internal integer `ranking_factors`. These matching points are not probabilities, percentages or validated suitability.
- Every reason identifies `occupation_id`, `input_field`, normalized `input_text`, `matched_term`, canonical `matched_tokens`, `match_method`, exact `fact_text`, `source_field`, `source_file`, nullable `source_row`, `element_id`, `date`, `scale_id`, `value`, and actual integer `contribution`. Occupation-level source metadata supplies the publisher, release, archive URL/hash, acquisition date, US scope and license. Title/description facts have null relationship locators, not invented row/date values.
- `matched_occupation_count`: count with any positive lexical evidence before truncation, not the number proven suitable. `input_notices`: ignored, unmatched, equivalent, ambiguous or broadly shared input. `source`, `generation`, `attribution`, and `browse_url: /#career`.

If no positive usable terms remain, the endpoint returns insufficient information **before reading the catalogue**, with null source/generation/attribution. For usable terms it needs the catalogue: missing or corrupt source data returns the same structured 503 `catalogue_missing`/`catalogue_corrupt` errors as browsing. No fallback data or fabricated recommendations. Profile validation and health still work independently.

The original speculative recommendation contract was retired during release review. They are not the MVP response: this milestone does not create educational prerequisites, learning resources or LLM explanations. The new route is additive; the profile and browsing contracts are unchanged. No persistence migration is needed.

## Exact baseline v2 policy

Code: [baseline.py](../backend/app/services/ranking/baseline.py), [occupation_facts.py](../backend/app/repositories/occupation_facts.py).

**Eligible source facts.** Occupation title and description, plus names of broad interests, specific interest areas, essential/transferable skills and general work activities. Generic relationship definitions are displayed in career detail but no longer rank: their example words caused out-of-context matches. Declared skills (including absence context) match only essential/transferable skill names, never titles, interests or activity prose. Interest observations must be OI ≥ 4 (the inspected release uses an OI scale of 1–7). Skill/activity observations must be IM ≥ 3 (importance scale 1–5). Observations explicitly suppressed or marked not relevant are excluded. Unknown flags stay unknown. Display ranks, high-point codes, level scales and software examples are not ranking features. Presence of a low-valued element in the catalogue is not evidence of alignment. These thresholds are engineering choices, not validated relevance cutoffs.

**Text mapping.** Apply Unicode NFKC, case-folding, Unicode word tokenization and the finite stop-word list in code (articles/connectives and generic wording such as “I,” “enjoy,” “work,” “career,” “help,” “people”). Ignore negative/ambiguous wording containing the explicit markers in code (`not`, `no`, `never`, `dislike`, `hate`, `avoid`, `don`, `dont`, `without`); do not reverse it into an interest. Every remaining input token must be present in **one eligible fact** after the same normalization. Order does not matter; tokens cannot be assembled from unrelated facts. Substrings, fuzzy matches, embeddings and unlisted synonyms are not used.

Finite variants, applied symmetrically to input/source: artists→artist; painting/paints/painter/painters→paint; drawing→draw; nursing/nurses→nurse; animals→animal; plants→plant; crops→crop; teaching/teacher/teachers→teach; mathematical→mathematics; farming/farms→farm; illustrators/illustrator→illustration; agricultural→agriculture. These are inspectable lexical choices, not an ontology or inferred student attributes.

Whole-input alternatives are limited to:

| Student wording | Explicit alternatives |
| --- | --- |
| helping people | patient care; social service |
| visual storytelling | illustration; graphic design |
| sustainable farming | agriculture; farm |
| working with animals | animal |

The original wording also remains eligible. Alternatives must still match actual eligible source text; their use is returned as `explicit_alias`. Mappings describe the algorithm's interpretation and can be wrong; they do not certify intent. Students can inspect/change the wording. There is no translation or unrestricted semantic expansion.

**Contributions and ordering.** For each input choose one best matching fact: title **4**, description **3**, relationship name **2**. Relationship definitions contribute nothing in v2. Tied facts use the fixed order title, description, broad interest, specific interest, essential skill, transferable skill, activity; name precedes description, source order breaks remaining ties; original wording precedes aliases. Repeated source scales or additional matches for the same input never inflate its contribution.

Let `A = sum(best contributions for interests + preferred activities)` and `P = sum(best contributions for subjects + has_skill statements)`. Order by **A descending, then P descending, then case-folded title, then ID**. Preparation cannot override a stronger alignment value. Equivalent canonical alternative sets count once per dimension, in field/input order (interests before activities; subjects before skills); duplicates are disclosed. Numeric source ratings only decide fact eligibility, never multiply these points. Subjects mean exposure, not interest/mastery; `has_skill` means a student's declaration, not external confirmation. Proficiency does not increase points.

**Sufficiency.** At least five distinct base occupations must have positive evidence, and at least one supplied positive term must match between 1 and half the catalogue's occupations. A common term matching more than half cannot start personalization alone; it may still contribute alongside a discriminating term and is flagged `broad_match`. Collapse candidates sharing the O*NET base code before the decimal to their strongest representative; on equal factors prefer `.00` if available, otherwise the existing title/ID order. Return the first eight retained representatives, or five to seven if that is all the supported bases. This does not guarantee semantic diversity across different codes. Otherwise return insufficient information and browsing. This is a provisional engineering guardrail, not a validated completeness test.

**Missingness and absent skills.** Unknown/omitted skills add no evidence and are never classified as gaps. `does_not_have_skill` has zero ranking contribution and does not exclude any occupation. Where that named skill has an eligible source match in a returned occupation, a separate self-reported absence context with contribution 0 is shown for reflection; it is not an entry requirement or assessed deficit. No matching preparation evidence does not prove unpreparedness. Missing source data remains missing, never negative evidence.

Education details, goals, work preferences, jurisdiction and proficiency are preserved by profile validation but deliberately unused in this first baseline. No geographic, qualification or resume filter. A profile consisting only of those fields cannot produce a preview.

## Efficiency and reproducibility

The existing lazy, checksum/schema-validated catalogue load builds source facts along with the browsing index. Repeated source text shares token sets through a load-local **source-only** cache; student terms are never cached. Warm previews match in-memory facts and do not reparse the 113 MB catalogue. CURRENT/file metadata changes rebuild the snapshot including facts, under the existing lock. Startup still performs no data I/O and imports no optional AI/database clients. This expands the source index's memory/first-load work; each backend worker owns its own copy. Trusted-local cache/tamper limitations from [browsing](career_browsing.md) still apply.

## Known failure cases and remaining evaluation

- Painting can mean visual art, construction or industrial coating. Plant can mean vegetation or a power plant. All-token matches do not resolve word sense or intent; check the actual fact rather than trusting rank.
- Exact token matching misses paraphrases, plurals not in the finite list, spelling mistakes, other languages and specific terminology. A valid narrow interest with fewer than five supported occupations gets an insufficient result rather than padding.
- Generic relationship definitions are excluded in v2, reducing one known source of noise. Occupation descriptions and named elements can still be broad; numeric thresholds and lexical weights are not validated against students or expert judgments. Common skill matches can create many candidates and alphabetic ties.
- Long multi-topic sentences can fail the all-token rule. Negation markers conservatively reject some valid phrases. Multiple distinct inputs can favor occupations with richer available source text. No diversity, fairness or calibration claim is made.
- Advanced careers can appear for undergraduates because qualifications/licensing are not modeled. None of these suggestions assert that the student can currently enter the career, particularly in India. Occupation observations can predate release 31.0 and include source AI/Expert or Machine Learning/Expert methodology; no model was trained here.
- Confirm audience/scope, review mappings/weights/thresholds with students and experts, and agree an independent evaluation rubric before suitability-quality claims. Suitable permissioned labels, splits/baselines and academic GCN/GMF requirements remain unresolved. No trained model, RAG, LLM, account, resume parser, course recommendation or deployment was added.

Actual examples and checks are recorded in [verification.md](verification.md). They are software/evidence consistency checks, **not a validated recommendation evaluation**.

## Professor-demo review — 2026-10-12

v2 replaces v1 (`41061d1`) after a 13-profile fictional debugging review. Changes: named relationship facts only, declared skills restricted to skill names, three explicit inflection variants, one representative per base occupation, and clearer no-preparation-match wording. Request/response shape and profile semantics are unchanged except the versioned `method` value. No models or dependencies added. [All before/after suggestions and actual reasons](demo_evaluation.md); [three-minute walkthrough](professor_demo.md). This small set informed changes and is not held-out or validated relevance evidence.
