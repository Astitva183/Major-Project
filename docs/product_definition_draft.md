# Product definition draft

Historical design record. See [current capabilities](../README.md) and [release verification](verification.md) for subsequent implementation.

Status: **profile semantics, import, browsing and deterministic exploration preview implemented; wider recommendation product remains a draft**. Initial review 2026-10-02; updated 2026-10-12.

This draft defines student career exploration and learning guidance. The profile semantics milestone is implemented under the user's provisional assumptions; catalogue import, ranking, training and deployment are outside that milestone. The companion [profile gap review](profile_gap_review.md) records the actual schema, affected tests and API compatibility implications.

## Implemented profile milestone — 2026-10-11

Education details are optional, study stage defaults to `unknown`, and skill possession uses `has_skill`, `does_not_have_skill` or `unknown` independently of optional proficiency. Omitted skills are unprovided, not absent; ratings require an explicit `has_skill` statement. Interests, preferred activities, goals and work preferences are optional and distinct. A nullable target jurisdiction has a visible “Use India” suggestion in the form; the backend does not infer India or student enrolment.

**Provisional assumptions in use:** undergraduate students across disciplines; India as the initial target for future pathway guidance. Both remain provisional and are not eligibility restrictions. The form permits other education levels and jurisdictions, or unanswered details.

The endpoint still returns an unsaved validated profile only, including for `{}`. No recommendations, readiness threshold, external verification, assessment score, database writes or provider calls are introduced. Consumers were inspected before editing and no persisted profiles/configured database were found. See [verification](verification.md) for tests and browser evidence from this milestone.

## Evidence and decision status

The following labels distinguish evidence from intent throughout this document:

- **Observed:** behavior or content in the current repository after the profile milestone, unless explicitly marked historical.
- **Required direction:** constraints supplied for this review; future implementation must preserve them.
- **Proposed:** a recommended product decision awaiting agreement, not current functionality.
- **Unresolved:** information or a decision needed before the relevant milestone proceeds.

**Observed:** [AGENTS.md](../AGENTS.md), [README](../README.md), [implementation status](implementation_status.md), [architecture](architecture.md) and the [profile endpoint](../backend/app/routes/profiles.py) describe stateless profile validation. The [profile form](../frontend/src/pages/ProfilePage.tsx) sends a profile and displays a normalized response, explicitly without saving it. [Read-only browsing](career_browsing.md) now supports title/code search and sourced occupation details without a profile. Results now displays a deterministic, source-backed exploration preview; Learning Plan remains a placeholder. This baseline is not validated suitability.

**Observed:** the original single-score draft was retired in favor of [preview contracts](../backend/app/schemas/preview.py); their existence does not implement scoring, retrieval, or resource verification. [Data access](data_access.md), [reuse](reuse.md) and the [evaluation protocol](../evaluation/protocol.md) document future data requirements, not acquired student–career labels or measured recommendation performance. The [verification report](verification.md) records foundation and profile-semantics software checks, not career-relevance evaluation.

**Required direction:** maintain broad coverage across disciplines; keep experience and résumés optional; distinguish interests, preparation and entry requirements; preserve unknowns; explain actual ranking factors using sourced career information. Do not claim career-success prediction or call an unvalidated questionnaire an aptitude or psychometric assessment. GCN/GMF remain unresolved, despite their planned files and optional dependencies.

## 1. Student problem and intended audience

**Proposed problem statement:** a student may know subjects they study or activities they enjoy but lack a clear way to explore related careers, distinguish an attractive direction from current preparation, understand entry requirements, and find a useful next learning step. The product should make those distinctions visible and let the student revise their choices. This is a working problem hypothesis, not a finding from completed student research.

**Provisional initial audience:** undergraduate students across disciplines, including students without work experience, internships, a résumé, or confidence in naming their skills. This assumption is authorized for the profile milestone but remains provisional for the final product/evaluation population. It does not make the schema an undergraduate-only gate.

