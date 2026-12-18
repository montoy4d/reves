import pytest
from fastapi.testclient import TestClient

from reves.app import create_app
from reves.crypto import KdfParams
from reves.vault import Vault

FAST = KdfParams(m_kib=1024, t=1, p=1)
PASSWORD = "correct horse battery"
PIN = "482915"


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def vault(tmp_path, clock):
    return Vault(tmp_path / "data", kdf=FAST, clock=clock)


@pytest.fixture
def client(vault):
    c = TestClient(create_app(7340, vault, tick_seconds=3600), base_url="http://127.0.0.1:7340")
    c.headers.update({"X-Reves": "1"})
    return c


def create(client):
    r = client.post("/api/vault/create", json={"password": PASSWORD, "pin": PIN})
    assert r.status_code == 200, r.text
    client.headers["X-Reves-CSRF"] = r.json()["csrf"]
    return r.json()
