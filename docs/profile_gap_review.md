# Profile semantics and gap review

Historical design record. See [current capabilities](../README.md) and [release verification](verification.md) for subsequent implementation.

Initial review: 2026-10-02. **Updated after implementation: 2026-10-11.** This document records actual profile behavior, compatibility and remaining gaps. The original review's `present`/`absent` names were draft proposals; the implemented values are `has_skill`/`does_not_have_skill`/`unknown` as requested for this milestone.

The [product definition](product_definition_draft.md) remains a draft for the wider recommendation product. **Undergraduate students across disciplines and India pathway guidance are provisional assumptions**, not eligibility filters or facts inferred about a student. This review records the profile milestone. Subsequent milestones added offline occupation import and [read-only career browsing](career_browsing.md), independently of profiles, then a stateless [exploration preview](recommendation_preview.md) using the same validated profile contract. No profile semantics or migration changed. Learned ranking, training and deployment remain unimplemented.

## 1. Consumer and persistence assessment before editing

Read [AGENTS.md](../AGENTS.md), [implementation status](implementation_status.md), the product/review drafts, [Python profile schema](../backend/app/schemas/profiles.py), [shared validation](../backend/app/schemas/common.py), [profile endpoint](../backend/app/routes/profiles.py), [React form](../frontend/src/pages/ProfilePage.tsx), [TypeScript contracts](../frontend/src/api/types.ts), [API client](../frontend/src/api/client.ts), [foundation tests](../backend/tests/test_foundation.py), [demo fixture](../data/demo/profile.example.json), and related architecture/configuration documents.

Repository search found these actual profile consumers: the React form/typed client, the endpoint, backend tests and the reviewed synthetic fixture. No additional active consumers were found in scripts or ML modules. Unfinished services are documented placeholders. No external consumer is documented; this is not a claim to have inspected systems outside this workspace.

The configured `PROFILE_DB_PATH` did not exist, `storage/` contained only its README, and no SQLite profile files were found in the workspace scan. There is no implemented profile repository, and no root `.env` override was present. **No persisted profiles required migration.** No private record content was opened or modified. The synthetic fixture was updated together with the schema and form; it is not a migration of real student facts.

If persisted profiles or external consumers are introduced later, inventory schema/provenance before migration. An old proficiency rating is not enough to manufacture a possession statement, and an old client-generated study default may need student review.

## 2. Current field-to-purpose map — implemented

All fields concern validation, not recommendation readiness. Text cleanup normalizes whitespace and deduplicates case-insensitively, preserving the first spelling. It does not map ontology terms or verify facts. Supplied short text must be a strict, nonblank string of at most 120 characters; unknown scalar text uses null/omission, not a blank API string. Unexpected fields remain rejected.

| Field | Actual contract / form behavior | Purpose and boundary |
| --- | --- | --- |
| `education` | Optional object, default empty `Education`. Explicit container null remains invalid. | Incomplete exploration allowed; `{}` normalizes to unknown education. |
| `education.level` | Optional text/null; default null; form converts blank input to null. | Context, never inferred as undergraduate from the provisional audience. |
| `education.field_of_study` | Optional text/null; default null; no required major or sentinel word. | Study context, not interests/mastery or a career restriction. Existing literal “Undecided” remains text. |
| `education.stage` | `unknown`, `studying`, `completed`, `exploring`; default `unknown` in API/UI. | Unanswered never becomes an assertion of enrolment/completion. |
| `subjects` | Optional list, default `[]`, maximum 50; asks subjects studied/currently studying. | Exposure only; no grades, mastery, awarded credentials or inferred interests. |
| `interests` | Optional list, default `[]`, maximum 50. | Declared interests, not an aptitude or psychometric score. |
| `preferred_activities` | New optional list, default `[]`, maximum 50. | Enjoyed or desired activities; separate from skills and interests. |
| `goals` | New optional list, default `[]`, maximum 50. | Exploration/learning intentions; no required goal or automatic ranking role. |
| `skills` | Optional list, default `[]`, maximum 50. Unfilled rows omitted; deletion removes the assertion. | Empty/omitted means unprovided, not no skills. An answered row must name the skill. |
| `skills[].name` | Required nonblank text for an actual skill record. | Identifies the discussed skill, not a possession claim or canonical ID. |
| `skills[].possession` | `has_skill`, `does_not_have_skill`, `unknown`; default `unknown`. | Student's possession statement. Only explicit `does_not_have_skill` expresses absence; still self-reported. |
| `skills[].proficiency` | Optional field: `unknown`, `beginner`, `intermediate`, `advanced`; default `unknown`. Explicit null is invalid; omit or send `unknown` when unrated. | Optional self-rated comfort. A rating requires `has_skill`; beginner is not absence. |
| `skills[].source` | Fixed `self_reported`, set by UI/defaulted by server; other values rejected. | Cannot claim external verification through this form. |
| `preferences` | Optional object, default instance. | Preferences/context, not skill deficits or eligibility. |
| `preferences.work_environments` | Optional list, default `[]`, maximum 30. | Preferred settings; no hard filter or mapping implemented. |
| `preferences.locations` | Optional list, default `[]`, maximum 30. | Preferred work locations, not residence/citizenship or inferred rule jurisdiction. |
| `preferences.willing_to_relocate` | Strict boolean/null, default null; yes/no/not sure. | False is explicit “No”; null unknown/unanswered. |
| `preferences.further_study` | Strict boolean/null, default null; same choices. | Openness to study, not affordability, duration or credentials. |
| `preferences.target_jurisdiction` | New optional text/null, default null. Visible India suggestion and “Use India” button; editable/clearable. | Future pathway scope. India recorded only when chosen/typed; source applicability and place mapping not implemented. |

