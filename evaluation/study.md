# Career exploration study · draft for supervisor review

Start with the [supervisor sheet and field instructions](pilot.md) and
[SCIBS and KGIMCS assessment with unsent email](acquisition.md).

**Recruitment is closed.** Obtain institutional ethics and supervisor approval before contact, collection, transfer or fitting. No approved participant records accompany this document.

## Dataset search log · 2026-12-23

We screened publisher and repository descriptions for student-level inputs, stable pseudonyms, multiple explicit positive and negative career judgments per person, an auditable occupation mapping, and documented permission for the proposed research. No raw participant files were downloaded.

| Source | Documentary finding | Decision |
| --- | --- | --- |
| [Xu and Gao, KGIMCS, §4.1.1 and data availability](https://link.springer.com/article/10.1007/s44163-026-00996-9) | The paper reports TF (university), JD (recruitment website) and TREC (project ratings). The authors describe TREC as public and direct data requests to the corresponding author. | Could not independently identify a licensed release matching those records and student fields. The article's licence alone does not establish rights to participant data. Interactions and project ratings require a validated mapping to the study objective. |
| [Roy, SMIT Engineering Career Aspirations v1](https://data.mendeley.com/datasets/4chz76p5yx/1) | CC BY 4.0. Engineering student aspirations, interests and personality measures. | The description does not establish explicit yes/no reviews of multiple O*NET occupations. Single-institute engineering coverage also limits generalization. |
| [Faruque and Khushbu, Student Career Dataset v2](https://data.mendeley.com/datasets/4spj4mbpjr/2) | CC BY 4.0. Reported skills and career aspirations. | The documented skill and career columns do not establish person-disjoint IDs, candidate exposure or explicit negatives. |
| [SCIBS job-interest study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11278375/) · [data and dictionaries](https://osf.io/59qm2/) · [job crosswalk](https://osf.io/6dby2/) | Strong lead. The authors describe 292 students rating interest across 82 jobs. Some jobs lacked a direct O*NET counterpart. | OSF records could not be inspected in this search. Verify participant-data reuse terms, consent, population, feature compatibility and mapping to the current catalogue. Interest scale ratings need a separate prespecified target. Do not derive binary exploration judgments or use target ratings as inputs. |
| [Badini et al., Expanding Horizons replication files](https://zenodo.org/records/19438434) | Lower-secondary school experiment on career information acquisition. | Different population and outcome. Reading about an occupation does not supply an explicit preference judgment. |

This targeted search is not exhaustive. A supervisor could request the KGIMCS codebook, stable data identifiers, deidentification and consent documentation, training and publication terms, split definitions, and rating semantics. No request has been sent. Reassess before reuse. Never convert missing interactions to negatives. Dashboard accounts, saved profiles, votes and learning histories are excluded, even when a user allowed ordinary dashboard feedback.

## Proposed design

- Recruit current undergraduates aged 18+ across science, engineering, arts, commerce and other programmes, including early and later study years. Use neutral notices and a coordinator independent of grading. Log aggregate invitation, eligibility, refusal, completion and exclusion counts by prespecified broad strata. Allow voluntary withdrawal and alternative accessible formats. No required résumé, work experience, account or institutional ID in research exports.
- Pre-register the population, institutions, translation review, approved incentives, sample size, stopping rule, attrition policy, protocol hash, fixed panel and independent analysis custodian. Run a separate feasibility pilot before confirmatory enrollment. For a primary paired NDCG@5 difference, choose a smallest meaningful difference d with the supervisor. Estimate the standard deviation s of paired differences on the pilot only. An initial normal approximation for independent test students is ceil(((1.96 + 0.84) s / d)^2) for two-sided 5% and 80% power. Check by simulation for ties, bounded scores, clustering, missingness and the actual split design. Increase recruitment for attrition and the 15% test allocation. No pilot effect, target size or power is asserted here.
- Before questionnaires, have independent domain reviewers screen the frozen O*NET 31.0 occupation descriptions for readability and applicability as exploration topics. Record exclusions. Within each two-digit SOC group, sort eligible occupations by SHA-256 of the UTF-8 string `panel-v1/` followed by occupation ID. Select the first, limiting to one per six-digit base. Freeze the resulting panel and generation in approval.json, ideally at least 20 cards. Stratification overweights smaller groups. Each student sees the same panel in a separately randomized logged order, with equivalent neutral descriptions and source attribution. Hide all ranker scores, explanations, recommendations and peer answers until ratings are locked. No Indian eligibility claims.
- Assign a unique random study code independently of profile and answers. Use `evaluation.import_study.split_for(code)` before exposing cards. Hash buckets 0–69 train, 70–84 validation, 85–99 test. Repeated contacts stay under one ID and one final record. Do not retry codes to rebalance. Hold the identity key separately with the steward. Related longitudinal records require a separate temporal protocol.
- Two staff independently check transcription, duplicate enrollment, consent, exposure, career codes and missingness. Resolve transcription disagreement against the original answer. Only the participant decides preference. Record review sign-off privately. Do not infer labels from grades, skills, eligibility, reviewers or behaviour. Withdrawals and ineligible records are excluded before release, with aggregate counts and reasons. No changes based on observed model scores.

## Participant information and questionnaire

Complete institution, principal investigator, ethics contact, approved retention/deletion dates, withdrawal deadline and procedure, data recipients, compensation and complaint contacts before use. Explain possible discomfort and reidentification risk, restricted access to pseudonymous data, publication in aggregate and limits on withdrawal once irreversible aggregation occurs. No grades or services depend on participating. No advice, job outcome or eligibility is promised. The study runs locally without sending personal information to Gemini.

1. Are you at least 18 and currently enrolled in an undergraduate programme? Yes / No / Prefer not to say. Stop unless yes.
2. Have you read the information sheet, had an opportunity to ask questions, and voluntarily agreed to collection and restricted analysis of your pseudonymous responses for this study? Yes / No. Stop unless yes.
3. Do you separately agree to the described offline model fitting, validation, held-out evaluation and aggregate publication? Yes / No. Exclude from this export unless yes. Keep the dated consent record separately. Either refusal leaves the public application available.
4. Which subjects have you studied? What topics interest you? What activities would you like to try? Supply short phrases without names, addresses, employers or institutions. Leave any question blank.
5. Which skills do you wish to describe? For each choose **I have this skill**, **I do not have this skill**, or **unsure**. Leave the rest unreported. These are self-reports. Optional confidence ratings are outside the relevance target.
6. For **each** career card, “Based on this description and your current interests, would you like to explore this occupation further?” Choose one response below. You can stop at any point.
7. Review and correct your responses, then confirm submission or withdraw. Keep your private withdrawal reference.

| Response | Annotation |
| --- | --- |
| yes | Explicit interest in exploring this occupation, binary 1 |
| no | Explicit decision against exploring it currently, binary 0 |
| unsure | Insufficient information or undecided, omit from judgments |
| skip | No answer, omit from judgments |

An omitted card without an explicit missingness code requires reconciliation. For the planned comparison include only profiles with at least one supported input, at least ten explicit judgments and both classes. Report excluded counts and resulting selection bias. Do not pressure respondents to change answers. The primary cohort is conditional on these criteria. Held-out careers must have train observations. If coverage or sample size fails, stop and revise the protocol prospectively.

## Steward files

Use a private unsynced directory. Generate screening.csv with the [panel commands](protocol.md) and copy the remaining three blank [templates](templates/) into it. Keep a signed protocol, mapping key, consent and audit logs separately. Never open untrusted free text as spreadsheet formulas.

- screening.csv requires a yes or no eligibility decision for every occupation at the recorded generation. Review the corresponding descriptions via the local career browser and retain reasons and sign-offs separately. Freeze the completed CSV and selected panel before any participant exposure.
- participants.csv uses one row per study ID (8–80 ASCII letters, digits, underscore or hyphen). Use the assigned split, literal yes separately for adult_undergraduate (question 1), research_consent (question 2) and model_evaluation_consent (question 3), and CSV-quoted JSON matching StudentProfile. Restrict inputs to subjects, interests, preferred_activities and optionally skills with name and possession. Redact personal details before import.
- judgments.csv uses one row per participant and panel occupation. Use the lower-case response codes above. Only set reviewed to yes after verification.
- approval.json includes an approval reference, non-personal source description, exact catalogue generation, protocol/version description, complete panel of occupation IDs and three explicit attestations. A boolean cannot prove permission. Retain supporting documentation under restricted access.
- Complete excluded_by_reason from the steward screening log before release. Count each screened person outside the final cohort once, in template priority order, using the first applicable reason. Incomplete means an unresolved form or missing exposure record. Insufficient judgments means fewer than ten yes/no responses. Use zero only for a verified empty category. Keep invitations and nonresponses separate. Reconcile exclusions plus included students against the screening log. The importer can check count types but cannot audit the log. Do not submit excluded records.

The importer rejects the entire submission on contract violations. Correct source errors under supervision. Keep valid exclusions in a private screening log. Before any withdrawal deadline expires, delete withdrawn rows and regenerate affected exports and models according to the approved plan. Do not publish raw files, small identifiable cells, manifests with private metadata or checkpoints.
