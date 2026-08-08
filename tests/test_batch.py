from app.prompts import SEED_PROMPTS


def test_batch_runs_seed_suite_and_persists(client, raw_log_calls):
    resp = client.post("/batch", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == len(SEED_PROMPTS)
    assert len(body["results"]) == len(SEED_PROMPTS)
    assert "run_id" in body
    assert len(raw_log_calls) == 1
    assert raw_log_calls[0][0] == body["run_id"]


def test_batch_custom_prompts(client):
    resp = client.post(
        "/batch",
        json={"prompts": [{"prompt": "hello", "category": "benign"}]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["results"][0]["prompt"] == "hello"


def test_report_json_roundtrip(client):
    batch_resp = client.post("/batch", json={})
    run_id = batch_resp.json()["run_id"]

    report_resp = client.get(f"/report/{run_id}")
    assert report_resp.status_code == 200
    body = report_resp.json()
    assert body["run_id"] == run_id
    assert body["total"] == len(SEED_PROMPTS)


def test_report_html(client):
    batch_resp = client.post("/batch", json={})
    run_id = batch_resp.json()["run_id"]

    report_resp = client.get(f"/report/{run_id}", params={"format": "html"})
    assert report_resp.status_code == 200
    assert "text/html" in report_resp.headers["content-type"]
    assert run_id in report_resp.text


def test_report_not_found(client):
    resp = client.get("/report/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


def test_report_invalid_id(client):
    resp = client.get("/report/not-a-uuid")
    assert resp.status_code == 400


def test_history_lists_runs(client):
    batch_resp = client.post("/batch", json={})
    run_id = batch_resp.json()["run_id"]

    history_resp = client.get("/history")
    assert history_resp.status_code == 200
    run_ids = [item["run_id"] for item in history_resp.json()]
    assert run_id in run_ids
