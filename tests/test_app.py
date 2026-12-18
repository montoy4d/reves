from fastapi.testclient import TestClient

from reves.app import create_app
from reves.cli import parse_args


def client(tmp_path) -> TestClient:
    from reves.vault import Vault

    return TestClient(create_app(7340, Vault(tmp_path)), base_url="http://127.0.0.1:7340")


def test_health(tmp_path):
    r = client(tmp_path).get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_security_headers(tmp_path):
    r = client(tmp_path).get("/")
    assert r.status_code == 200
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"


def test_rejects_foreign_host_header(tmp_path):
    r = client(tmp_path).get("/api/health", headers={"Host": "attacker.example"})
    assert r.status_code == 400


def test_no_api_docs_exposed(tmp_path):
    c = client(tmp_path)
    for path in ("/docs", "/openapi.json", "/redoc"):
        assert "swagger" not in c.get(path).text.lower()
        assert '"openapi"' not in c.get(path).text


def test_port_validation():
    assert parse_args(["--port", "7341"]).port == 7341
