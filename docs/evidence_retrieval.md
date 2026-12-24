# Evidence retrieval and grounded source extracts

**Current pinned corpus and index v3.** Knowledge, task, detailed activity and preparation passages extend the original topics. A verified SK4 graph pack is required. Ingest and build using the same commands under [restoration](skill_model/restore.md). The pinned generation uses v3 subdirectories of the configured corpus and Chroma roots, preserving v2. Job zones describe typical preparation only. [Verified citations](skill_model/sk4/workflow.json) use offline provider transport. Earlier records follow.

**Corpus and index v2.** The software topic adds exact workplace examples with file, row and element ID. They carry no importance scores. Re-ingest and rebuild a v1 installation. CC-SK1 can query a matched software name locally alongside the four previous topics.

Career Compass uses **vector retrieval over source-backed O*NET facts**. MiniLM embeds a query locally. ChromaDB searches the selected occupation and topic. The backend checks the returned IDs and text against canonical catalogue passages. The evidence browser makes no hosted calls. The separately consented [Gemini workflow](gemini.md) selects evidence from validated options and the backend renders the cited sentences.

The system does not run live Neo4j GraphRAG. Neo4j mirrors the public graph for inspection. Frozen graph tensors support the primary ranking. An in-memory graph match can supply separate profile context, but retrieval queries target ChromaDB. Neither retrieval nor Gemini revises the ranking.

## Source and scope

The first corpus is generated from the verified, pinned O*NET 31.0
catalogue, not from arbitrary websites or student files. All material is
attributed to USDOL/ETA, licensed under CC BY 4.0, with the original ZIP URL,
archive checksum, source release, retrieval date, and modification notice.
See [occupation import](occupation_import.md) and [reuse](reuse.md).
A passage includes the occupation code, title, topic, exact source text
or a semicolon-separated group of up to six names from the same source
family, and references identifying the source file/field, source row
when available, element ID, scale, rating and observation date. The ID is
a SHA-256 over canonical content, schema and catalogue generation.
Description/title passages do not have a source row in the normalized
catalogue; their occupation ID and source field identify them.

Topics: overview, skills, interests, activities. Rating selection reuses
the existing facts policy (OI >= 4, IM >= 3; no suppressed or
not-relevant observations). This is an exploration filter, not a legal
or educational requirement or inference of user skill possession. Software
listings, unrelated external content, education prerequisites, employment
outcomes, and India-specific requirements are not indexed. The corpus is US
occupational information, not validated evidence of suitability in India.

## Local setup

Run from the root of the repository, with the existing verified catalogue
and pinned MiniLM encoder already installed per [semantic graph setup](semantic_graph_recommendations.md).

```bash
python -m pip install -e '.[embeddings,retrieval]'
python -m scripts.ingest_evidence
python -m scripts.build_evidence_index
```

- `EVIDENCE_PATH=data/evidence`: checksummed canonical JSONL and
  generation manifest, ignored by Git. Ingestion is deterministic.
- `CHROMA_PATH=storage/chroma`: local persistent Chroma database, ignored.
  The builder reconstructs the expected corpus from the verified catalogue
  and rejects stale or edited corpus files. It embeds title/topic/excerpt
  with the pinned 384-dimensional MiniLM encoder and explicit embeddings
  (no default Chroma embedder/downloads); cosine HNSW is configured on
  collection creation. MiniLM's tokenizer may truncate very long passages.
- Index collection metadata includes corpus checksum, catalogue generation,
  embedding identity/revision, dimension, count and distance metric.
  A new collection is built separately, and only after all rows are
  present is CURRENT atomically updated. An unsuccessful build leaves the
  previous published pointer intact. Exact index vectors/HNSW internals
  are not cryptographically verified at request time; the service always
  rechecks the returned IDs/text against canonical source facts.
- `python -m scripts.refresh_evidence` explicitly re-ingests then builds
  against the current catalogue. No scheduled refresh, remote crawler or
  silent network model download. After a new catalogue import, old index
  generations are rejected rather than silently reused. Old collections
  remain local until an operator cleans up; run builds serially and stop
  the server for database maintenance.

Chroma and sentence transformers are optional; application startup and
existing ranking routes do not import or connect to them. Telemetry is
disabled on the Chroma client. No profile, query, prompt, or recommendation
is inserted into the index; do not enter personal data into the evidence
search. No external provider receives the query.

## API and frontend

`POST /careers/{occupation_id}/evidence` with JSON:

```json
{"topic":"skills","query":"problem solving","limit":4}
```

Topic defaults to overview, query is optional (120 characters max),
limit defaults to 4 and accepts 1–6. The code is taken from the validated
career catalogue. Chroma filters by both occupation ID and topic before
vector search. The service compares returned IDs and exact text with the
source-derived candidates; malformed, mismatched and incomplete results
fail closed. Results include cosine similarity (not confidence or
suitability), source metadata, exact references, stable passage IDs, and
catalogue/index provenance. Optional free-text query results use a
provisional cosine threshold of .30; topic-only browsing skips that
threshold. Similarity is not evidence that an arbitrary question has been
answered, and relevance quality/thresholds require evaluation. Empty matches
return `insufficient_evidence`; missing/stale/corrupt resources return
503 with a remediation message, unknown career 404, invalid body 422.
No query echoed/historical search persisted; POST and no-store responses.

On either recommendation results page expand **Explore source evidence**
for any returned career, choose a topic and optionally enter search
terms, then select **Find evidence**. Sources, observations and licensing
are inspectable; no change to rank, recommendation profile or score occurs.
Missing index failure is isolated to the evidence panel.

The separate [Gemini explanation endpoint](gemini.md) consumes verified
passages after consent. Independent grounding evaluation remains pending.
