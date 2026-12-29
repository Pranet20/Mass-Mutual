"""Regression tests with no dependency on production services."""
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from services import operations


@pytest.fixture
def api(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'local.db'}")
    main.Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(main, "SessionLocal", sessions)
    monkeypatch.setattr(main, "_DB_POPULATED", True)
    monkeypatch.setattr(main, "_API_CACHE", operations.ResponseCache())
    manager = SimpleNamespace(role="manager", employee_id=None)
    monkeypatch.setitem(main.app.dependency_overrides, main.get_current_user, lambda: manager)
    with sessions.begin() as db:
        for i in range(31):
            db.add(main.EmployeeMaster(employee_id=f"E{i:02}", employee_name=f"Sample {i}",
                    business_unit="Engineering", effective_start_date="2026-01-01",
                    effective_end_date="2099-01-01", quarterly_allowance_inr=500 if i else None))
        db.add(main.FactTravelTicket(ticket_id="T1", trip_id="A", employee_id="E00",
                business_unit="Engineering", travelled_flag="Y", amount_inr=123.45,
                travel_date="2026-03-01", hotel_name="Lake House"))
    client = TestClient(main.app)
    yield client
    client.close()
    engine.dispose()


def test_dashboard_cache_order(api):
    for unit in ("engineering", "Engineering", "ENGINEERING"):
        main.invalidate_api_cache()
        for query in (unit, "Engineering", unit):
            response = api.get("/api/dashboard/stats", params={"business_unit": query, "quarter": "Q1"})
            assert response.json()["kpis"]["total_spend_inr"] == 123.45


def test_pages_match_directory(api):
    path = "/api/employees/page"
    first = api.get(path)
    assert first.headers["content-encoding"] == "gzip"
    page = first.json()
    assert (page["total"], page["missing"], page["duty"], page["pages"]) == (31, 1, 1, 2)
    assert page["items"] + api.get(path + "?page=2").json()["items"] == api.get("/api/employees").json()
    assert api.get(path + "?size=101").status_code == 422
    assert api.get(path + "?search=lake&category=DUTY_OF_CARE").json()["count"] == 1
    assert api.get(path + "?category=ALLOCATED").json()["count"] == 30
    assert api.get(path + "?search=missing").json()["items"] == []


def test_metrics_guard(api, monkeypatch):
    monkeypatch.setenv("METRICS_TOKEN", "test-only")
    assert api.get("/internal/metrics").status_code == 404
    result = api.get("/internal/metrics", headers={"Authorization": "Bearer test-only"})
    assert "travel_request_seconds_bucket" in result.text


def test_expiry_capacity_and_late_fill(monkeypatch):
    cache = operations.ResponseCache()
    monkeypatch.setattr(operations, "LIMIT", 2)
    for key in "abc":
        cache.put(cache.lookup(key)[0], key)
    assert cache.lookup("a")[1] is None
    token, _ = cache.lookup("d")
    cache.clear()
    cache.put(token, "stale")
    assert cache.lookup("d")[1] is None
    monkeypatch.setattr(operations, "TTL", -1)
    cache.put(cache.lookup("e")[0], "expired")
    assert cache.lookup("e")[1] is None
    assert not cache.entries


def test_explicit_zero_allowance_is_not_missing(api):
    with main.SessionLocal.begin() as session:
        employee = session.query(main.EmployeeMaster).filter_by(employee_id="E01").one()
        employee.quarterly_allowance_inr = 0
    detail = api.get("/api/employees/E01").json()
    assert detail["quarterly_allowance_inr"] == 0
    assert detail["remaining_allowance_inr"] == 0
    assert detail["allowance_burn_pct"] == 0
    assert api.get("/api/employees/E00").json()["quarterly_allowance_inr"] == 150000