**Observed:** the current form accepts optional free-text education levels, includes a secondary-school example, and offers unknown/studying/completed/exploring stages with unknown selected initially. There is no undergraduate eligibility check. School students, graduates and other learners therefore represent a pilot-audience decision still to settle, not cohorts whose outcomes have been evaluated.

**Provisional geographic focus:** India for future pathway guidance. India is visibly suggested, selectable, editable and optional. O*NET 31.0 occupational facts have been imported locally; no India-specific pathway sources or requirements have been verified. Preferred work locations are not used to infer the jurisdiction.

**Required direction:** careers outside IT must remain first-class possibilities. Accepting arbitrary discipline text in a form is not proof that the eventual catalogue covers those disciplines. Coverage and limitations must be reported from imported data.

**Proposed value statement:** “Explore career directions, understand why they appear, and identify learning steps.” Never describe a rank or score as a probability of employment, suitability for life, or career success. A profile is a self-description, not an assessment of innate ability.

## 2. Complete student journey

Validation, catalogue browsing and initial deterministic exploration now work. The remainder of this table is a **proposed wider journey**; pathway guidance, resources and learning plans are still future work.

| Step | Student experience | Required system behavior / boundary |
| --- | --- | --- |
| 1. Understand the purpose | See what exploration can and cannot tell them, what is collected and whether it is retained. | Explain self-report, uncertainty and data use in plain language; no success predictions or assessment claims. Account creation, professional experience and résumé upload must not gate access. |
| 2. Describe themselves | Enter interests, education, subjects, skills and optional preferences; skip unknown details. | Keep interests separate from studied subjects and skill claims. Offer explicit unknown choices. Missing information is not negative evidence. |
| 3. Review the profile | Inspect normalized entries, correct mistakes and resolve ambiguous term mappings. | Text cleanup does not verify skills. Any later ontology mapping must expose ambiguous matches for confirmation rather than silently asserting them. Current validation returns an unsaved profile; any future persistence is separately disclosed. |
| 4. Explore career directions | Receive an evidence-backed, explainable ordering of possibilities, or learn why personalization is unavailable. | Proposed V1 uses interest-led ordering. Show which supplied interests influenced it, which were unresolved, and the catalogue scope. With no interpretable interests, invite an optional clarification or offer clearly non-personalized catalogue browsing; never fabricate a personalized rank. |
| 5. Inspect a career | Read what the work involves and compare interest alignment, current preparation and entry requirements in separate sections. | Show sources, source scope and freshness. Do not hide a relevant aspirational career merely because preparation is unknown. A listed subject is not a completed qualification. |
| 6. Clarify preparation | Respond to a small set of relevant skill questions for a chosen career: have it, do not have it, or not sure. | Optional clarification, not a mandatory catalogue-length questionnaire. Only an explicit student statement can establish self-reported absence. Even that is not external verification of ability. |
| 7. Choose learning steps | Review evidenced learning needs and verified resources; choose where to start. | Separate confirmed-by-student absence from skills to check. Explain prerequisites and verification dates. Missing resources produce an honest unavailable state. No invented completion time, course, credential equivalence or guaranteed outcome. |
| 8. Reflect and revise | Edit interests/preferences and inspect how the reasons change; try another direction. | Recompute from the changed inputs and show actual factors. Preserve uncertainty instead of turning a prior suggestion into a student fact. |
| 9. Optionally return or give feedback | Save a profile/plan or submit feedback in a later milestone. | Only after consent, persistence, access and deletion requirements are implemented. Feedback measures perceived relevance/usefulness, not proof of career success or automatic training labels. V1 may remain session-only. |

## 3. Inputs and outputs

### Proposed input policy

Profile validation and profile completeness are different concepts. The implemented schema accepts omitted education details and unknown-filled profiles without claiming they support personalization. The future ranking service must separately assess whether sufficient usable signals exist. No ranking-readiness rule is enforced by validation.

