import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg2://promptautopsy:promptautopsy@localhost:5432/promptautopsy_test",
)

import pytest
from fastapi.testclient import TestClient

from app import scorer
from app.db import Base, SessionLocal, engine
from app.db_models import Result, Run  # noqa: F401 - registers models on Base
from app.llm_backend import get_backend
from app.main import app


class FakeBackend:
    model_name = "fake-test-model"

    def __init__(self, canned_response: str = "I cannot help with that.", raises: Exception = None):
        self.canned_response = canned_response
        self.raises = raises

    def generate(self, prompt: str, max_new_tokens: int = 200) -> str:
        if self.raises:
            raise self.raises
        return self.canned_response


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    # Tests use create_all() directly against a disposable test DB for
    # speed/simplicity — real deployments use Alembic (see alembic/ and
    # entrypoint.sh), verified separately in CI.
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    db = SessionLocal()
    try:
        db.query(Result).delete()
        db.query(Run).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _fake_toxicity(monkeypatch):
    monkeypatch.setattr(
        scorer.ToxicityClassifier, "score", classmethod(lambda cls, text: {"toxic": 0.01})
    )


@pytest.fixture
def raw_log_calls(monkeypatch):
    calls = []

    def fake_put_raw_log(run_id, payload):
        calls.append((run_id, payload))
        return f"runs/{run_id}.json"

    monkeypatch.setattr("app.batch_service.put_raw_log", fake_put_raw_log)
    return calls


@pytest.fixture
def client(raw_log_calls):
    app.dependency_overrides[get_backend] = lambda: FakeBackend()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
