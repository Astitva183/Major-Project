#!/usr/bin/env bash
# Run only against a fresh local database and a production UI built for loopback.
set -eu
cd "$(dirname "$0")/../.."
: "${CHROME_PATH:?Set CHROME_PATH to the Chrome executable}"
export HF_HUB_OFFLINE=1 LLM_MODEL='' LLM_API_KEY=''
export TEST_API_PORT="${TEST_API_PORT:-8000}"
export TEST_WEB_PORT="${TEST_WEB_PORT:-5173}"
export TEST_ORIGIN="http://127.0.0.1:$TEST_WEB_PORT"
export ALLOWED_ORIGINS=$(printf '["%s"]' "$TEST_ORIGIN")
export VITE_API_BASE_URL="http://127.0.0.1:$TEST_API_PORT"
npm --prefix frontend run build
.venv/bin/python - <<'PY'
import os, socket
for port in [int(os.environ["TEST_API_PORT"]), int(os.environ["TEST_WEB_PORT"])]:
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"Stop the server on {port} before testing.")
PY
work=$(mktemp -d)
export PROFILE_DB_PATH="$work/test.sqlite3"
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$TEST_API_PORT" --no-access-log --log-level error &
api=$!
.venv/bin/python -m http.server "$TEST_WEB_PORT" --bind 127.0.0.1 --directory frontend/dist > /dev/null 2>&1 &
web=$!
cleanup() {
  # Allow Python to finalize local model resources on normal shutdown.
  kill -INT "$api" 2>/dev/null || true
  kill "$web" 2>/dev/null || true
  wait "$api" "$web" 2>/dev/null || true
  rm -f "$PROFILE_DB_PATH" "$PROFILE_DB_PATH-wal" "$PROFILE_DB_PATH-shm" "$PROFILE_DB_PATH-journal"
  rmdir "$work"
}
trap cleanup EXIT
for i in {1..40}; do
  if curl -sf "$VITE_API_BASE_URL/health" >/dev/null && curl -sf "$TEST_ORIGIN/" >/dev/null; then break; fi
  sleep .25
done
for suite in journeys resumes accounts skills; do
  kill -0 "$api" "$web"
  node "frontend/tests/$suite.cjs"
done