| Input | Why it is useful | Proposed requirement / interpretation |
| --- | --- | --- |
| Activities/topics the student enjoys or wants to explore | Interest alignment | Optional for profile validation and general catalogue browsing. The MVP applies the documented minimum-five and discriminating-input guards; the earlier interest-only gate remains a broader product proposal. |
| Preferred activities and exploration goals | Additional student-declared context | Implemented as optional separate lists, grouped in a collapsible form section. No minimum answers; no automatic conversion to interests or skill claims. Their use in future ranking remains undecided. |
| Education level, field and current stage | Preparation context | Optional; unknown is allowed. A programme in progress is not an awarded credential. No universal degree-to-career eligibility inference. |
| Subjects studied or currently studying | Exposure/preparation context | Optional. Wording should ask about study exposure; a subject does not establish liking, mastery, grades or completion. |
| Named skill, possession statement and optional proficiency | Self-reported preparation | Optional. Separate possession from proficiency. Omission and “not sure” remain unknown; beginner is not “absent.” |
| Work environments, preferred locations, relocation and further-study preference | Exploration constraints and preferences | Optional, and initially soft preferences. A false or unknown answer must not become an inferred skill/qualification deficit. Hard filters require a deliberate, visible choice. |
| Target jurisdiction for career-entry information | Scope of sourced entry requirements | Implemented as optional free text/null. India is a visible opt-in suggestion under the provisional focus. Future local applicability requires confirmed source scope; do not infer jurisdiction from preferred cities, device settings or repository location. |
| Chosen career and optional clarifications | Focused preparation review and resource selection | Chosen during the journey, not a required initial profile field. Career identifiers come from the catalogue. |

Name, contact details, exact address, résumé, employer history, grades and a questionnaire score are not necessary for the proposed first exploration flow. Learning budget, time and language may matter for richer plans, but adding them to onboarding now needs a concrete V1 use. Experience/résumé enrichment, if implemented later, remains optional and student-confirmed.

### Proposed outputs

| Output | Meaning and evidence boundary |
| --- | --- |
| Ordered career shortlist | Stable catalogue IDs/titles, method/version, actual input factors and ordering rationale. Any numeric score is method-relative; never a success probability or a validated aptitude result. Exact number of results and score display remain open. |
| Interest alignment | Which supplied interests relate to which sourced tasks/domains, how mappings were made, and any ambiguity. Do not infer interests from degree or subjects alone. |
| Existing preparation | Student-reported skill possession/proficiency and education exposure relevant to that career, clearly marked as self-report. Unknown information is shown separately and not silently scored as zero ability. |
| Career entry requirements | Sourced qualifications, training, credentials or experience where supported, with jurisdiction and source date/scope. Distinguish required, typical and helpful preparation; do not claim individual eligibility without sufficient verified facts. |
| Learning needs / information to clarify | A sourced career requirement plus an explicit student absence statement may yield a **student-reported gap**. Otherwise ask or show unknown. Disliking an activity is not lacking a skill. |
| Learning resource shortlist / simple next steps | Reviewed provider/URL, relevant skill, prerequisites, verification method/date and known constraints. “Link checked” is distinct from quality endorsement. No guaranteed skill acquisition. |
| Limitations and unavailable states | Unmapped interests, limited discipline/source coverage, missing evidence, unknown jurisdiction and unavailable resources remain visible. Unsupported claims are withheld. |

**Proposed separation rule:** interest alignment determines the first exploration ordering; preparation and entry requirements explain the path, rather than automatically excluding an aspirational choice. The provisional MVP policy is documented in [recommendation preview](recommendation_preview.md); broader product ranking policy still requires review and independent evaluation. Combining dimensions into one suitability score is not approved by this draft.

## 4. First-version boundary

Here **V1 means the proposed first useful exploration release after the completed foundation/profile milestones**, not a claim that all these features exist now. Deliver it through separate milestones.

