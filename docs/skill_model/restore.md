# Restoring the CC-SK4 demonstration

## Current review source

Use `Career-Compass-submission-REV.zip`, where REV is the short Git revision in the filename. The [source specification](../primary_methodology.md) describes the deployed model. This review package supersedes the reliability source ZIP for new demonstrations. Keep previous packages separate.

The GitHub source and source ZIP **cannot rank by themselves**. Keep the separately authorized asset ZIP local. It is a runtime data pack, not a self-contained installer or a transfer of SCIBS permissions. Use a fresh folder to avoid merging generations or overwriting work.

## Two filesets

- `Career-Compass-submission-REV.zip` contains the Git revision, application and aggregate academic material. Its ZIP comment is the Git commit ID.
- `Career-Compass-CC-SK4-offline-assets.zip` contains exactly the verified catalogue JSONL, generation manifest, pointer, mapping, SK3 joint checkpoint with embedded evidence, the versioned public context graph, attribution and internal checksums. The [allowlist builder](../../scripts/sk4_assets.py) takes no free-form source paths. SHA-256 of this local build is `a07ea125bbfb9b25a42b2677694dba0eb9b64597270aafcb25ceb000bac73ecd`. No original source ZIP, student data, prior models, training split, databases, environment, service keys or MiniLM cache is included. O*NET attribution and changes are in CC-SK4-attribution.txt and the verified manifest.
- Both have adjacent .zip.sha256 files. Neither distribution supplies Python, Node, dependency caches, credentials or an active service.

On macOS, from the folder containing the four files, replace REV with the actual revision and choose a new empty destination.

```sh
shasum -a 256 -c Career-Compass-submission-REV.zip.sha256
shasum -a 256 -c Career-Compass-CC-SK4-offline-assets.zip.sha256
mkdir cc-rehearsal
unzip -q Career-Compass-submission-REV.zip -d cc-rehearsal
unzip -qn Career-Compass-CC-SK4-offline-assets.zip -d cc-rehearsal
cd cc-rehearsal/Career-Compass
shasum -a 256 -c CC-SK4.sha256
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation -e '.[resume,training]'
python -IB -c "import pypdf, defusedxml, psutil"
python -m pip check
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend run build
export HF_HUB_OFFLINE=1
python -m evaluation.primary_trace
python -m evaluation.parity
python -m evaluation.discipline_audit
python -m scripts.start
```

Use [the walkthrough](../viva.md) with exact labels. An altered mapping, catalogue or checkpoint must fail verification. Never edit a lock to accept replacement assets.

## Semantic search and retrieval

For approximate concept matches install the [full extras](../../README.md#installation) and prepare the pinned MiniLM cache. On a connected preparation machine the optional `python -m scripts.embed_catalogue --allow-download` also builds graph-label embeddings. With the encoder cached and the full source data available, run

```sh
export HF_HUB_OFFLINE=1
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
python -m evaluation.primary_index
python -m evaluation.primary_workflow
```

The two ZIPs alone do not include the encoder or Chroma. Restore matching data/evidence/v3 and storage/chroma/v3 directories together for offline retrieval. Concept lookup can encode public labels without Chroma. Keep secrets in the backend only. Gemini requires configuration, the explicit --gemini launcher option, connectivity and consent. The verification workflow simulates provider responses.

For [training reproduction](../../ml/README.md) and the extended trace audit retain the original O*NET archive and masked research inputs separately.
