#!/usr/bin/env bash
# Run only on a provisioned host with an approved image and current backup.
set -euo pipefail
cd "$(dirname "$0")"
: "${TRAVEL_IMAGE:?Specify an approved image digest}"
[[ "$TRAVEL_IMAGE" =~ @sha256:[0-9a-f]{64}$ ]] || { echo 'Expected image@sha256:digest' >&2; exit 2; }
compose() { docker compose -f compose.yaml "$@"; }
compose config --quiet
compose pull
# Serialize schema initialization and retain one healthy worker during upgrades.
compose up -d --wait --wait-timeout 120 cache
for service in api1 api2; do
  compose up -d --no-deps --wait --wait-timeout 150 "$service"
  compose exec -T "$service" curl -fsS http://localhost:8000/ready >/dev/null
  sleep 22 # Allow HAProxy to complete two successful health probes.
done
compose up -d --wait --wait-timeout 120
curl --retry 12 --retry-delay 3 --retry-all-errors --max-time 10 -fsS http://127.0.0.1:8080/ready >/dev/null
echo 'Both replicas and gateway passed readiness.'
