import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import mount_frontend


@pytest.fixture
def spa(tmp_path):
    (tmp_path / "secret.txt").write_text("SECRET")
    # Shares the "dist" prefix, so a plain startswith() check would let it through.
    (tmp_path / "dist-private").mkdir()
    (tmp_path / "dist-private" / "secret.txt").write_text("SECRET")

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("INDEX")
    (dist / "assets" / "app.js").write_text("ASSET")

    app = FastAPI()
    mount_frontend(app, str(dist))
    return TestClient(app), tmp_path


def test_serves_real_assets(spa):
    client, _ = spa
    assert client.get("/assets/app.js").text == "ASSET"


@pytest.mark.parametrize("path", ["/", "/runs/abc", "/assets", "/missing.js"])
def test_client_routes_fall_back_to_index(spa, path):
    client, _ = spa
    resp = client.get(path)
    assert resp.status_code == 200
    assert resp.text == "INDEX"


@pytest.mark.parametrize(
    "path",
    [
        "/..%2Fsecret.txt",
        "/%2e%2e/secret.txt",
        "/assets/..%2F..%2Fsecret.txt",
        "/..%2Fdist-private%2Fsecret.txt",
    ],
)
def test_relative_traversal_is_blocked(spa, path):
    client, _ = spa
    assert client.get(path).text == "INDEX"


def test_absolute_path_is_blocked(spa):
    client, root = spa
    encoded = str(root / "secret.txt").replace("/", "%2F")
    assert client.get(f"/{encoded}").text == "INDEX"


@pytest.mark.parametrize("path", ["/%00", "/" + "a" * 5000])
def test_malformed_paths_do_not_error(spa, path):
    client, _ = spa
    resp = client.get(path)
    assert resp.status_code == 200
    assert resp.text == "INDEX"
