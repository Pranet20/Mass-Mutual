"""Exercise imports without touching the configured database or Power BI files."""
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from database.models import Base, EmployeeMaster, FactTravelTicket, FXRate
from pipeline import validation


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'isolated.db'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(main, "SessionLocal", sessions)
    monkeypatch.setattr(validation, "SessionLocal", sessions)
    monkeypatch.setattr(main, "ensure_database_populated", lambda session: None)
    monkeypatch.setattr(main, "generate_pbit_template", lambda: None)
    monkeypatch.setattr(main, "_API_CACHE", main.ResponseCache())
    manager = SimpleNamespace(role="manager", email="manager@example.org", employee_id=None)
    monkeypatch.setitem(main.app.dependency_overrides, main.get_current_user, lambda: manager)
    # No lifespan here. Startup would seed the application's configured database.
    client = TestClient(main.app)
    yield client, sessions
    client.close()
    engine.dispose()


def upload(client, body, target="employees"):
    return client.post(f"/api/{target}/upload-csv", files={"file": ("sample.csv", body, "text/csv")})


def test_employee_only_and_cache(isolated):
    client, sessions = isolated
    assert client.get("/api/employees").json() == []
    assert client.get("/api/employees/page").json()["total"] == 0
    assert upload(client, "employee_id,employee_name\nA,Sample").json()["created_count"] == 1
    assert client.get("/api/employees").json()[0]["employee_id"] == "A"
    assert client.get("/api/employees/page").json()["total"] == 1
    assert upload(client, "employee_id,quarterly_allowance_inr\nA,1000").json()["updated_count"] == 1
    assert client.get("/api/employees").json()[0]["quarterly_allowance_inr"] == 1000
    with sessions() as db:
        assert db.query(FactTravelTicket).count() == 0


@pytest.mark.parametrize("body", [
    "name\nSample", "employee_id,employee_name\n", "employee_id,employee_name\nA,One\nA,Two",
    "employee_id,employee_name,quarterly_allowance_inr\nA,One,125\nB,Two,invalid",
    "employee_id,employee_name,quarterly_allowance_inr\nA,One,NaN",
    "employee_id,employee_name,ticket_id\nA,One,T1", b"employee_id,employee_name\nA,\xff",
])
def test_invalid_employee_import_is_atomic(isolated, body):
    client, sessions = isolated
    assert upload(client, body).status_code == 422
    with sessions() as db:
        assert db.query(EmployeeMaster).count() == 0


def test_claim_fx_lineage(isolated):
    client, sessions = isolated
    upload(client, "employee_id,employee_name\nA,One")
    with sessions.begin() as db:
        db.add(FXRate(currency_code="EUR", rate_to_inr=92, effective_date="2026-01-01", source="fixture"))
    result = client.post("/api/tickets/create", json=dict(
        employee_id="A", origin_city="Mumbai", origin_country="India", dest_city="Paris",
        dest_country="France", issue_date="2026-03-01", travel_date="2026-03-10",
        return_date="2026-03-12", amount=100, currency="eur"
    ))
    assert result.json()["amount_inr"] == 9200
    with sessions() as db:
        row = db.query(FactTravelTicket).one()
        assert (row.currency, row.amount_original, row.fx_rate, row.amount_inr) == ("EUR", 100, 92, 9200)
        assert (row.fx_rate_date, row.fx_source) == ("2026-01-01", "fixture")


def test_append_replace_and_rollback(isolated, monkeypatch):
    client, sessions = isolated
    upload(client, "employee_id,employee_name\nA,One")
    body = "ticket_id,employee_id,travel_date,amount,currency,trip_id,ticket_status\nCUSTOM,A,2026-04-01,12.34,INR,TR1,ISSUED"
    assert upload(client, body, "pipeline").json()["fact_records_published"] == 1
    assert upload(client, body, "pipeline").json()["existing_rows_skipped"] == 1
    url = "/api/pipeline/run"
    data = {"dataset": "dataset_3", "reset_fact": False}
    assert client.post(url, json=data).status_code == 200
    assert client.post(url, json=data).json()["fact_records_published"] == 0
    data.update(dataset="dataset_2", reset_fact=True)
    with monkeypatch.context() as patch:
        def fail(_):
            raise ValueError("Simulated failure after cleansing")
        patch.setattr(validation, "derive_business_rules", fail)
        assert client.post(url, json=data).status_code == 422
    with sessions() as db:
        assert db.get(FactTravelTicket, "CUSTOM").amount_inr == Decimal("12.34")
        assert db.query(EmployeeMaster).filter_by(employee_id="A").count() == 1
        assert db.query(FactTravelTicket).count() == 211
    assert client.post(url, json=data).status_code == 200
    with sessions() as db:
        assert db.get(FactTravelTicket, "CUSTOM") is None
        assert db.query(FactTravelTicket).count() == 490


def test_ticket_validation_and_quarantine(isolated):
    client, sessions = isolated
    header = "ticket_id,employee_id,travel_date,amount,currency\n"
    assert upload(client, header + "T1,A,2026-01-01,10,", "pipeline").status_code == 422
    body = header + "T1,A,2026-01-01,NaN,INR\nT2,A,2026-01-01,20,XYZ"
    result = upload(client, body, "pipeline").json()
    assert result["records_quarantined"] == 2
    assert result["fact_records_published"] == 0
    with sessions() as db:
        assert db.query(FactTravelTicket).count() == 0


def test_busy_reset_leaves_directory_intact(isolated):
    client, sessions = isolated
    upload(client, "employee_id,employee_name\nA,One")
    with validation._PIPELINE_EXECUTION_LOCK:
        res = client.post("/api/pipeline/run", json={"dataset": "dataset_1", "reset_fact": True})
        assert res.status_code == 409
    with sessions() as db:
        assert db.query(EmployeeMaster).one().employee_id == "A"