| Proposed V1 includes, once its data gates pass | Excluded or deferred |
| --- | --- |
| Student-entered profiles, unknown-safe validation and optional clarification | Mandatory résumé, work history, identity or account |
| Versioned occupation catalogue with documented cross-disciplinary coverage | A hard-coded IT-only career list or unsupported claims of worldwide coverage |
| Transparent interest-led baseline and inspectable factors | Career-success prediction, employment guarantees, automated career assignment |
| Distinct interest/preparation/entry-requirement views | Unvalidated aptitude/psychometric testing or ungrounded eligibility certification |
| Sourced career details and evidence-linked explanations | LLM-invented facts, citations, factors, careers or ranking scores |
| Verified resource shortlist and simple, prerequisite-aware next steps | Optimized long-term schedules, predicted learning outcomes or automatic enrolment |
| In-session edits and honest insufficient-data states | Profile history, saved plans, feedback persistence and résumé parsing until their own milestones |
| Independent evaluation design and evidence appropriate to the release claims | GCN/GMF commitments, model superiority claims or training without suitable data |

The proposed default is session-only use. Sending profile context to a hosted LLM is a separate data-handling decision: minimize context, define disclosure/consent, and never upload a résumé implicitly. Until that decision is settled, the generation milestone is blocked; a structured evidence-and-factor explanation can stand on its own.

## 5. Component responsibilities

The stack choices below are **observed plans** in [decisions](decisions.md); the responsibility boundaries are **proposed product requirements**.

| Component | Responsibility | Must not be treated as |
| --- | --- | --- |
| Knowledge graph (planned Neo4j) | Versioned occupations, tasks, skills and education relationships with source provenance; inspectable paths connecting profile concepts to career facts. | Proof that the student has a skill, a complete model of every discipline, or training labels merely because edges exist. |
| Ranking engine | Deterministic baseline over approved signals; emit ordering, method/version, mappings and factor contributions used. Explicitly handle missingness, ties and insufficient data. | An LLM judgment, an aptitude assessment, or a predictor of career success. The MVP now uses documented provisional lexical weights; they are not validated suitability weights. |
| Retrieval (planned Sentence Transformers + Chroma) | Retrieve relevant source passages for career facts and resource descriptions; retain URLs, publisher, timestamps, rights and scope. | Permission to add unsupported ranking factors or evidence that a student lacks a skill. Similar text is not verified applicability. |
| LLM (planned hosted Gemini) | Explain supplied ranking traces and retrieved facts in accessible language; reference evidence IDs and abstain where unsupported. | The scorer, a source of new career facts, or a substitute for checking citations. Failure must not silently change the rank. |
| Gap/resource services | Join sourced needs with explicit student assertions; suggest verified learning options and preserve unknowns. | Permission to classify omitted skills as absent or certify eligibility. |
| GCN/GMF/fusion experiments | **Unresolved research option** pending proposal requirements, task definition, suitable labels and independent evaluation. | A required V1 dependency, a trained system, or a justified source of improved accuracy. |

## 6. Data needed by feature

The offline importer has validated the complete chosen O*NET 31.0 release for its nine selected tables. This is occupational information, not a student training/evaluation dataset. See [import scope, counts and limitations](occupation_import.md).

