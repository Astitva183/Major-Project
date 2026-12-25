# Consolidation review

The baseline is [8514cfe](https://github.com/navadeep-17/Major-Project/tree/8514cfe487a5445526dd615a8b9f3d47231ab086). Tag `archive/pre-consolidation-8514cfe` preserves the original tree, release ancestry, protocols and tests. Academic review remains open.

## Structural changes

The tracked tree falls from 594 to 219 files. Of 380 removed paths, 222 were documentation and historical evidence, 83 were ML implementations and configs, 32 were evaluation tools and templates, 24 were backend code and tests, 16 were UI files and 3 were scripts. Five new paths provide the ML guide, reusable representations, parity verifier, SK4 asset builder and editor exclusions.

- Questionnaire services, model selectors, preview rankers and their clients supplied alternate decisions outside the confirmed-skill workflow.
- Cold-start, SCIBS, standalone SK2 and SK5–9 research code supplied historical comparisons. The [ML guide](../ml/README.md) identifies shared dependencies retained for training and inference. The complete historical study can still be run from the tag with authorized inputs.
- Repeated milestone reports, screenshots, superseded diagrams and audit drafts are available from the tag. The [methodology](primary_methodology.md) links original results. Release packaging now permits only the deployed demonstration files.
- Local older distributions, historical checkpoints and obsolete evidence generations belong in the private archive. Active storage uses data/evidence/v3 and storage/chroma/v3. The former root pointer selected a different generation. The runtime and restoration checks use v3.

## Regression evidence

Run from the root with the [installed environment](../README.md#installation). Use the full prepared machine for the extended checks.

```sh
export HF_HUB_OFFLINE=1
python -m pytest -ra
ruff check .
npm --prefix frontend run build
# Set CHROME_PATH to Chrome and make Playwright available to Node
bash frontend/tests/local.sh
python -m evaluation.parity
python -m evaluation.verify
python -m ml.sk4.build
python -m evaluation.primary_trace --audit
python -m evaluation.discipline_audit
python -m evaluation.primary_index
python -m evaluation.primary_workflow
```

| Check | Observed result |
| --- | --- |
| Backend | 358 passed, down 218 from 576. Retired tests covered questionnaire recommendations, research cohorts, alternate graph rankers, older joint and cold-start models, SCIBS and later experimental variants. Shared gradients, split checks and current API validation remain. |
| Static and browser | Ruff, TypeScript, Vite and Chrome journeys passed, including document review, profile correction, score inspection, responsive views, accounts and plans. |
| Exact ranking | 36 × 920 finite scores and stable permutations matched byte for byte. Combined SHA-256 `40d76b27c1b7ff6c8078d0439f5575620089fd2a528579f8141f951f7406f950`. |
| Frozen model | All 15 locked backbone and control files, deployed mapping and joint checkpoint matched. Joint SHA-256 `6fc832f8dac699baf13e49b2a3289cbece5cd427f528487d91af3ba47af9f90a`. |
| Numerical checks | Gradient and source audit passed. Maximum independent score error was 7.492 × 10⁻⁶. This reconstruction comparison is separate from exact revision parity. |
| Graph and retrieval | Combined graph 31,045 nodes and 354,042 relationships. Chroma generation `2cb950d6944f95540561edebef5c281519c9e6d52a91a1756f4e2c4dafe1fd4e` covered 30,782 passages and 1,016 codes. |
| End to end | Fictional PDF and DOCX reviews matched. Confirmed inputs reproduced the manual ranking. Preparation, gaps, roadmap, retrieval and citation checks passed. Forged quotes and provider failure left ranking unchanged. |

No training, new experiments or live Gemini calls were part of the consolidation. The provider transport was simulated. A [clean restoration](skill_model/restore.md) has a smaller data footprint than the full research environment.

## Recovery

The original workstation keeps a private sibling directory named `Career-Compass-Archive-8514cfe`. Its history.bundle contains the archival and academic tags. Verify the bundle with `git bundle verify` inside a repository. For historical work, create a separate checkout with `git worktree add --detach ../Career-Compass-history archive/pre-consolidation-8514cfe`. Check each external .sha256 manifest from the backup root. Copy only authorized paths listed in the corresponding .paths file into that separate checkout at the same relative paths. Never merge historical index generations into the active project. The private review inventory records individual changes, local trees and test counts.
