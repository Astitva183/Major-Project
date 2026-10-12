# Repository instructions

- Read `docs/implementation_status.md` before changing code.
- Implement one milestone at a time; exploration previews do not establish validated career suitability.
- Preserve student-only, multi-discipline guidance. Neither work experience nor a résumé is required. Do not hard-code a closed career catalogue.
- Never fabricate recommendations, citations, datasets, labels, or metrics.
- Distinguish student-reported skills, externally confirmed skills, and unknown information. Omitted skills do not prove a gap.
- Keep recommendation scoring separate from LLM explanation generation; explanations must be grounded in retrieved, attributable evidence.
- Require suitable, permissioned student–career labels, independent splits, and baselines before training or claiming GCN/GMF performance.
- Keep unfinished modules and optional dependencies out of application startup. Register routes only when they work.
- Do not store submitted profiles until persistence, consent, deletion, and access controls are implemented. Never log profile bodies or credentials.
- Keep secrets on the backend and private data out of Git. Only explicitly reviewed, non-personal demo fixtures may be tracked.
- Resolve backend local paths from the repository root, not the process working directory.
- Update documentation and implementation status when behavior changes. Run relevant tests and the frontend build for changes affecting them.
- Do not deploy, provision paid services, or push without a separate user request.