| Feature | Data needed before implementing the feature | Current review evidence / release condition |
| --- | --- | --- |
| Profile validation | Student-entered fields and explicit semantics for unknown, absence and provenance | Revised schema/form, synthetic fixture and regression tests implemented. No persistence or assessed-ability data. |
| Catalogue browse and graph | Official versioned occupation IDs, titles, descriptions, tasks, skill relationships; license, checksums and mapping metadata | O*NET 31.0 import/validation implemented for IDs, titles, descriptions, interests, skills and general work activities. Tasks, browse UI and graph remain unimplemented; US coverage does not establish Indian entry requirements. |
| Interest alignment | Source-backed task/domain descriptions; reviewed mapping from student language to concepts; ambiguity handling | Source interest elements/scales are imported. A finite lexical mapping is implemented for the MVP; independent review and semantic ambiguity handling remain open. Free text is not a psychometric instrument. |
| Preparation comparison | Canonical skill mappings, student possession statements and optional proficiency; cautiously interpreted education exposure | Explicit possession and optional proficiency now exist. No comparison engine, canonical mapping, verified skill inventory or transcript is supplied. |
| Career entry information | Credible occupation/education/licensing sources scoped to the chosen jurisdiction and date; distinction between typical and required | No verified prerequisite collection documented. Catalogue associations alone must not be presented as local mandatory rules. |
| Ranking and explanation trace | Versioned candidate features, approved ranking rules, input-to-factor provenance and reproducible tie handling | No scoring formula, weights or factor trace contract implemented. Handcrafted rules also need evaluation appropriate to their claims. |
| Retrieval and generated explanations | Permissioned passages with source metadata, versioned chunks/embeddings, relevance and grounding review cases | No working evidence index or grounded-generation pipeline. Rank factors and sourced facts must remain distinguishable. |
| Learning guidance | Reviewed resource descriptions, URLs, provider, skills, prerequisites, verification date/method, and any claimed cost/language/access data | No verified resource catalogue documented. Show unknown for missing metadata; do not fabricate a tailored schedule. |
| Saved profiles and feedback | Consented records, identifiers linking actual results, access/retention/deletion policy and migrations | No storage implemented. Feedback relevance is not an unbiased outcome label. |
| Independent evaluation | Permissioned relevance judgments and/or a defined expert review set, annotation rubric, student-disjoint splits and grounding/resource checks | Only software verification is documented. Evaluation data acquisition and success thresholds remain unresolved. |
| GCN/GMF | Suitable student–career labels/interactions, task/negative-sampling definition, graph features, split protocol and baselines | No suitable labels or validated performance documented. Catalogue-only edges and synthetic fixtures do not meet this gate. |

## 7. Proposed acceptance criteria

These are **whole-product acceptance requirements**, not claims that the recommendation product has passed. Profile optionality/unknown handling and read-only occupational browsing are implemented and tested; personalized ranking, pathways, resources and evaluation remain future work. Software evidence is recorded separately in [verification](verification.md).

| ID | Observable acceptance condition |
| --- | --- |
| AC1: scope | The agreed audience is documented. Catalogue validation reports discipline coverage and exclusions against a pre-agreed coverage checklist; no hidden IT whitelist. The checklist and minimum acceptable coverage must be settled before release. |
| AC2: optionality | A student can validate an incomplete profile and use the agreed exploration flow without experience, résumé, identity, skill claims or a declared major. Lack of usable interests produces a clear insufficient-personalization state, not invented matches. |
| AC3: unknowns | Omitted skill, explicit unknown and explicit absence remain distinct in schema, UI and output. Only explicit absence plus a sourced need supports a student-reported gap; nothing converts this to independently verified inability. |
| AC4: separation | Career details display interest alignment, preparation and entry requirements separately. Unanswered skill questions are not displayed as zero competence; ongoing study is not displayed as a completed qualification. |
| AC5: explainability | For fixed profile, catalogue and method versions, ordering is reproducible with a documented tie rule. Every explanation of rank points to a factor actually used by the engine and the relevant input; career-fact claims point to source evidence. |
| AC6: applicability | Requirements show source scope and jurisdiction. If the target jurisdiction or source support is unknown, applicability is explicitly unassessed; there is no unsupported “eligible/ineligible” claim. |
| AC7: grounding | Citation IDs resolve to actual retrieved sources that support the associated claims. Missing or contradictory evidence produces abstention/qualification. Removing the LLM leaves the ordering and structured factor/source trace intact. |
| AC8: learning guidance | Each suggested resource has a checked URL, provider, relevant need and verification method/date. Known prerequisites are shown; unknown constraints or missing resources are disclosed. |
| AC9: product claims | Screens and copy make no career-success prediction or unvalidated aptitude/psychometric claim. Numeric outputs, if approved, are labelled by their actual ranking meaning. |
| AC10: privacy and resilience | In-session edits work with useful loading/error states. No saved-state claim without persistence. Hosted-provider data handling and any retention are agreed and disclosed before activation. |
| AC11: evaluation | A rubric, dataset-access plan, independent evaluation protocol and release thresholds are agreed before quality claims. Report actual results with sample sizes and limitations only after evaluation; software tests are not career-relevance evidence. |

