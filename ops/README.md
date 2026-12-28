# Operating the travel API

Use the root Compose file for a single instance. This separate stack targets a
Docker host with a managed PostgreSQL database. It does not provision cloud
resources. Do not run it against a populated database without a verified backup.

## Prepare

1. Build the reviewed Dockerfile, scan it, publish it to your authorized registry
   and set TRAVEL_IMAGE to an immutable image@sha256 digest. Keep the prior digest.
   Use a current Docker Compose v2 supporting environment-backed secrets.
2. Supply DATABASE_URL (PostgreSQL), JWT_SECRET_KEY, ALLOWED_ORIGINS, METRICS_TOKEN
   and GRAFANA_PASSWORD from the host secret store. Generate independent random
   values. Both replicas need the same signing key. Provision authorized users
   separately. Do not reuse a Redis namespace between databases or environments.
   Configure provider credentials for optional integrations via a private host
   override if used. No credentials belong in this directory.
3. Allow up to 30 database connections across the two replicas, plus migration
   and maintenance capacity. Apply reviewed schema migrations first. After the
   tables exist, inspect representative plans and run
   `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f ops/indexes.sql` outside a transaction.
   Check pg_index.indisvalid after interruption. Drop only newly added indexes
   concurrently if plans regress. The app never applies these indexes automatically.
4. Run `bash ops/check-stack.sh` for container configuration checks. On staging,
   run `bash ops/rollout.sh`. It updates one replica at a time, waits for readiness,
   then checks the gateway. It does not perform automatic database rollback.
   Terminate TLS at a trusted ingress. The gateway binds to host loopback on 8080.
   Keep API ports private. The gateway replaces forwarded addresses with the
   immediate peer. Account for NAT or a trusted ingress when sizing login limits.
5. Check both readiness probes and test a known login, employee page, dashboard
   totals, CSV export and an authorized feed before opening traffic. Verify the
   provider-backed Power BI report separately. Never run demo seeding in production.

## Validate and monitor

Run `python scripts/check_load.py` against an isolated local seeded server with
MANAGER_EMAIL and MANAGER_PASSWORD exported. PORT defaults to 8000. The harness
uses 10 clients, 240 reads and a configurable P95_LIMIT_MS (default 2000).
These checks detect regressions and do not establish production capacity.

Open Grafana over an SSH tunnel to host port 3001. The Travel dashboard tracks
replicas, request rate, time to headers, errors, cache activity and memory.
Inspect Prometheus targets and alerts internally. Rules are evaluated locally.
Configure an authorized Alertmanager receiver before relying on notifications.
Correlate JSON application logs by request_id. Avoid logging URLs or bearer tokens.

Redis is internal and ephemeral. API cache entries expire within 120 seconds.
Search includes computed hotel and trip fields and can read the full directory.
Normal pages load tickets only for the selected employees. Cache outages bypass
report caching. Failed invalidation may leave data stale for the remaining TTL.
Shared login limits fail closed on Redis outage. Restore Redis before retrying
sign-in. Session authorization uses database lookups on the shared stack.
PostgreSQL transaction locks reject overlapping imports. Wait for commit or
rollback and inspect batch status before retrying an import.

## Recovery

On a failed gate stop promotion. Keep the healthy replica serving. Inspect
`docker compose -f ops/compose.yaml ps` and the affected service logs. Restore
the prior compatible configuration and TRAVEL_IMAGE, change CACHE_NAMESPACE
for incompatible cached payloads, then rerun the rollout. Check both replicas,
record counts, financial totals and the latest successful batch. For suspected
data loss, stop writers, preserve logs and restore the verified backup into a
separate database. Reconcile and obtain owner approval before switching traffic.
Never delete the database volume as a recovery step. This single-host setup
cannot survive host failure. Exercise restoration and failover in staging.
