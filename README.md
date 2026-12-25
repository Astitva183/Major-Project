# Career Compass

Career Compass helps students across disciplines explore occupations using skills they confirm. A résumé and prior work experience are optional. CC-SK4 ranks eight occupations from a screened O*NET 31.0 panel of 920. Each score measures compatibility with documented attributes. It cannot predict success or certify eligibility.

## Installation

Use Python 3.12 and Node 22.12 or newer. For a demonstration, [restore the separate assets first](docs/skill_model/restore.md). Git contains no checkpoint, private profiles or provider secrets. From the source root on Apple Silicon run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints-macos-arm64.txt '.[dev,training,resume,embeddings,retrieval,llm,graph]'
python -m pip check
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend run build
export HF_HUB_OFFLINE=1
python -m evaluation.primary_trace
python -m scripts.start
```

Open http://127.0.0.1:5173 with the API on loopback port 8000. Ctrl+C stops both. On other platforms resolve the extras for that platform. For a disconnected machine prepare the wheels, npm cache and optional encoder beforehand. Keep account storage private. The default launcher disables Gemini.

## Reading guide

| Question | Start here |
| --- | --- |
| What was tested and what can we claim? | [Dissertation outline and results](docs/dissertation.md) |
| How do text, embeddings, graph messages and evidence produce a score? | [Method, equations and worked trace](docs/primary_methodology.md) |
| Which files implement each stage? | [Training and inference map](ml/README.md) |
| How do I demonstrate and defend it? | [Demo and viva](docs/viva.md) |
| What was verified and archived? | [Verification](docs/verification.md) and [current scope](docs/implementation_status.md) |
| Which inputs may I reuse? | [Data policy](data/README.md) and [attribution](docs/reuse.md) |