Activities and goals appear inside an optional collapsible section. List controls split commas/newlines, trim entries and omit empty tokens. Blank lists mean unprovided information; they are not a universal “no interests/skills” assertion. Skipping and selecting “not sure” both normalize to unknown, **always distinct from an explicit negative**.

The form-only skill row `id` is React state, not an API field. The response remains `status: validated`, `persisted: false`, an unsaved message and the normalized profile. No identity, résumé, professional experience, grades or questionnaire score is required. Résumé/experience enrichment remains optional future work, not newly accepted request fields.

## 3. Skill consistency and normalization — implemented

| Input | Result |
| --- | --- |
| Skill omitted / `skills: []` | No skill record or inferred absence. |
| Named skill, possession/proficiency omitted | Unknown possession and proficiency, self-reported source. |
| `has_skill`, proficiency omitted/unknown | Accepted; possession asserted without a rating. |
| `has_skill`, beginner/intermediate/advanced | Accepted self-report; not verified ability. |
| `does_not_have_skill`, proficiency omitted/unknown | Accepted explicit student absence. Validation generates no gap or recommendation. |
| `unknown`, proficiency omitted/unknown | Accepted unresolved possession. |
| Unknown/absent possession with a rating | 422 clarification error; no inferred possession or silently discarded rating. |
| Duplicate normalized name, identical possession/proficiency | Deduplicated, first spelling retained. |
| Duplicate name, incompatible possession/proficiency | 422; neither positive possession nor highest rating silently wins. |
| Draft `present`/`absent`, `no`, boolean or null possession | 422; no coercion to invented student facts. |

The form enables proficiency only for “I have this skill.” Changing to absence/unknown clears and disables the rating, as explained next to the field. This is an explicit UI edit; the backend instead rejects contradictory submitted values. Selecting possession requires naming the skill. A whitespace-only answered name reaches backend validation and is rejected instead of silently dropping the assertion.

Blank optional education/jurisdiction form inputs send null. Non-null empty/whitespace-only API strings remain invalid. Strict booleans preserve true/false/null and reject strings such as `"false"`. Enum unknown is the literal `"unknown"`; enum nulls remain invalid. Missing lists/objects get defaults; explicit null lists/containers are not aliases for those defaults.

## 4. API compatibility and old payloads

The URL and envelope are unchanged: `POST /profiles/validate` returns a normalized, **unsaved** profile. No new endpoint, storage write or schema-version negotiation was added. The changed contract is documented here and in OpenAPI; the React consumer was updated in the same milestone.

| Previous behavior/payload | Current handling / action |
| --- | --- |
| Education omitted/incomplete | Newly accepted. Consumers must render null details and unknown stage honestly. |
| Stage omitted | Default changes from `studying` to `unknown`. |
| Stage explicitly supplied by an old client | Preserve it; the server cannot distinguish a person's selection from the old UI default. Serve the updated form and ask students to review reused old material, rather than claiming it was confirmed. |
| Literal education “Undecided” | Preserve after whitespace cleanup; no reinterpretation or inferred level. |
| Name-only skill / unknown proficiency, no possession | Accepted with unknown possession; do not infer `has_skill`. |
| Rated skill, no possession | **Breaking: 422.** Ask the student to confirm possession. Do not insert `has_skill` just to make the request pass. |
| Old consumer receives new skill object | Handle added possession separately; a negative statement is not a low rating. |
| New optional lists/jurisdiction omitted | Default `[]`/null; no invented activities, goals or geography. |
| Draft `present`/`absent` values | Never implemented previously; not compatibility aliases. |
| Existing nullable preference booleans | True/false/null semantics unchanged. |

