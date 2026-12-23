# Independent evaluation protocol (planned)

No results or performance claims exist yet. Validation/unit tests in `backend/tests` check software behavior; they do not measure career recommendation quality.

## Define the study before training

Specify the target student population across disciplines, label meaning, admissible inputs and consent/provenance rules. Predefine candidate catalogue/version, relevance scale, K values, ranking metrics, baseline methods and uncertainty reporting. Separate educational suitability from user preference and distinguish self-reported, confirmed and unknown skills.

## Prevent leakage

- Split by student identity; repeated profiles, feedback, résumé variants and derived samples from the same person remain together. Use time-aware splits where outcomes arrive later.
- Reserve validation and held-out test sets before preprocessing choices, hyperparameter search, prompt iteration or negative sampling.
- Fit vocabularies, normalizers and learned transforms using training data only. Do not leak held-out student–career interactions through graph edges or embeddings. Document transductive vs inductive assumptions.
- Version/freeze source catalogue, graph, encoder, evidence snapshot and model manifests. Public occupation facts may be shared only under a documented protocol; held-out labels and private student data may not enter the retrieval index.
- Deduplicate sources and related label records across splits. Check generated summaries and retrieved documents for outcome/label leakage.
- Keep test labels inaccessible during development; log seeds, versions, split hashes and evaluation decisions without publishing personal data.

## Assess separately

Compare transparent non-personalized and profile-based baselines before learned GCN/GMF/fusion. Report ranking metrics such as Recall@K and nDCG@K only when labels support them, with sample sizes and student-level confidence intervals. Avoid treating unobserved careers as known negatives. Run component ablations using the same independent splits.

Evaluate evidence relevance, citation correctness, claim support, abstention under insufficient evidence, resource link validity, educational prerequisite accuracy and student comprehension independently of ranking. Use blinded human review where needed, with an annotation rubric and agreement reporting. Do not use an LLM's self-rating as the only measure of explanation quality.

Cold-start evaluation should distinguish unseen students, sparse/unknown skills, no résumé, unseen careers and underrepresented disciplines. Report cohort coverage and limitations; do not infer protected attributes. Conduct a separate privacy/consent review before recruiting students.

`splits/` and `results/` are local ignored outputs. `run_metrics.py` now implements offline held-out judged-candidate metrics; `cold_start.py` remains a placeholder. See [learned model guide](../docs/learned_models.md) for the implemented protocol and limitations. No relevance study has been run.
