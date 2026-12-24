# Personalized learning plans

Software goals follow the rated objectives in the same plan. Their IDs must occur in the selected occupation's technical evidence. They have no implicit priority or estimated importance. The UI lists reported tools first, then unreported examples alphabetically. Up to 35 total objectives are accepted. Unreviewed tools return an explicit reason. An old local active.json overrides reviewed.json, so refresh it using the documented command below.

### Technical sources reviewed 24 December 2026

All five technical pages passed direct HTTPS and title checks. [Python](https://docs.python.org/3/tutorial/) presumes programming familiarity. [PostgreSQL](https://www.postgresql.org/docs/current/tutorial.html) targets users with basic computer knowledge. [Django](https://docs.djangoproject.com/en/5.2/intro/tutorial01/) requires compatible Python and Django. [ngspice](https://ngspice.sourceforge.io/ngspice-tutorial.html) practice requires the simulator. These are public reading resources. [MATLAB Onramp](https://matlabacademy.mathworks.com/details/matlab-onramp/gettingstarted) is a free introductory course requiring a MathWorks account. No enrollment, certificate, paid software or completion outcome was tested. Project exercises are original suggestions. Durations and certificate conditions remain unknown in these technical entries. Redirecting or blocked Git and Docker pages were excluded.

Choose **Build a learning plan** on any recommendation or career detail,
or **Choose learning objectives** inside **Compare skills**. The Learning
plan navigation item also links to the two career selection flows. Only a
career code appears in the URL. Editing the profile invalidates the previous
skills. Navigating away discards unsaved plan choices. Students can explicitly
save a generated plan with activities in the [dashboard](accounts.md).
Progress records never change skill possession or occupational ranking.

## Stateless API

After the [O*NET import](occupation_import.md), the checked-in reviewed
metadata works without credentials, network access, model downloads or
databases. Try `POST /careers/29-1141.00/roadmap` with this fictional input.

```json
{
  "profile": {"skills": [{"name": "Writing", "possession": "does_not_have_skill"}]},
  "objective_ids": ["2.A.1.c"],
  "preferences": {
    "weekly_hours": 2,
    "target_weeks": 4,
    "budget_inr": 0,
    "preferred_types": ["guide", "course"]
  }
}
```

All fields are optional. Supply the current catalogue `generation` from the
skill comparison to detect a stale view. The browser sends just the skills
within the profile. Only the server recomputes [skill comparisons](skill_gaps.md).
Omitting objective_ids uses ordered learning_need_ids. An explicit list
replaces the defaults, including an empty list. Only distinct skills with
usable evidence for that occupation are accepted. Additional choices are
personal goals, even when skill possession is unknown. No change to the
profile, career rank or Gemini context results.

- General objectives follow descending O*NET importance with the skill comparison's
  stable tie breaks. Each has a source observation and either a resource
  reference or a reason for abstention.
- Match only reviewed canonical IDs. For each candidate, topologically sort
  its provider-documented course dependencies. Reject missing, cyclic,
  unavailable or expired chains. Count shared resources once. For MIT 6.0002,
  the planner follows the published 6.0001 path. The syllabus also allows
  instructor permission. External background such as school algebra is
  displayed for review. No assumption is made about completion.
- Budget is an optional hard cap on total documented learning fees in whole
  INR (0–10,000,000). With a cap, exclude unknown fees. No exchange-rate
  assumptions. The starting catalogue has free learning access only.
  Certificates, credit, equipment, external reading and connectivity costs
  are separate. Unknown certification does not imply a free certificate.
- Reuse selected material first. With both weekly hours (0.25–168) and a
  target (1–520 weeks), favor chains within remaining capacity, followed by
  uncertain durations and then known overruns. Prefer requested types in
  order (course, guide or documentation), then known durations, fewer
  published hours, fewer additions and stable IDs. This greedy policy can
  miss a globally better combination. Preferences and target are soft.
- End weeks round cumulative provider estimates up at the chosen pace.
  Unknown hours make that and subsequent end weeks unknown. Unknown costs
  or hours produce null totals. Timing and totals cover only listed steps.
  Practice and review time varies. Milestones are suggested deliverables,
  never provider requirements or proficiency assessments.

Responses are no-store. Status is ready, partial, unavailable,
insufficient_information (choose goals) or insufficient_evidence (no usable
career observations). Unknown career returns 404, stale generation 409,
invalid choices or inputs 422 and missing occupational catalogue 503.
No suitability, employment or Indian qualification claims.

## Resource review and refresh

[Reviewed metadata](../data/resources/reviewed.json) contains first-party
links, provider facts and project-authored mappings, activities and
milestones. The reviewed skill associations are editorial judgments. For
example, computational problem solving is one application of a broad skill.
Check discipline relevance before committing to a course.

Run from the repository root with the backend Python environment.

```sh
python -m scripts.import_resources
python -m pytest backend/tests/test_roadmap.py
```

The import command validates IDs against the current catalogue, collapses
identical records, rejects conflicting IDs, duplicate course names or URLs
and invalid dependencies, then checks direct HTTPS GETs on approved hosts.
It rejects redirects, non-HTML pages, changed titles and network failures.
Saylor checks also look for the published hours and free certificate label.
The check reads up to 2 MB per page and stores no course content. A successful
GET checks availability at that instant. It cannot verify enrollment,
regional availability, all prices or course quality.

The command atomically writes ignored `data/resources/active.json`, which
takes precedence over the reviewed file. Failed links receive a null
verified_at and the command exits nonzero. Structural errors stop publication.
An invalid active file blocks recommendations rather than silently serving
old links. Repeat the command after correcting failures or updating the
reviewed file. Both reviewed_at and verified_at must be within 90 days, with
review preceding link verification. Link checks never renew human review.

For additions, prepare a local JSON list in the same format. Confirm title,
provider, accessibility, published duration, prerequisites, fee and certificate
conditions directly. Keep missing facts null or unknown. Record actual UTC
review time. Document skill mappings and write original practice activities.
Supply `--source data/resources/candidate.json` for a local import. Only
after review use `--publish-reviewed` with that source to replace the
versioned metadata, inspect the diff and refresh the local active file.
Backend paths resolve from the repository root. No API accepts resource URLs.

## Provenance and reuse

Provider pages linked on each step are the factual references. Only short
identifying metadata, links and original study suggestions are distributed.
No syllabi, course lessons, logos or personal data are bundled. Check the
terms of each provider before reusing material. No provider endorsement.

- [MIT OpenCourseWare](https://ocw.mit.edu/about/) provides open materials.
  Its [license](https://ocw.mit.edu/pages/privacy-and-terms-of-use/) has
  attribution, noncommercial and share-alike terms with exceptions.
  See the [6.0002 prerequisite](https://ocw.mit.edu/courses/6-0002-introduction-to-computational-thinking-and-data-science-fall-2016/pages/syllabus/).
- [Saylor University](https://www.saylor.org/GettingStarted/Learn) offers
  free enrollment. The linked course pages identify hours and certificate
  access. [Credit and other fees](https://saylor.org/TuitionFees) are separate.
- [Google's writing course overview](https://developers.google.com/tech-writing/overview)
  supplies the two-hour pre-class estimate and no-certificate policy.
  Its page specifies CC BY 4.0 for content unless otherwise noted and Apache
  2.0 for code. Only the self-study component is suggested.
- [Python documentation](https://docs.python.org/3/license.html) and the
  Colorado Pressbooks chapters retain their own notices. See the
  [listening textbook](https://pressbooks.ccconline.org/accinterpersonal/)
  and [decision-making chapter](https://pressbooks.ccconline.org/2250organizationalcommunication/chapter/understanding-decision-making/).
  Free public access does not confer blanket redistribution rights.