Serve the updated frontend/backend together. A new frontend against the old strict backend gets errors for the new fields; an old frontend may get 422 for rated skills and may keep sending its old study default. Clarifying old payloads is a student interaction, not a silent migration rule.

**Minimal valid request:** `{}`. The normalized profile has null education level/field, unknown stage, empty subject/interest/activity/goal/skill lists, null jurisdiction and null preference booleans. Valid does not mean ready for personalized ranking.

An explicit non-personal assertion (accepted, proficiency remains unknown):

```json
{
  "skills": [{"name": "Drawing", "possession": "does_not_have_skill"}],
  "preferences": {"willing_to_relocate": false, "target_jurisdiction": "India"}
}
```

A legacy ambiguous payload (422; obtain clarification):

```json
{"skills": [{"name": "Drawing", "proficiency": "beginner"}]}
```

The synthetic fixture now explicitly supplies `has_skill` for its rated skill. No real student facts were invented or migrated.

## 5. Test changes and verification

[Foundation tests](../backend/tests/test_foundation.py) retain health/startup, route-registration, privacy, CORS, root-path, feedback-rating and discipline coverage checks. Optional integrations remain absent from startup. Results and browser evidence are in [verification](verification.md).

| Existing area | Actual change |
| --- | --- |
| Missing education rejection | Replaced by incomplete-profile/default assertions and malformed-container rejection; added partial education and stage cases. |
| Invalid education/privacy | Existing blank/numeric/oversized level checks retained. Null/omitted education details accepted; request bodies not echoed. |
| Unknown skills | Exact expected skill now includes unknown possession; self-report and boolean false/null checks retained. |
| Conflicting proficiency | Rated test inputs now state `has_skill`; added contradictory possession/invalid combinations. |
| Normalization/unsaved response | Synthetic fixture updated; deduplication, no-store and unsaved assertions retained. |
| No résumé/experience/skills required | Retained; empty-profile cases prove education/activities/goals optional and no recommendations returned. |
| Unrestricted disciplines | Existing arts, nursing, agriculture, law and Unicode cases retained; no undergraduate enum added. |
| Preferences/lists | Added activities/goals independence/bounds, positive/negative/unknown booleans and jurisdiction without city inference. |
| Old payloads | Added name-only/unknown acceptance, rated-without-possession rejection, literal education preservation and ambiguous-enum rejection. |

The matrix covers all possession states against omitted, unknown and each rated proficiency; enum nulls; compatible/conflicting duplicates; list limits; jurisdiction text validation; and no-storage side effects. Live browser checks confirm the React client and backend preserve the same meanings, including edits/deletion and clearing a suggested jurisdiction. These are software checks, not career-relevance metrics.

## 6. Remaining gaps — not implemented

- Audience and India focus remain provisional; confirm pilot recruitment, geographical/source scope and cross-disciplinary coverage before making population claims.
- No canonical skill/interest/place mappings exist. Preserve raw text and expose ambiguity in a later milestone. Add qualification history, year, budget, time or language only for an approved feature needing them.
- Ranking objective, minimum signals, factors/weights, preference filtering and score display remain unresolved. Interest-led exploration is still a proposal. Empty valid profiles must not produce fabricated recommendations.
- The speculative single-score schema was retired. The [live preview](../backend/app/schemas/preview.py) separates alignment and preparation.
- Planned `SkillGap.status: confirmed_gap` lacks a link to a student assertion. A career requirement cannot establish a student deficit. Resolve wording/provenance separately; explicit absence here remains self-reported.
- Prerequisites need required/typical/helpful distinctions and source/jurisdiction applicability. A self-described degree is not verified eligibility.
- Evidence/resource fields are not working citation or resource-verification processes. No pathway or learning catalogue is supplied by this milestone.
- Feedback references `recommendation_id` without an implemented result identity/storage flow. Persistence, consent, access and deletion remain future work.
- Suitable permissioned student–career labels, independent evaluation data/rubric and academic proposal/supervisor requirements remain unresolved. GCN/GMF are not approved training deliverables merely because placeholder files exist.

No ranking, catalogue download, training, résumé parsing, persistence or deployment was implemented in this milestone.

## Subsequent occupation milestone - 2026-10-11

The separate [offline O*NET 31.0 import](occupation_import.md) is implemented. It imports source occupation, interest and skill identifiers; it does not map student free text, alter profile semantics, verify student skills, or supply Indian entry rules. Earlier references to no download describe the profile milestone at its completion. Profile API compatibility remains unchanged by the occupation milestone.
