# Travel analytics operational checks

## Report acceptance

The Desktop report works separately. Prior acceptance reports refer to packaged assets and recorded checks. Live browser integration remains pending. CI uses a simulated Microsoft provider.

1. Sign in with an authorized account in a configured test tenant. Open the reporting page. Verify that the Microsoft report renders and that its filters work.
2. Leave the report open through renewal. Confirm the filters persist and the report stays interactive. Do not log authorization headers, response bodies, embed tokens or signed URLs.
3. In a test environment without cloud configuration, verify that the app identifies the fallback and its sample values. Restore configuration, select Retry Power BI and confirm the report renders.
4. Reconcile the same period and filters against the approved Desktop report. Keep a dated record of the result without exporting personal data.

## Service checks

The container smoke job runs with a disposable SQLite database and an ephemeral signing key. It checks /health, /health/db, /ready, /api/metrics and the bundled frontend. This covers startup only. PostgreSQL, tenant connectivity and sustained traffic require separate environment checks.

Monitor latency, error rates and readiness by instance. The in-memory latency window and login limiter are local to each process. Before scaling out, centralize rate-limit state, aggregate metrics and route traffic only to ready replicas. Supply JWT_SECRET_KEY at runtime and use the same secret across replicas. Keep logs free of travel records, credentials and report tokens.
