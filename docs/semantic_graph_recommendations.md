# Semantic embeddings and graph-based exploration

## Modes

The existing `POST /recommendations/preview` lexical baseline is unchanged.
The new `POST /recommendations/graph` endpoint accepts the same validated profile
inside a request envelope:

```json
{
  "strategy": "graph",
  "profile": {
    "interests": ["Working with plants"],
    "skills": [{"name": "Writing", "possession": "has_skill"}]
  }
}
```

- `graph` (default) traverses the verified occupational graph in memory. It does
  not require a database or model; it uses the same source-backed nodes and
  relationships as the Neo4j importer.
- `semantic_graph` additionally maps interests, activities and studied subjects
  to graph concepts using cosine similarity of local Sentence Transformer vectors.
  If the model or matching index is unavailable it returns HTTP 503 with
  `embeddings_unavailable`. It never silently swaps strategies.
- Neither mode is the proposed learned GCN/GMF ranker. They are interpretable
  baselines that can later be evaluated and compared with learned models.

## Embedding index

The encoder is
[all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/c9745ed1d9f207416be6d2e6f8de32d1f16199bf)
at immutable revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, an
English-language 384-dimensional encoder with Apache-2.0 license. It does not
establish skill possession, career suitability or Indian entry eligibility.

After importing O*NET, from the repository root in the same environment:

```sh
python -m pip install -e ".[embeddings]"
python -m scripts.embed_catalogue --allow-download
```

The second command explicitly permits downloading the pinned model. Subsequent
runs can omit the flag to use the local model cache. Application inference never
downloads model weights or sends student text to a hosted model.

Only source graph concept labels (skills, interests and activities) are encoded.
Software workplace examples use exact matching and do not consume embedding storage. Each vector is normalized and matched by deterministic UID order.
`storage/graph_embeddings` (configurable via `EMBEDDING_PATH`) is ignored by Git.
The generation manifest binds the graph version, model ID/revision, dimension,
row count, label hash and vectors checksum; the complete generation is published
before an atomic CURRENT update. Incompatible, stale, missing and corrupt
indexes are refused. The loader disallows pickle data. No student vectors,
profile history or queries are persisted.

## Ranking and explanations

1. Use baseline input preprocessing: ignore negated/ambiguous text, duplicates,
   unknown and explicitly absent skills. Studied subjects are preparation,
   not evidence of skill possession.
2. For interests, activities and subjects compare each input with eligible
   graph concept labels. Unique exact match contributes 1; lexical token match
   contributes 0.85; semantic-only candidates use cosine similarity of at least
   0.55 (rounded to six decimals). Keep five concepts per input. Only unique
   exact skill/software label matches can contribute self-reported preparation.
   Approximate skill names still require review. Software workplace examples only
   match exact names, never partial text or semantic similarity.
3. Traverse reverse edges from matched concept to occupations. Exclude
   suppressed or not-relevant observations. Interest ratings must use OI
   at least 4; skill/activity ratings must use IM at least 3. Software edges
   represent workplace examples, not mandatory prerequisites. The edge factor is
   OI / 7 or IM / 5 within its own scale (1 for exact software matches),
   multiplied by match strength. This is a provisional heuristic, not a
   comparison of raw rating scales.
4. Keep the strongest edge per input and occupation. Discard inputs that match
   more than half the catalogue or no occupations, reporting a notice.
5. Sort by summed interest/activity match contributions first, preparation
   second, then stable title/code. Retain one specialization per base code,
   at most eight results; show no generic padding if matches are unavailable.

Every counted contribution returns the input, actual graph concept UID/name,
relationship type, source file/row, scale/value/date and matching method.
The factors are separate method-relative measures, not probabilities or an
assessed suitability score. Thresholds and weights are provisional, not tuned
on an independent evaluation set. Semantic proximity is not proof of relevance.

The application has no new startup dependency. In the existing Career exploration
page, select Lexical matching, Graph matching, or Semantic graph matching. The
new results view exposes graph reasons and their original source rows; unavailable
semantic mode shows a clear recovery message. FastAPI interactive docs at `/docs`
also expose the new endpoint. A future milestone will integrate a live Neo4j query path.
