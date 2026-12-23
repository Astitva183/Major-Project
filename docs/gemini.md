# Optional Gemini explanations

The original lexical, graph and semantic graph results work without Gemini.
Open **Why this career?** on one result, review the disclosure, and opt in for
that request. A failed request leaves the original ranking and evidence explorer
available. Each retry needs fresh consent.

## Local setup

1. Follow the [catalogue](occupation_import.md), [encoder](semantic_graph_recommendations.md)
   and [evidence index](evidence_retrieval.md) guides. Check that **Find evidence**
   works first.
2. Install the optional official SDK in the same Python environment with
   `python -m pip install -e '.[llm]'`. For the full test suite include the
   dev, retrieval, embeddings and training extras. The verified PyG 2.8.1
   environment used torch 2.10.0. PyTorch 2.16.0 failed the existing PyG import.
3. Leave the backend key and model blank to disable generation. For authorized
   use set `LLM_PROVIDER=gemini`, `LLM_MODEL` to an available Gemini model ID
   supporting [structured output](https://ai.google.dev/gemini-api/docs/structured-output)
   via generateContent, and `LLM_API_KEY` to a server-only key in root
   `.env` or backend environment variables. Restart FastAPI. Never use a Vite
   variable, browser request field, committed file or URL for the key.
4. Review [Google's API terms](https://ai.google.dev/gemini-api/terms),
   regional restrictions, data handling, quotas and possible charges before
   enabling. Only enable in an eligible adult setting. Google restricts clients
   directed to or likely to be accessed by people under 18. A checkbox alone
   cannot enforce audience restrictions. Keep generation disabled in mixed-age
   settings. Avoid sensitive information. This development API has no
   authentication or abuse controls. Keep it on loopback.

## Request and privacy

`POST /recommendations/explain` accepts the validated `profile`, one
`occupation_id`, `strategy` (lexical, graph or semantic_graph), `generation`
(copy the preview's generation or the graph's graph_generation), and strict
boolean `adult_consent`. True attests to age 18+ and informed permission for
one external request. This is self-attestation. No stored consent record,
profile, prompt or explanation. Responses are marked no-store.

Only the public occupation title and up to twelve matched public facts with
input categories, local reason numbers and evidence IDs go to Google. These
matches can disclose inferred preferences and skills, including the equivalent
of an exact input. Raw profile fields, skill possession, proficiency, rankings
and scores are excluded. Google may retain or review requests under its terms.
The backend inserts the student's own words only after validation. Avoid
request-body logging and SDK debug traces.

## Grounding and abstention

The backend recomputes the selected preview, checks membership and generation,
then retrieves up to six canonical passages per topic from one local index
generation. Only positive ranking contributions with matching source
observations qualify. Software-only matches lack corpus support. A limited
retrieval window may miss a valid match.

The [Google Gen AI Python SDK](https://googleapis.github.io/python-genai/)
requests JSON using the strict Draft schema. Gemini constructs an extractive
explanation by choosing and ordering one to three reasons, quoting the source,
classifying the factor and citing the passage ID. The server checks each tuple
against the same reason, rejects duplicates and unexpected fields, and renders
bounded sentences locally. Arbitrary generated prose never reaches the UI.
This detects unsupported claims within this constrained format. It cannot
establish whether a ranker's match is meaningful.

Each returned claim has a kind, text and full citation with source references.
Inspect the inline source and database link. The citation supports the
occupational fact. Profile statements come from the student. A local comparison
shows up to one example per skill status using unique exact canonical labels.
Self-reported absence is a possible learning topic. Uncertain, ambiguous or
unreported skills stay unknown. No independent assessment or verified
requirement exists to confirm a gap. US O*NET evidence cannot establish Indian
eligibility.

False consent returns 403, stale or absent suggestions 409, invalid requests
or insufficient support 422, rate limits 429, rejected generation 502,
missing resources/configuration or provider failures 503 and timeouts 504.
The SDK uses a 20-second HTTP timeout and one attempt. The browser allows
120 seconds including local model loading. No automatic provider fallback.
Run `python -m pytest backend/tests/test_explanations.py` for offline checks.
