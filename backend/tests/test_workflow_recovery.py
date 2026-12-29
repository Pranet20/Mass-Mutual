import sys
import unittest
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from services.test_runner import TimedResult, execute_automated_system_tests


def test_isolated_checks(tmp_path, monkeypatch):
    sentinel = tmp_path / "application.db"
    sentinel.write_bytes(b"must stay untouched")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{sentinel}")
    data_dir = Path(main.__file__).parent / "data"
    before = {p.name: p.read_bytes() for p in data_dir.glob("*.csv")}
    result = execute_automated_system_tests()
    assert sentinel.read_bytes() == b"must stay untouched"
    assert before == {p.name: p.read_bytes() for p in data_dir.glob("*.csv")}
    assert result["total_tests"] == result["passed"] == len(result["test_details"]) > 0
    assert all(d["duration_ms"] >= 0 for d in result["test_details"])


def test_failed_check_is_reported():
    class Broken(unittest.TestCase):
        def test_failure(self):
            self.fail("example")
    result = TimedResult()
    Broken("test_failure").run(result)
    assert result.details[0]["status"] == "FAILED"


def test_unique_pdf_route(monkeypatch):
    routes = [r for r in main.app.routes if r.path == "/api/export/pdf"]
    assert len(routes) == 1
    monkeypatch.setattr(main, "generate_executive_audit_package_pdf_bytes", lambda: b"%PDF-test")
    monkeypatch.setattr(main, "generate_executive_audit_package_html", lambda: "<h1>Report</h1>")
    client = TestClient(main.app)
    assert client.get("/api/export/pdf").status_code == 401
    from types import SimpleNamespace
    monkeypatch.setitem(main.app.dependency_overrides, main.get_current_user,
                        lambda: SimpleNamespace(role="manager"))
    assert client.get("/api/export/pdf").content == b"%PDF-test"
    assert client.get("/api/export/pdf?format=html").text == "<h1>Report</h1>"


def test_runner_failure_is_explicit(monkeypatch):
    def unavailable():
        raise TimeoutError()
    monkeypatch.setattr(main, "execute_automated_system_tests", unavailable)
    with pytest.raises(main.HTTPException) as exc:
        main.run_system_tests(current_user=None)
    assert exc.value.status_code == 503


def test_new_claim_ids_survive_deletion(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from database.models import Base, FactTravelTicket

    engine = create_engine(f"sqlite:///{tmp_path / 'claims.db'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(main, "SessionLocal", sessions)
    monkeypatch.setattr(main, "generate_pbit_template", lambda: None)
    payload = main.CreateTicketRequest(
        employee_id="A", origin_city="Boston", origin_country="United States",
        dest_city="London", dest_country="United Kingdom", issue_date="2026-01-01",
        travel_date="2026-01-02", return_date="2026-01-03", amount=100, currency="USD"
    )
    user = SimpleNamespace(role="employee", employee_id="A")
    first = main.create_ticket(payload, user)
    with sessions.begin() as db:
        db.query(FactTravelTicket).filter_by(ticket_id=first["ticket_id"]).delete()
    second = main.create_ticket(payload, user)
    for key in ("ticket_id", "trip_id"):
        assert first[key] != second[key]
        assert len(second[key]) <= 50
    engine.dispose()
