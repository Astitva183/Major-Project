# Supervisor decision sheet · feasibility pilot

**Status — pending review. No recruitment or collection.** Request approval for a separate feasibility pilot only. Record institution, investigator, supervisor, ethics determination/reference, protocol hash, site, language, pilot size and stopping rule, dates, access roles, encrypted storage, retention/deletion dates, withdrawal deadline and contact, incentives and complaint route before use. A supervisor signature alone may be insufficient. Record the institutional determination.

## Decision requested

Can unseen adult undergraduates across disciplines use neutral occupation cards to report which careers they want to explore? A later primary comparison would pair semantic graph and graph NDCG@5 by student. This measures stated exploration preference within a panel. It cannot establish ability, hiring outcomes or local eligibility. See the [source assessment and unsent request](acquisition.md).

Use the [participant information, seven questions and response rubric](study.md#participant-information-and-questionnaire). Recruit independently of grading. Explain voluntary participation, possible discomfort, reidentification risk, withdrawal and limits after aggregation. Require 18+ undergraduate eligibility, consent to the study and separate permission for offline model use, evaluation and aggregate publication. Keep signed records and identity keys apart. Never request accounts, résumés or employment history. No Gemini, account data or dashboard feedback in research.

## Steward run sheet

1. Freeze protocol, source generation, candidate screen and exclusions before viewing outcomes. From the root with the virtual environment active, choose a new encrypted unsynced location. The example uses the ignored private directory. Store participant material there only after verifying local controls.

```sh
umask 077
P=private/pilot
python -m evaluation.panel prepare "$P"
cp evaluation/templates/{approval.json,participants.csv,judgments.csv} "$P/"
# Complete independent screening and resolve discrepancies before selection.
python -m evaluation.panel select "$P"
```

2. Enter the returned generation and panel in approval.json. Aim for at least 20 cards. Freeze and record the screening hash. Issue random unique study codes before exposure. Use `ml.prepare_dataset.split_for(code)` privately. Keep the 70/15/15 assignment, including repeated contacts. Never retry codes for balance. Maintain a separate pilot roster to prevent enrollment in the definitive study.
3. After approvals and permission checks, collect optional short profile phrases and explicit skill possession per the questionnaire. Show equivalent attributed descriptions in independently randomized, logged order. Hide scores and explanations. Record one yes, no, unsure or skip per card. Only yes and no become labels. Record time, comprehension problems and withdrawals separately in the approved feasibility log.
4. Two reviewers check consent, transcription and exposure. Reconcile with the participant's original decisions. Use the [file rules](study.md#steward-files), remove withdrawals, count exclusions once, fill attestations and mark reviewed rows. Reconcile counts against the separate screening log. Do not change answers to pass validation.
5. Run the private feasibility check. This validates the submitted included records without creating a training release. Report completion burden, comprehension, omissions, exclusions and split coverage privately. If there are no eligible records, document that outcome and stop.

```sh
python -m evaluation.import_study "$P" --pilot-check
```

6. Stop if a split is empty or training lacks a judged career required by the other splits. Report the shortfall. Never pool pilot and definitive records. Only with explicit analysis approval and adequate coverage, create a separate pilot release once. Keep the steward copy sealed and pass only development to authorized analysts.

```sh
python -m evaluation.import_study "$P"
DEV="$P/release/development"
python -m ml.prepare_dataset --development --dataset "$DEV/judgments.jsonl" --study "$DEV/study.json"
```

## Planning the definitive study

Review feasibility before a fresh protocol and enrollment. Prespecify a meaningful paired difference d and estimate paired standard deviation s only from an approved independent pilot analysis. For two-sided 5% and 80% power use an initial test count of ceil((2.80 s / d)²). Divide by 0.15 and the expected eligible completion fraction for preliminary recruitment planning. Simulate split variability, ties, clustering, attrition and training adequacy. If variance is unavailable, report uncertainty and defer the target. No sample size or effect has been established.

Freeze the [analysis protocol](protocol.md) and models before final access. Use student-level bootstrap intervals, Precision, Recall and NDCG at 5 and 10, MRR, coverage, abstention, latency, paired ablations and cold-start strata. Keep human retrieval and grounding review separate. Never publish identifiable small cells.

**Decision** Approve / revise / decline · **Supervisor and date** __________ · **Ethics determination** __________ · **Conditions** __________
