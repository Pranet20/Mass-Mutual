"""Bounded, read-only request mix. Run only against a disposable local demo."""
from concurrent.futures import ThreadPoolExecutor
import math
import os
from time import perf_counter

import httpx


def main():
    port = int(os.getenv("PORT", "8000"))
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=20) as client:
        token = os.getenv("LOAD_TOKEN")
        if not token:
            login = client.post("/api/auth/login", json={
                "email": os.environ["MANAGER_EMAIL"], "password": os.environ["MANAGER_PASSWORD"],
            })
            login.raise_for_status()
            token = login.json()["access_token"]
        client.headers["Authorization"] = "Bearer " + token
        paths = ["/ready", "/api/employees/page", "/api/dashboard/stats", "/api/powerbi/analytics"]

        def request(path):
            start = perf_counter()
            response = client.get(path)
            response.raise_for_status()
            body = response.json()
            if path == "/api/employees/page" and not (0 < len(body["items"]) <= 25):
                raise ValueError("Use a seeded demo with at least one employee")
            return (perf_counter() - start) * 1000, len(response.content)

        with ThreadPoolExecutor(max_workers=10) as pool:
            timings = list(pool.map(request, paths * 60))
        for i, path in enumerate(paths):
            samples = sorted(timings[i::len(paths)])
            p95 = samples[math.ceil(len(samples) * 0.95) - 1][0]
            print(f"{path}  n={len(samples)}  p95={p95:.1f}ms  bytes={samples[0][1]}")
            if p95 > float(os.getenv("P95_LIMIT_MS", "2000")):
                raise SystemExit(f"{path} exceeded the configured budget")


if __name__ == "__main__":
    main()
