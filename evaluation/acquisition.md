# Dataset decision record · 23 December 2026

**Decision for the supervisor.** Keep the approved-study route as the primary design. Pursue SCIBS for a separate ordinal interest study and ask the KGIMCS authors for documentation first. The supplied private archive is present. Reuse authorization was confirmed by the project owner for exploratory analysis.

## What the sources establish

[The SCIBS paper, sections 2–3 and Data Availability](https://www.mdpi.com/2079-3200/12/7/63) describes 292 college students rating their interest in 82 jobs on a five-point scale. It points to [data and dictionaries](https://osf.io/59qm2/), [questionnaire](https://osf.io/fjt6m/) and a [job crosswalk](https://osf.io/6dby2/). The separate JSR sample of 300 rated skill demands. Never join JSR respondents to SCIBS students by row or treat perceived job demands as student possession.

### SCIBS reuse decision after local inspection

The supplied DataCite JSON identifies OSF component 59qm2 by URL, publisher
OSF, title “Data Files and Dictionaries” and parent 68xb9. Its rightsList is
empty. No separate licence, institutional decision or author grant was found
in the supplied materials. The [paper's data availability statement](https://www.mdpi.com/2079-3200/12/7/63)
identifies the repository and attributes CC BY 4.0 to O*NET. That statement
does not document equivalent terms for SCIBS participant records. Attempts
to retrieve the component and parent licence metadata were inconclusive
(timeout and HTTP 500). Missing metadata establishes neither permission nor
a prohibition.

**Exploratory decision.** The owner stated that reuse authorization had
been obtained through another email and explicitly authorized analysis,
training and reporting with provisional mappings. This is an owner
attestation. No permission document, licence, institutional decision or
independent reviewer decisions were verified or generated. The CSV contained
292 distinct IDs. The [exploratory analysis](scibs_results.md) collapsed one
duplicate modeled vector and used a separate private directory.

**Formal research remains gated.** Require supporting documentation covering
this release and its uses, the institutional decision, steward confirmation of
coding and unique respondents, duplicate adjudication and two independent
mapping reviews. No exploratory result substitutes for these checks.

The [SCIBS procedure](scibs.md) now implements a separate numerical ordinal
workflow. The codebook confirms 82 individual five-level interest variables
and six SVI features. The initial crosswalk audit needs independent reviewers
before formal preparation. The original design considerations follow.

- **Inputs.** Self-concepts in maths, science, spatial skills, English, foreign language and athletics are possible numeric predictors. They do not establish possession or proficiency. Exclude stereotypes, demographics and spatial test scores from the proposed predictor set. Exclude all job-interest answers and any composites derived from them.
- **Target.** Preserve the ordinal ratings. If approved, predict relative interest within the surveyed list using a preregistered graded NDCG gain, with missing answers masked. Item-level columns and coding must first be verified. Composite scores alone cannot support this analysis. No automatic conversion to binary exploration responses.
- **Mapping.** The [published comparison](https://pmc.ncbi.nlm.nih.gov/articles/PMC11278375/) reports combined categories and missing counterparts. Have two reviewers independently match original titles and definitions to versioned O*NET 31.0 codes, reconcile before seeing ratings and retain the mapping audit. Exclude ambiguous, unmatched and colliding mappings under a frozen rule. Report retained jobs, students and rating coverage. Never duplicate one rating across several codes.
- **Splits and adaptation.** Person-level splits are plausible if each participant can be identified once and response blocks aligned. Check repeats, missingness, eligibility and training coverage before accepting. The current profile encoder expects text and the loss expects explicit binary responses. A separate numeric projection fitted on training students, ordinal objective and comparable non-personalized baseline would be required. GCN could retain the mapped public graph and GMF the train-observed factors. Lexical and graph methods cannot receive invented profile text. This would answer a different question and cannot validate the existing seven-method exploration comparison.

[Xu and Gao, KGIMCS, §§4.1.1 and 4.3.5, data availability and correspondence](https://link.springer.com/article/10.1007/s44163-026-00996-9) identify Hui Gao as the contact for reasonable requests. Sizes below are paper-reported. No licensed, independently identifiable release matching the descriptions was verified. The open article does not document a separate grant to train on participant records.

| Source | Students / items / observations | Feasibility |
|---|---|---|
| TF, Chinese university | 1,409 / 5,637 / 26,975 | Interactions with career knowledge items. Obtain university permission, exposure logs, event semantics and item definitions. An interaction need not indicate a preference for an occupation. |
| JD, recruitment platform | 6,036 / 2,445 / 123,772 | Obtain platform rights, student eligibility criteria and records of impressions and choices. Even identifiable postings require a reviewed many-to-one occupation mapping. |
| TREC, attributed to University of Minnesota | 20,860 / 15,947 / 162,036 | Paper calls it public and describes 0–10 project ratings. The cold-start section also discusses vocational courses and two initial interactions. Request the exact repository accession, item ontology, rating direction and task definition. No verified SOC crosswalk. |

The article discusses self-assessments and graph features, but does not supply a usable per-release student codebook. Confirm independent interests, activities, subjects and self-reports were recorded before outcomes. Stable pseudonyms would allow group splits. The TREC cold-start experiment suggests grouping was possible for the authors, without establishing availability of IDs in any transferable extract. Remove held-out students and derived interactions from graph and feature construction. Keep all records for each person together. Verify duplicates and train-only item coverage. Unobserved events must remain unknown.

For all three releases, retain the current objective only with independently reviewed student exploration decisions, compatible profile fields, item exposure and defensible occupation codes. Otherwise consider a separately approved item-interaction or course-rating study, rebuilding features, graph, loss and baselines. These alternatives cannot justify student career suitability or direct numerical comparison with KGIMCS.

## Unsent email draft

**To** Hui Gao, corresponding author · [publisher contact](https://link.springer.com/article/10.1007/s44163-026-00996-9#author-information)

**Subject** Documentation and research access request for KGIMCS datasets

Dear Dr Gao,

I am a B.Tech student at [institution] working under [supervisor] on an offline comparison of career exploration methods for students. We read your paper on knowledge graph integration for college career planning (DOI 10.1007/s44163-026-00996-9).

Could you share the access process, repository identifiers and codebooks for TF, JD and TREC? We would particularly appreciate clarification of the TREC projects and courses, what each interaction or rating means, how candidates were shown, and whether explicit negative responses were recorded.

Could you also confirm which pre-interaction student features, pseudonymous grouping keys, item descriptions, occupational codes and split definitions are available? We would like to understand the permitted uses for offline training, student-disjoint testing and aggregate thesis publication, including any university or platform approvals, data agreement, retention or deletion requirements.

At this stage we seek documentation only. Please do not send identifiable records or participant files by email. We would arrange an approved secure transfer only after institutional review.

Thank you for considering our request.

[Name]

[Programme, institution and institutional contact]
