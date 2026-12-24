# Implementation status

**CC-SK4 remains active. Academic review is pending.** [Study guide](README.md) · [Authoritative methodology](primary_methodology.md) · [Cleanup and checks](file_audit.md) · [Earlier milestones](milestones.md)

- Students can browse 1,016 occupations. Manual entry and optional résumé review lead to confirmed self-reports. The skills endpoint scores 920 supported occupations and returns one list of eight. Unknown skills stay unknown.
- The frozen SK1 joint encoder and SK3 gated evidence head supply the base ranking. Reviewed knowledge and task observations add up to eight points. No questionnaire or degree is required. The enriched graph has 31,045 entities and 354,042 relationships.
- The local v3 Chroma index contains 30,782 passages. Optional consented Gemini selection is validated after ranking. Offline replay passed. The last recorded live attempt encountered upstream HTTP 503. Local evidence, preparation guidance, gaps and plans remain available independently.
- The [SK9 decision](skill_model/sk9/README.md) retained SK4 because preparation overlap and within-list diversity failed the prospective thresholds. SK2 and SK5–SK9 are offline. SCIBS and earlier profile methods remain documented research comparisons.
- No independent student suitability validation, representative résumé extraction benchmark, local licensing determination or production approval. The latest changes consolidate request options, research integrity checks and documentation. No model or ranking changes.

See [verification](verification.md) for dated evidence and [deployment gates](deployment.md) for outstanding requirements.
