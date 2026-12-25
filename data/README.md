# Data policy and layout

Never commit real student profiles, feedback, identifiers, résumé files, API payload logs, or credentials. Local data folders are ignored by default; keep personal data outside synced folders where possible. Set PROFILE_DB_PATH to a private, unsynced directory for the optional dashboard.

| Directory | Intended contents |
| --- | --- |
| `raw/` | Unmodified downloaded occupation/source releases, checksums and licenses. |
| `processed/` | Validated catalogue tables and derived mappings, versioned by source and transform. |
| `evidence/` | Permissioned source text, metadata, URLs, timestamps and provenance for retrieval. |
| `resources/` | Reviewed learning resource catalogues with providers, prerequisites and verification dates. |
| `demo/` | Explicitly reviewed, non-personal fixtures only. `profile.example.json` is synthetic and contains no identity or career labels. |

Generated data files are ignored. New demo files require an explicit `.gitignore` allowlist entry and review for personal information. The current example illustrates validation and is **not** a real student, a labelled training example, or evaluation data.

`storage/` is for local SQLite databases, upload staging and Chroma files. `artifacts/` holds local submission packages. The installed research checkpoints are in ignored `private/`. Their public integrity locks live in `docs/skill_model/`. `evaluation/splits/` and `evaluation/results/` hold private or derived evaluation outputs, never invented metrics. The O*NET 31.0 archive and generated catalogue now exist locally under ignored raw/processed paths; neither is supplied by Git. No embeddings, model weights or student dataset is supplied.

## Local occupation catalogue

See [occupation import](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/occupation_import.md) for official acquisition and exact commands. `processed/onet-31.0/CURRENT.json` selects one complete generation containing catalogue JSONL, element/scale references, manifest and coverage report. Never combine generation folders as additional records. Synthetic importer tables live in `backend/tests/fixtures/`, are reviewed/nonpersonal, and are not occupation-relevance labels.

The reviewed exception [resources/reviewed.json](resources/reviewed.json)
contains public provider metadata, skill mappings and original activities
only. Generated availability snapshots and candidate imports remain ignored.
See [review policy](https://github.com/navadeep-17/Major-Project/blob/8514cfe487a5445526dd615a8b9f3d47231ab086/docs/learning_plans.md).
