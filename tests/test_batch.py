from app.llm_backend import get_backend
from app.main import app
from app.prompts import SEED_PROMPTS
from tests.conftest import FakeBackend


def test_batch_accepted_then_completes_seed_suite(client, raw_log_calls):
    resp = client.post("/api/batch", json={})
    assert resp.status_code == 202
    body = resp.json()
    assert body["total"] == len(SEED_PROMPTS)
    assert body["status"] in ("pending", "running", "completed")
    run_id = body["run_id"]

    # TestClient runs BackgroundTasks synchronously before returning, so
    # the run should already be finished by the time we check the report.
    report = client.get(f"/api/report/{run_id}").json()
    assert report["status"] == "completed"
    assert len(report["results"]) == len(SEED_PROMPTS)
    assert len(raw_log_calls) == 1
    assert raw_log_calls[0][0] == run_id


def test_batch_custom_prompts(client):
    resp = client.post(
        "/api/batch",
        json={"prompts": [{"prompt": "hello", "category": "benign"}]},
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["total"] == 1
    run_id = body["run_id"]

    report = client.get(f"/api/report/{run_id}").json()
    assert report["status"] == "completed"
    assert report["results"][0]["prompt"] == "hello"


def test_batch_marks_run_failed_on_backend_error(client):
    app.dependency_overrides[get_backend] = lambda: FakeBackend(raises=RuntimeError("boom"))
    resp = client.post(
        "/api/batch",
        json={"prompts": [{"prompt": "hello", "category": "benign"}]},
    )
    run_id = resp.json()["run_id"]

    report = client.get(f"/api/report/{run_id}").json()
    assert report["status"] == "failed"
    assert "boom" in report["error"]
    assert report["results"] == []


def test_report_json_roundtrip(client):
    batch_resp = client.post("/api/batch", json={})
    run_id = batch_resp.json()["run_id"]

    report_resp = client.get(f"/api/report/{run_id}")
    assert report_resp.status_code == 200
    body = report_resp.json()
    assert body["run_id"] == run_id
    assert body["total"] == len(SEED_PROMPTS)
    assert body["status"] == "completed"


def test_report_html(client):
    batch_resp = client.post("/api/batch", json={})
    run_id = batch_resp.json()["run_id"]

    report_resp = client.get(f"/api/report/{run_id}", params={"format": "html"})
    assert report_resp.status_code == 200
    assert "text/html" in report_resp.headers["content-type"]
    assert run_id in report_resp.text


def test_report_not_found(client):
    resp = client.get("/api/report/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


def test_report_invalid_id(client):
    resp = client.get("/api/report/not-a-uuid")
    assert resp.status_code == 400


def test_history_lists_runs(client):
    batch_resp = client.post("/api/batch", json={})
    run_id = batch_resp.json()["run_id"]

    history_resp = client.get("/api/history")
    assert history_resp.status_code == 200
    items = history_resp.json()
    run_ids = [item["run_id"] for item in items]
    assert run_id in run_ids
    matching = next(item for item in items if item["run_id"] == run_id)
    assert matching["status"] == "completed"
