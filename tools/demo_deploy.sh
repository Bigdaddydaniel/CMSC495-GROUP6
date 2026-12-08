#!/usr/bin/env bash
# Start the actual app on loopback, run an HTTP acceptance check, then stop it.
set -euo pipefail
port="${DEMO_PORT:-8716}"
python -m uvicorn app.main:app --host 127.0.0.1 --port "$port" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true; wait "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..60}; do
  kill -0 "$server_pid" || exit 1
  if curl -fsS "http://127.0.0.1:$port/health" -o /dev/null 2>/dev/null; then break; fi
  sleep 1
done
python - "$port" <<'PY'
import json, sys, httpx
base = "http://127.0.0.1:" + sys.argv[1]
with httpx.Client(base_url=base, trust_env=False) as client:
    health = client.get("/health")
    assert health.status_code == 200 and health.json()["status"] == "ok"
    print("GET /health", health.status_code, health.json())
    for message, expected in [("How do I reset my password?", "answered"), ("I need a refund", "escalated")]:
        result = client.post("/chat", json={"customer_id":"demo", "message":message})
        assert result.status_code == 200 and result.json()["status"] == expected
        print("POST /chat", result.status_code, result.json()["status"], result.json()["source"])
print("PASS: isolated deployment accepted")
PY
