"""Production regressions run only on temporary databases."""
import secrets
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
import seed_data
from database import models
from services.runtime import signing_key


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'startup.db'}")
    monkeypatch.setattr(models, "engine", engine)
    monkeypatch.setattr(main, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(main, "_DB_POPULATED", False)
    monkeypatch.setenv("ENV", "production")
    models.init_db(replace_view=False)
    yield engine
    engine.dispose()


@pytest.mark.parametrize("key", ["", "short", " " * 40, "x" * 32,
                                 "your_strong_random_jwt_secret_key_change_in_production"])
def test_secret_required(monkeypatch, key):
    monkeypatch.setenv("ENV", "development")
    monkeypatch.setenv("ENVIRONMENT", " Production ")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("JWT_SECRET_KEY", key)
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        signing_key()
    valid = secrets.token_hex(32)
    monkeypatch.setenv("JWT_SECRET_KEY", valid)
    assert signing_key() == valid


def test_empty_production_never_seeds(isolated, monkeypatch):
    monkeypatch.setattr(seed_data, "init_db", lambda: pytest.fail("Unexpected seed initialization"))
    with pytest.raises(RuntimeError, match="disabled"):
        seed_data.generate_all_data()
    with main.SessionLocal() as session:
        main.ensure_database_populated(session)
        assert session.query(models.User).count() == 0
    assert main.readiness_check()["records_loaded"] == {"fact_travel_tickets": 0, "employee_master": 0}


@pytest.mark.parametrize("mode", ["production", "development"])
def test_missing_demo_manager_preserves_employee(isolated, monkeypatch, mode):
    monkeypatch.setenv("ENV", mode)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.setattr(seed_data, "generate_all_data", lambda: pytest.fail("Unexpected reseed"))
    with main.SessionLocal() as session:
        session.add(models.EmployeeMaster(employee_id="KEEP", employee_name="Existing", business_unit="Test",
                                          effective_start_date="2025-01-01", effective_end_date="2099-01-01",
                                          quarterly_allowance_inr=1234))
        session.commit()
        main.ensure_database_populated(session)
        assert session.query(models.EmployeeMaster).one().quarterly_allowance_inr == 1234


def test_readiness_requires_queryable_view(isolated):
    with isolated.begin() as conn:
        conn.execute(text("DROP VIEW vw_travel"))
    with pytest.raises(main.HTTPException) as failure:
        main.readiness_check()
    assert failure.value.status_code == 503
    with isolated.begin() as conn:
        conn.execute(text("CREATE VIEW vw_travel AS SELECT 42 AS ticket_id"))
    models.init_db(replace_view=False)
    with isolated.connect() as conn:
        assert conn.execute(text("SELECT ticket_id FROM vw_travel")).scalar() == 42
    assert main.readiness_check()["vw_travel_accessible"]
