# Optional Gemini explanations

**CC-SK4.** [Current grounding and consent flow](primary_methodology.md#student-workflow-grounding-and-qualifications) · [Offline workflow verification](../evaluation/primary_workflow.py). The server recomputes ranking, retrieves local evidence, restricts provider selections and validates complete citation tuples. A rejected response leaves the ranking intact. Earlier demonstrations below are historical.

The [objective audit](skill_model/objective_audit.md) records one authorized live CC-SK1 request and verified software and general skill citations. The default launcher still disables provider use. Do not repeat live verification without permission and a current cost check.

CC-SK1 recomputes membership and retrieves occupation-filtered public evidence including software. Only independently checked source overlaps or the occupational description can support contextual text. No latent values or skill proficiency claims go to Gemini. [Offline example](skill_model/trace.json). The following comparison modes remain available.

Historical profile and hybrid requests recompute the selected ranking and require a matched observation in retrieved evidence. The description-only fallback below applies to isolated learned comparisons. Run `HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.guidance_check` to verify both modes without contacting Google.

## Evidence on experimental interest results

**Explain occupational evidence** requires the same adult opt-in. The main API checks membership by rerunning the selected method locally. It separates supported profile matches from neural predictions. Only public evidence and associated selection metadata enter the provider request. Questionnaire responses, scores and ranks stay local. Without matching profile evidence, an exactly supported occupational description may be used. Otherwise the explanation abstains. A cited fact cannot explain a latent neural factor. Provider failure leaves the order intact.

For a separately authorized live check on the prepared machine, verify Free Tier for the configured project, use the [Chrome dependencies](professor_demo.md#rehearse-before-presenting), start with `.venv/bin/python -m scripts.start --gemini` and run `node frontend/tests/learned-gemini.cjs --confirmed-free-tier-adult-test` from the root. This sends one fictional-adult explanation request for the top weighted-model result, Aerospace Engineers. The regular regression suite runs offline.

For offline regression on the prepared machine, run `HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.gemini_check --weighted-offline`. This command prints the fixed fictional request and validated response for the browser test. It uses the installed weighted checkpoint, local MiniLM and ChromaDB and intercepts the SDK HTTP transport with a deterministic selection and a corrupted citation. It cannot be combined with live flags. The [offline Chrome runner](../frontend/tests/local.sh) includes the response replay when `KG_DEMO=1`. This checks validation and display, without measuring Gemini output quality.

The original lexical, graph and semantic graph results work without Gemini.
Open **Why this career?** on one result, review the disclosure, and opt in for
that request. A failed request leaves the original ranking and evidence explorer
available. Each retry needs fresh consent.

The [release check](verification.md) recorded provider errors after a previous successful demonstration. The launcher disables Gemini unless explicitly started with `--gemini`. The API rejects untrusted browser origins. Local clients still require a trusted machine.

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
   settings. Avoid sensitive information. The explanation endpoint has no
   account requirement or rate limiter. Keep it on loopback.

## Request and privacy

`POST /recommendations/explain` accepts the validated `profile`, one
`occupation_id`, `strategy` (lexical, graph, semantic_graph or a [learned strategy](../backend/app/schemas/learned.py)), `generation`
(copy the preview's generation or the graph's graph_generation), and strict
boolean `adult_consent`. All eleven learned strategies require `answers` for local recomputation. The ordinary explanation explicitly identifies `joint_kg_weighted`. Only the ranking route can omit its strategy. True attests to age 18+ and informed permission for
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
generation. For catalogue methods only positive ranking contributions with matching source
observations qualify. Experimental results use the contextual evidence rules above. Software-only matches lack corpus support. A limited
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
The SDK uses a 45-second HTTP timeout and one attempt. The browser allows
120 seconds including local model loading. No automatic provider fallback.
Run `python -m pytest backend/tests/test_explanations.py` for offline checks.

## One-request integration check

From the repository root activate .venv and install the llm extra if missing. The following preflight runs local retrieval only, even when a key is present.

```sh
source .venv/bin/activate
HF_HUB_OFFLINE=1 python -m evaluation.gemini_check
```

1. Confirm an adult-only test setting, permitted region, approved non-personal inputs, project quota and acceptable charges under the [terms](https://ai.google.dev/gemini-api/terms) and [pricing](https://ai.google.dev/gemini-api/docs/pricing). If costs are unauthorized, stay offline unless the project is confirmed free for this request.
2. Use [AI Studio key management](https://ai.google.dev/gemini-api/docs/api-key) to create a dedicated restricted server credential. Check the project's available [models](https://ai.google.dev/gemini-api/docs/models) against the [structured-output support list](https://ai.google.dev/gemini-api/docs/structured-output). Choose an exact available generateContent model ID. Do not assume a model or billing tier.
3. Use `(umask 077 && touch .env) && chmod 600 .env` from the root. Edit the ignored file locally with a trusted editor, preserving unrelated settings. Set LLM_PROVIDER to gemini, LLM_MODEL to the chosen ID and LLM_API_KEY to the key. Existing exported variables override the file. Never send the key in chat, commit it, print it or pass it on a command line. Avoid debug logging. Rerun preflight. Populated fields do not prove authentication.
4. Only after approval, run once. No API server or account is required.

```sh
HF_HUB_OFFLINE=1 python -m evaluation.gemini_check --live --approved-adult-test-and-cost
```

The digest-pinned visual arts fixture selects the first supported lexical suggestion. The command calls the production explanation service directly with at most one generation attempt, checks the structured selection against matched facts and rechecks every citation against the canonical corpus. It prints counts and generation only, never the returned text or key. It does not test HTTP consent or human usefulness. A failure ends the run. Do not induce quota exhaustion or timeouts. Record provider errors only if observed. Use `python -m pytest backend/tests/test_explanations.py` for controlled offline error and rejection tests. Clear test credentials and restart any running backend after the authorized window. Revoke a disposable key when done.

## Repeat the live browser regression

This is a separate live generation in addition to the CLI. Both checks passed
for one fictional adult case on 23 December 2026. See [verification](verification.md).
Confirm **Free Tier** for the exact key's project under [Billing Tier](https://ai.google.dev/gemini-api/docs/billing)
and check [model pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)
before either command when only free usage is authorized. The flags record
operator confirmation. They cannot inspect billing or enforce a spending cap.

Use the same trusted local checkout for both servers. Start each block in a
separate terminal from the repository root. Keep credentials in the ignored
backend .env only. Use an isolated account database and no access logging.

```sh
HF_HUB_OFFLINE=1 PROFILE_DB_PATH="$(mktemp -d)/demo.sqlite3" \
  .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 \
  --no-access-log --log-level error
```

```sh
npm --prefix frontend run build
.venv/bin/python -m http.server 5173 --bind 127.0.0.1 --directory frontend/dist
```

Use local Chrome and a temporary Playwright installation. The test uses the
reviewed visual arts fixture, verifies consent, clicks once, expands each
citation and checks that ranking and layout remain intact. It never needs the key.

```sh
PW=$(mktemp -d)
npm install --prefix "$PW" playwright-core@1.66.1
NODE_PATH="$PW/node_modules" \
  CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  node frontend/tests/gemini.cjs --confirmed-free-tier-adult-test
```

Stop both servers with Ctrl+C. A failed UI assertion can occur after generation.
Check the failure stage before considering another request. Never include
API keys, response bodies or submitted profiles in reports.
