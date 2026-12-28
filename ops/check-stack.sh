#!/usr/bin/env bash
# Validate configuration in disposable containers. No deployment or production credentials.
set -euo pipefail
cd "$(dirname "$0")"
export TRAVEL_IMAGE=travel-ci DATABASE_URL=postgresql://localhost/test
export JWT_SECRET_KEY="$(openssl rand -hex 32)" METRICS_TOKEN="$(openssl rand -hex 32)"
export ALLOWED_ORIGINS=http://localhost GRAFANA_PASSWORD="$(openssl rand -hex 24)"
docker compose -f compose.yaml config --quiet
docker run --rm -v "$PWD/haproxy.cfg:/tmp/haproxy.cfg:ro" haproxy:3.0-alpine haproxy -c -f /tmp/haproxy.cfg
docker run --rm --entrypoint promtool -v "$PWD/alerts.yml:/etc/prometheus/alerts.yml:ro" \
  -v "$PWD/prometheus.yml:/etc/prometheus/prometheus.yml:ro" \
  -v "$PWD/boards.yml:/run/secrets/metrics_token:ro" prom/prometheus:v3.5.0 check config /etc/prometheus/prometheus.yml
python -m json.tool dashboard.json >/dev/null
