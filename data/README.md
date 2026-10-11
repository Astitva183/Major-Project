# Data policy and layout

Never commit real student profiles, feedback, identifiers, résumé files, API payload logs, or credentials. Local data folders are ignored by default; keep personal data outside synced folders where possible. This workspace is inside OneDrive, so filesystem storage may also sync externally. Persistence is not implemented and this foundation does not write student data.

| Directory | Intended contents |
| --- | --- |
| `raw/` | Unmodified downloaded occupation/source releases, checksums and licenses. |
| `processed/` | Validated catalogue tables and derived mappings, versioned by source and transform. |
| `evidence/` | Permissioned source text, metadata, URLs, timestamps and provenance for retrieval. |
| `resources/` | Reviewed learning resource catalogues with providers, prerequisites and verification dates. |
| `demo/` | Explicitly reviewed, non-personal fixtures only. `profile.example.json` is synthetic and contains no identity or career labels. |

Each directory tracks a `.gitkeep`; data files are ignored. New demo files require an explicit `.gitignore` allowlist entry and review for personal information. The current example illustrates validation and is **not** a real student, a labelled training example, or evaluation data.

`storage/` is for future local SQLite databases, upload staging and Chroma files. `artifacts/` is for model manifests/checkpoints. `evaluation/splits/` and `evaluation/results/` hold private or derived evaluation outputs, never invented metrics. No source catalogue, embeddings, model weights or student dataset is supplied.
