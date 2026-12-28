#!/usr/bin/env bash
# Disposable GitHub-hosted CI stack. Never use an existing project or database.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]] || exit 2
cd "$(dirname "$0")"
project="travel-check-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
export TRAVEL_IMAGE="$project:ci" METRICS_TOKEN="$(openssl rand -hex 32)"
export JWT_SECRET_KEY="$(openssl rand -hex 32)" POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export ALLOWED_ORIGINS=http://localhost GRAFANA_PASSWORD="$(openssl rand -hex 24)"
export DATABASE_URL="postgresql://postgres:$POSTGRES_PASSWORD@database:5432/postgres"
override="$(mktemp)"
cat >"$override" <<'YAML'
services:
  database:
    image: postgres:16-alpine
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 3s
      retries: 20
  prometheus:
    ports: ["127.0.0.1:9090:9090"]
YAML
stack() { docker compose -p "$project" -f compose.yaml -f "$override" "$@"; }
cleanup() {
  stack down -v --remove-orphans
  rm -f "$override"
}
trap cleanup EXIT
docker build -t "$TRAVEL_IMAGE" ..
stack up -d --wait --wait-timeout 120 database cache
stack up -d --wait --wait-timeout 150 api1
stack up -d --wait --wait-timeout 150 api2
stack up -d --wait --wait-timeout 120
probe() {
  curl --retry 15 --retry-delay 3 --retry-all-errors --max-time 10 -fsS "$1"
}
probe http://127.0.0.1:8080/ready
probe http://127.0.0.1:3001/api/health
probe http://127.0.0.1:9090/-/ready
python - <<'PY'
import json, time, urllib.request
for _ in range(18):
    with urllib.request.urlopen("http://127.0.0.1:9090/api/v1/targets", timeout=5) as response:
        targets = json.load(response)["data"]["activeTargets"]
    if len(targets) == 2 and all(t["health"] == "up" for t in targets):
        print("Both metrics targets healthy")
        break
    time.sleep(3)
else:
    raise SystemExit("One or both scrapes failed")
PY
stack stop api1
sleep 22
probe http://127.0.0.1:8080/ready
stack up -d --wait --wait-timeout 150 api1
probe http://127.0.0.1:8080/ready
