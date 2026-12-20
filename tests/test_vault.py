import json
import os

import pytest

from reves import backups, crypto
from reves.vault import VaultError

from .conftest import PASSWORD, PIN, create


def test_create_and_status(client, vault):
    assert client.get("/api/vault/status").json()["state"] == "none"
    out = create(client)
    assert out["state"] == "unlocked"
    assert len(out["recovery_code"].split("-")) == 8
    header = json.loads((vault.dir / "vault.json").read_text())
    assert PASSWORD not in json.dumps(header)
    # La base de datos no se puede leer sin la llave.
    assert not (vault.dir / "reves.db").read_bytes().startswith(b"SQLite format 3")


def test_weak_inputs_rejected(client):
    r = client.post("/api/vault/create", json={"password": "corta", "pin": PIN})
    assert r.status_code == 400
    r = client.post("/api/vault/create", json={"password": PASSWORD, "pin": "123456"})
    assert r.status_code == 400


def test_password_unlock_and_backoff(client, vault, clock):
    create(client)
    vault.close()
    r = client.post("/api/vault/unlock", json={"password": "incorrecta-123456"})
    assert r.status_code == 401
    r = client.post("/api/vault/unlock", json={"password": PASSWORD})
    assert r.status_code == 429  # espera creciente
    clock.now += 2
    r = client.post("/api/vault/unlock", json={"password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["state"] == "unlocked"


def test_idle_lock_then_pin(client, vault, clock):
    create(client)
    clock.now += 31 * 60
    vault.tick()
    assert vault.state == "pin_locked"
    assert client.get("/api/settings").status_code == 423
    r = client.post("/api/vault/unlock-pin", json={"pin": PIN})
    assert r.status_code == 200 and r.json()["state"] == "unlocked"


def test_pin_attempts_then_master_required(client, vault):
    create(client)
    client.post("/api/vault/lock")
    for i in range(4):
        r = client.post("/api/vault/unlock-pin", json={"pin": "000111"})
        assert r.status_code == 401
        assert str(4 - i) in r.json()["detail"]
    r = client.post("/api/vault/unlock-pin", json={"pin": "000111"})
    assert vault.state == "closed"
    r = client.post("/api/vault/unlock-pin", json={"pin": PIN})
    assert r.status_code == 401  # cerrar la bóveda también borra las sesiones


def test_master_hours_limit(client, vault, clock):
    create(client)
    client.post("/api/vault/lock")
    clock.now += 12 * 3600
    vault.tick()
    assert vault.state == "closed"


def test_recovery(client, vault):
    code = create(client)["recovery_code"]
    vault.close()
    r = client.post(
        "/api/vault/recover", json={"code": code.lower(), "new_password": "nueva contraseña larga"}
    )
    assert r.status_code == 200
    vault.close()
    assert (
        client.post("/api/vault/unlock", json={"password": "nueva contraseña larga"}).status_code
        == 200
    )


def test_csrf_and_origin(client):
    create(client)
    csrf = client.headers.pop("X-Reves-CSRF")
    assert client.post("/api/vault/lock").status_code == 403
    client.headers["X-Reves-CSRF"] = csrf
    assert client.post("/api/vault/lock", headers={"X-Reves": "0"}).status_code == 403
    r = client.post("/api/vault/lock", headers={"Origin": "http://evil.example"})
    assert r.status_code == 403
    assert client.post("/api/vault/lock").status_code == 200


def test_change_password_pin_and_recovery(client, vault):
    create(client)
    assert (
        client.post(
            "/api/security/password",
            json={"current": "mala-contraseña", "new": "otra contraseña segura"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/security/password", json={"current": PASSWORD, "new": "otra contraseña segura"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/security/pin", json={"password": "otra contraseña segura", "pin": "739204"}
        ).status_code
        == 200
    )
    client.post("/api/vault/lock")
    assert client.post("/api/vault/unlock-pin", json={"pin": "739204"}).status_code == 200
    code = client.post(
        "/api/security/recovery-key", json={"password": "otra contraseña segura"}
    ).json()["recovery_code"]
    vault.close()
    assert (
        client.post(
            "/api/vault/recover", json={"code": code, "new_password": "tercera contraseña"}
        ).status_code
        == 200
    )


def test_settings_limits(client):
    create(client)
    assert client.put("/api/settings", json={"idle_minutes": 2}).status_code == 400
    r = client.put("/api/settings", json={"idle_minutes": 45, "backups_keep": 3})
    assert r.json()["idle_minutes"] == 45


def test_backups(client, vault, clock):
    create(client)
    items = client.get("/api/backups").json()["items"]
    assert len(items) == 1  # copia automática del primer desbloqueo del día
    client.put("/api/settings", json={"backups_keep": 2})
    for i in range(3):
        clock.now += 1
        backups.create_auto(vault) if i else client.post("/api/backups/now")
    assert len(backups.list_auto(vault)) <= 2
    r = client.post("/api/backups/export")
    assert r.status_code == 200
    manifest = backups.verify(r.content)
    assert set(manifest["files"]) >= {"vault.json", "reves.db"}


def test_recovery_code_roundtrip():
    code, raw = crypto.new_recovery_code()
    assert crypto.parse_recovery_code(code.replace("-", " ").lower()) == raw
    with pytest.raises(crypto.CryptoError):
        crypto.parse_recovery_code("ABCD")


def test_data_dir_permissions(client, vault):
    create(client)
    if os.name == "posix":
        assert oct(vault.dir.stat().st_mode & 0o777) == "0o700"
        assert oct((vault.dir / "vault.json").stat().st_mode & 0o777) == "0o600"


def test_wrong_errors_are_vault_errors(vault):
    with pytest.raises(VaultError):
        vault.unlock_pin("123123")


def test_new_browser_needs_password(client, vault):
    create(client)
    client.cookies.clear()
    client.headers.pop("X-Reves-CSRF")
    assert client.get("/api/vault/status").json()["state"] == "closed"
    assert (
        client.post("/api/vault/unlock", json={"password": "otra-contraseña-x"}).status_code == 401
    )
    assert client.get("/api/settings").status_code == 401


def test_security_summary(client):
    create(client)
    first = client.get("/api/security/summary").json()
    assert first["password"] and first["pin"] and first["recovery"]
    client.post("/api/security/pin", json={"password": PASSWORD, "pin": "739204"})
    assert client.get("/api/security/summary").json()["pin"] >= first["pin"]


def test_pin_requires_existing_browser_session(client, vault):
    create(client)
    client.post("/api/vault/lock")
    # Un cliente sin la cookie de sesión no puede ni probar el PIN.
    client.cookies.clear()
    r = client.post("/api/vault/unlock-pin", json={"pin": PIN})
    assert r.status_code == 401
    assert vault.state == "pin_locked"
    assert vault._pin_fails == 0  # ni siquiera cuenta como intento


def test_oversized_secrets_rejected(client):
    huge = "a" * 5000
    assert (
        client.post("/api/vault/create", json={"password": huge, "pin": PIN}).status_code == 422
    )
    assert client.post("/api/vault/unlock", json={"password": huge}).status_code == 422
    assert client.post("/api/vault/unlock-pin", json={"pin": huge}).status_code == 422
    body = {"code": huge, "new_password": PASSWORD}
    assert client.post("/api/vault/recover", json=body).status_code == 422
