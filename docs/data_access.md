# Data access and labels

The next milestone imports and validates an official O*NET occupation catalogue. Record source URL, release, retrieval date, license, checksum, stable identifiers, field definitions and coverage limits. Confirm reuse terms before redistribution; this repository does not contain or claim to have imported that dataset.

A catalogue, occupation–skill graph and learning-resource list **do not supply student–career relevance labels**. GCN/GMF training and personalized ranking evaluation require a defensible task definition and suitable examples connecting student profiles to careers: e.g. consented expert relevance judgments, carefully designed student assessments, or appropriate longitudinal outcomes. A click is not automatically a good-career label.

Before acquiring or training on labels:

- Establish informed consent, lawful access, de-identification, intended use, retention/deletion and restricted storage. Avoid unneeded protected or identifying attributes.
- Define label meaning, annotator guidance, uncertainty, disagreement adjudication, provenance and sampling strategy across disciplines.
- Identify representativeness limits, exposure bias, missing labels and outcome confounding. Missing interactions are not established negatives.
- Record stable pseudonymous student IDs only in protected storage so all data from one person stays in a single split.
- Reserve independent evaluation data before feature tuning, annotation iteration, model selection or prompt optimization. Track catalogue versions and temporal cutoffs.
- Review licensing and terms for evidence documents, pretrained models and resource descriptions independently.

Synthetic fixtures can test parsing and contracts but cannot support claims of recommendation quality. Do not fabricate a dataset, citations, labels or evaluation metrics to complete a demonstration. If suitable labels are unavailable, report that limitation and implement an evidence-based baseline whose claims match the available evaluation.