## Remaining decisions before subsequent milestones

The profile milestone is complete under provisional assumptions. The following decisions concern subsequent catalogue, ranking, generation and research work; the profile change does not resolve them.

| Decision | Proposed starting position | Required before |
| --- | --- | --- |
| Initial audience and use case | Undergraduate exploration across disciplines is **provisional**; confirm pilot recruitment and whether completed/exploring and school-level users are included. | Finalizing the evaluation population and release claims. |
| Geographic scope and coverage | India is the **provisional** pathway target. O*NET 31.0 source/reuse terms are recorded. Confirm pilot discipline coverage and suitable India-specific entry sources; do not infer a student's jurisdiction. | Any prerequisite mapping or local-applicability claim. |
| Profile contract rollout | Implemented and documented in the companion review. New/old clients must not silently translate rated skills to possession; confirm any external consumer rollout if one is introduced. | External integrations or persistence, neither present now. |
| Ranking objective and display | MVP uses interest-led lexical ordering and separate preparation; numerical matching points are not student scores. Review provisional signal gates, mappings, weights and tie policy. Entry requirements remain unavailable. | Quality claims and expansion beyond this provisional baseline. |
| V1 learning scope | Verified resource shortlist plus simple next steps, without timed or outcome-predictive plans. | Resource acquisition and Learning Plan behavior. |
| Proposal obligations | Obtain the academic proposal/supervisor requirements; determine whether GCN and/or GMF are required experiments or optional comparisons. | Choosing a research architecture or promising a model deliverable. |
| Labels and evaluation | Identify lawful, suitable label/judgment access, annotation ownership, independent splits, review rubric and acceptance thresholds. Do not assume availability. | Training and recommendation-quality claims; define baseline evaluation before release. |
| Hosted generation and persistence | Session-only first; agree minimal provider payload and disclosure. Defer saving/feedback writes until the privacy/storage milestone. | External generation or any student-data persistence. |

Offline catalogue import/validation, read-only career browsing and the provisional exploration baseline are now complete. Choose the next narrowly scoped milestone separately. Suitable student-label access and independent ranking evaluation are not established, and GCN/GMF obligations await the academic proposal/supervisor requirements.

## Occupation import milestone - 2026-10-11

**Observed:** the offline command imports O*NET 31.0 occupational facts from the official full text archive, validates nine selected tables, and publishes versioned local records plus provenance, manifest and coverage report. All 1,016 occupation records were retained, across 23 SOC major groups. Relationships are unavailable for some occupations and remain null. Source scales, suppression indicators and observation dates are preserved. No student input is used by the importer. See [the import record](occupation_import.md).

**Boundary:** the app validates unsaved profiles and supports [read-only browsing](career_browsing.md). Occupation-linked interests are not student interest assessments, skill ratings are not student facts, and the US taxonomy supplies no Indian entry eligibility. Undergraduate audience and India pathway guidance remain provisional. Source-backed India pathways, ranking policy, labels/evaluation and academic GCN/GMF obligations remain unresolved.

## Initial exploration MVP — observed 2026-10-12

The user-authorized milestone implements a provisional lexical baseline using interests, preferred activities, subjects and student-declared skill possession. It separates interest/activity ordering from preparation tie-breaking, shows actual source/input contributions and handles insufficient information without generic padding. Five to eight occupations are returned only when source-match/specificity guards pass. Profile validation is still independent and does not start ranking until the student chooses exploration. The earlier interest-only readiness rule and unspecified shortlist size were proposals, superseded for this MVP by the [documented formula and matching policy](recommendation_preview.md). No new student facts, eligibility decisions, learned-performance claims, resource plans or LLM generations are introduced. Software examples in verification are not evidence of career suitability. Undergraduates and India remain provisional.
