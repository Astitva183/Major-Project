# Data access and labels

The offline importer now uses the official **O*NET 31.0 Database (August 2026)** text archive. Full-release validation has run locally. Exact URLs, observed SHA-256, acquisition/import commands, selected tables, reuse terms and actual counts are in [occupation import](occupation_import.md). Raw downloads and generated outputs remain ignored, not distributed with the source checkout. O*NET describes US occupations; it is not evidence of Indian qualifications, licensing or entry requirements.

A catalogue, occupation–skill graph and learning-resource list **do not supply student–career relevance labels**. GCN/GMF training and personalized ranking evaluation require a defensible task definition and suitable examples connecting student profiles to careers: e.g. consented expert relevance judgments, carefully designed student assessments, or appropriate longitudinal outcomes. A click is not automatically a good-career label.

Before acquiring or training on labels:

- Establish informed consent, lawful access, de-identification, intended use, retention/deletion and restricted storage. Avoid unneeded protected or identifying attributes.
- Define label meaning, annotator guidance, uncertainty, disagreement adjudication, provenance and sampling strategy across disciplines.
- Identify representativeness limits, exposure bias, missing labels and outcome confounding. Missing interactions are not established negatives.
- Record stable pseudonymous student IDs only in protected storage so all data from one person stays in a single split.
- Reserve independent evaluation data before feature tuning, annotation iteration, model selection or prompt optimization. Track catalogue versions and temporal cutoffs.
- Review licensing and terms for evidence documents, pretrained models and resource descriptions independently.

Synthetic fixtures can test parsing and contracts but cannot support claims of recommendation quality. Do not fabricate a dataset, citations, labels or evaluation metrics to complete a demonstration. If suitable labels are unavailable, report that limitation and implement an evidence-based baseline whose claims match the available evaluation.

## Student–career relevance data

The O*NET graph is a source of occupation facts, not student relevance
labels. No approved student–career label dataset is currently available.
KGIMCS data are described as available from the corresponding author upon
reasonable request, not as a bundled public dataset. See the [base paper](https://doi.org/10.1007/s44163-026-00996-9)
and [local research data contract](learned_models.md). Confirm permission,
consent, deidentification, objective and split strategy before training.

## Evidence corpus

The initial RAG corpus is derived only from the pinned, reuse-reviewed
occupation catalogue. Every retrieved extract is mapped to a verified
source observation or description; corpus and Chroma files are local ignored
outputs. India educational pathways, licences and learning resources require
separately reviewed jurisdiction-specific sources. No student data or test
labels are included in Chroma. See [evidence retrieval](evidence_retrieval.md).
