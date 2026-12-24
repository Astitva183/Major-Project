# Restoring the CC-SK4 demonstration

## Current review source

Use the latest verified source ZIP named Career-Compass-reliability-REV.zip where REV is the short commit ID. Keep its matching .zip.sha256 file alongside the original SK4 offline asset ZIP and checksum. From that directory, substitute the actual filename in `shasum -a 256 -c Career-Compass-reliability-REV.zip.sha256` and `unzip -q Career-Compass-reliability-REV.zip -d cc-rehearsal` in place of the historical source commands below. Use a new destination. Run the asset digest and extract with -qn as before. The archive comment identifies the full Git revision. Do not mix two source revisions.

For the full tested Mac environment use `python -m pip install -c constraints-macos-arm64.txt '.[dev,training,embeddings,retrieval,llm,graph,resume]'` in the new virtual environment. Run `python -m evaluation.primary_trace` and `python -m evaluation.discipline_audit` from the source root. The latter verifies the 20 fictional examples. Prepare local MiniLM and v3 Chroma as below before `python -m evaluation.primary_index` and `python -m evaluation.primary_workflow`. These use no live provider. The extended --audit command also needs historical SK1 artifacts and raw O*NET outside the demo pack. The original archives remain valid for their respective historical revisions.

For the [current methodology](../primary_methodology.md) use the current checkout plus the verified offline assets. The archived source ZIP predates inspection. A clean Apple Silicon installation can use the [version constraints](../../constraints-macos-arm64.txt) with the full extras command in the [README](../../README.md). Keep the worker isolated. Install pypdf, defusedxml and psutil inside the same virtual environment as the API and run `python -IB -c "import pypdf, defusedxml, psutil"`. The launcher warns if these imports fail. Transformers 5.27.1 rejects Tokenizers 1.0.1. The tested pin is 0.23.3. Run `python -m pip check` before starting services. The constraints list describes the tested Mac and does not guarantee another platform's wheel availability.

The GitHub source and source ZIP **cannot rank by themselves**. Keep the separately authorized asset ZIP local. It is a runtime data pack, not a self-contained installer or a transfer of SCIBS permissions. Use a fresh folder to avoid merging generations or overwriting work.

## Two filesets

- `Career-Compass-sk4.zip` contains the Git revision, application and aggregate academic material. Its ZIP comment is the Git commit ID.
- `Career-Compass-CC-SK4-offline-assets.zip` contains exactly the verified catalogue JSONL, generation manifest, pointer, mapping, SK3 joint checkpoint with embedded evidence, the versioned public context graph, attribution and internal checksums. The [allowlist builder](../../scripts/cc_sk1_assets.py) uses --sk4 and takes no free-form source paths. SHA-256 of this local build is `a07ea125bbfb9b25a42b2677694dba0eb9b64597270aafcb25ceb000bac73ecd`. No original source ZIP, student data, prior models, training split, databases, environment, service keys or MiniLM cache is included. O*NET attribution and changes are in CC-SK4-attribution.txt and the verified manifest.
- Both have adjacent .zip.sha256 files. Neither distribution supplies Python, Node, dependency caches, credentials or an active service.

On macOS, from the folder containing the four files, choose a new empty destination.

```sh
shasum -a 256 -c Career-Compass-sk4.zip.sha256
shasum -a 256 -c Career-Compass-CC-SK4-offline-assets.zip.sha256
mkdir cc-rehearsal
unzip -q Career-Compass-sk4.zip -d cc-rehearsal
unzip -qn Career-Compass-CC-SK4-offline-assets.zip -d cc-rehearsal
cd cc-rehearsal/Career-Compass
shasum -a 256 -c CC-SK4.sha256
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation -e '.[resume,training]' psutil==7.2.2
python -m pip check
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend run build
HF_HUB_OFFLINE=1 python -m evaluation.skills_audit
python -m scripts.start
```

Dependency installation normally needs internet access. Prepare the environment before an offline presentation. Run from the source root so the ml and evaluation packages resolve. The initial launcher uses loopback 5173 and 8000. Press Ctrl+C once to stop. No simulator or account is required. Try the [six-skill scenario](sk3/README.md#demonstration). The first title should be Bioinformatics Scientists. The coverage boundary is 920. An altered catalogue, mapping or checkpoint must fail closed. Do not edit the lock or backdate a different import to bypass this. Retain the exact verified assets for a matching demonstration.

## Semantic search and source evidence

Try the [context walkthrough](sk4/README.md#demonstration) with an exact activity label. Skills without context retain SK3 scores. MiniLM is required for approximate matches. To roll back, restore the previous 4bac9c8 release with its SK3 asset ZIP in a different directory.

Only the primary ranker, ordinary comparisons, résumé parsing and the local planner are covered by the minimal setup above. To add optional services, use the [full installation](../../README.md#installation) and prepare the pinned encoder once. Keep Chroma and all derived data local.

```sh
python -m scripts.embed_catalogue --allow-download
python -m scripts.ingest_evidence
HF_HUB_OFFLINE=1 python -m scripts.build_evidence_index
HF_HUB_OFFLINE=1 python -m evaluation.verify --smoke
```

Omit --allow-download when the correct MiniLM cache is available. The embedding command also creates a separate graph-label index for historical comparisons. Supported concept search encodes 8,636 frozen skill/software labels on first semantic lookup and keeps only the public matrix in process. It does not require the historical graph index or Chroma. RAG requires the cache and the v3 Chroma collection. A verified rebuild contained 30,782 documents. No live Gemini access is necessary to retrieve passages. Gemini itself requires the approved backend-only configuration, --gemini, connectivity and separate adult consent. Never bundle the .env file. A machine without the cache cannot reproduce semantic lookup or RAG offline from the two ZIPs alone.

## Environment observed

Apple Silicon, Python 3.12.16, Node 26.15.0, React 19.3.0, TypeScript 7.0.2 and Vite 8.3.7. FastAPI 0.142.2, Pydantic 2.13.5, pydantic-settings 2.15.0, uvicorn 0.54.0, Torch 2.10.0 and safetensors 0.8.0. PDF/DOCX uses pypdf 6.21.4, defusedxml 0.7.1 and psutil 7.2.2. Extras observed were sentence-transformers 6.3.0, transformers 5.27.1, NumPy 2.5.5, ChromaDB 1.5.9, google-genai 2.34.0 and Neo4j driver 6.4.1. PyG 2.8.1 is installed with the training extra for earlier models. CC-SK4 uses Torch directly. The source lock does not guarantee every optional transitive version on every platform.

The full historical verification commands require the original lab files. Historical CC-SK1 preprocessing and fitting instructions are in [the methods chapter](README.md#reproduction-and-operation). Do not train over the restored runtime files. The original SCIBS permissions, held-out data and research weights are outside this package.
