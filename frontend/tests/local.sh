#!/usr/bin/env bash
# Run only against a fresh local database and a production UI built for loopback.
set -eu
cd "$(dirname "$0")/../.."
: "${CHROME_PATH:?Set CHROME_PATH to the Chrome executable}"
export HF_HUB_OFFLINE=1 LLM_MODEL='' LLM_API_KEY=''
export TEST_API_PORT="${TEST_API_PORT:-8000}"
export VITE_API_BASE_URL="http://127.0.0.1:$TEST_API_PORT"
npm --prefix frontend run build
.venv/bin/python - <<'PY'
import os, socket
for port in [int(os.environ["TEST_API_PORT"]), 5173] + ([8011] if os.getenv("RESEARCH_DEMO")=="1" else []):
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"Stop the server on {port} before testing.")
PY
work=$(mktemp -d)
export PROFILE_DB_PATH="$work/test.sqlite3"
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$TEST_API_PORT" --no-access-log --log-level error &
api=$!
.venv/bin/python -m http.server 5173 --bind 127.0.0.1 --directory frontend/dist > /dev/null 2>&1 &
web=$!
cleanup() {
  # Allow Python to finalize local model resources on normal shutdown.
  if [[ -n "${demo_pid:-}" ]]; then
    kill -INT "$demo_pid" 2>/dev/null || true
    wait "$demo_pid" 2>/dev/null || true
  fi
  kill -INT "$api" 2>/dev/null || true
  kill "$web" 2>/dev/null || true
  wait "$api" "$web" 2>/dev/null || true
  rm -f "$PROFILE_DB_PATH" "$PROFILE_DB_PATH-wal" "$PROFILE_DB_PATH-shm" "$PROFILE_DB_PATH-journal"
  rmdir "$work"
}
trap cleanup EXIT
for i in {1..40}; do
  if curl -sf "$VITE_API_BASE_URL/health" >/dev/null && curl -sf http://127.0.0.1:5173/ >/dev/null; then break; fi
  sleep .25
done
if [[ "${RESEARCH_DEMO:-}" == 1 ]]; then
  .venv/bin/python -m ml.scibs_dev.demo serve &
  demo_pid=$!
fi
for suite in journeys resumes accounts research; do
  kill -0 "$api" "$web"
  node "frontend/tests/$suite.cjs"
done
if [[ "${RESEARCH_DEMO:-}" == 1 ]]; then
  node frontend/tests/learned.cjs
fi
if [[ "${KG_DEMO:-}" == 1 ]]; then
  node frontend/tests/skills.cjs
  node frontend/tests/guidance.cjs
  node frontend/tests/learned-gemini.cjs --offline
fi
