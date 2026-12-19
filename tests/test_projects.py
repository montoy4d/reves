import os
from datetime import date, timedelta

from reves import files

from .conftest import create


def new_project(client, **kw):
    data = {
        "kind": "cliente",
        "name": "Plataforma de reservas",
        "service": "Pentesting Web y API",
        **kw,
    }
    r = client.post("/api/projects", json=data)
    assert r.status_code == 200, r.text
    return r.json()


def upload(client, pid, content=b"contenido de prueba", name="carta.pdf", **q):
    params = {"name": name, **q}
    r = client.post(f"/api/projects/{pid}/documents/upload", params=params, content=content)
    assert r.status_code == 200, r.text
    return r.json()


def test_create_and_list(client):
    create(client)
    p = new_project(client)
    assert p["stage"] == "contacto"
    assert p["code"].endswith("-001")
    assert p["retest_enabled"] is True and p["retest_days"] == 30
    lab = new_project(client, kind="practica", practice_type="laboratorio", name="HTB máquina")
    assert lab["stages"] == ["reconocimiento", "explotacion", "escalada", "cierre"]
    assert lab["retest_enabled"] is False
    items = client.get("/api/projects").json()["items"]
    assert {i["name"] for i in items} == {"Plataforma de reservas", "HTB máquina"}


def test_validation(client):
    create(client)
    assert client.post("/api/projects", json={"kind": "otro", "name": "x"}).status_code == 400
    assert client.post("/api/projects", json={"kind": "cliente", "name": " "}).status_code == 400
    r = client.post(
        "/api/projects",
        json={"kind": "cliente", "name": "x", "start_date": "2027-01-10", "end_date": "2027-01-01"},
    )
    assert r.status_code == 400


def test_stage_gating(client):
    create(client)
    p = new_project(client)
    pid = p["id"]
    r = client.post(f"/api/projects/{pid}/stage", json={"stage": "ejecucion"})
    assert r.status_code == 409
    assert "firmar Autorización" in r.json()["detail"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "app.tuempresa.com", "kind": "web"})
    for kind in ("nda", "alcance", "autorizacion"):
        client.post(
            f"/api/projects/{pid}/documents",
            json={"title": kind, "kind": kind, "status": "firmado"},
        )
    r = client.post(f"/api/projects/{pid}/stage", json={"stage": "ejecucion"})
    assert r.status_code == 200 and r.json()["stage"] == "ejecucion"
    assert "ejecucion" in r.json()["stage_dates"]


def test_expired_authorization_blocks(client):
    create(client)
    pid = new_project(client)["id"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "203.0.113.10", "kind": "ip"})
    past = (date.today() - timedelta(days=1)).isoformat()
    for kind in ("nda", "alcance"):
        client.post(
            f"/api/projects/{pid}/documents",
            json={"title": kind, "kind": kind, "status": "firmado"},
        )
    client.post(
        f"/api/projects/{pid}/documents",
        json={"title": "carta", "kind": "autorizacion", "status": "firmado", "valid_until": past},
    )
    r = client.post(f"/api/projects/{pid}/stage", json={"stage": "ejecucion"})
    assert r.status_code == 409 and "venció" in r.json()["detail"]


def test_retest_optional(client):
    create(client)
    p = new_project(client, retest_enabled=False)
    assert "retest" not in p["stages"]
    client.put("/api/settings", json={"retest_default": 0, "retest_days": 15})
    p2 = new_project(client, name="Otro")
    assert p2["retest_enabled"] is False and p2["retest_days"] == 15


def test_document_file_roundtrip_and_tamper(client, vault):
    create(client)
    pid = new_project(client)["id"]
    data = os.urandom(3 * files.CHUNK + 123)
    doc = upload(client, pid, data, name="evidencia.bin", kind="anexo")
    got = client.get(f"/api/projects/{pid}/documents/{doc['id']}/file")
    assert got.status_code == 200 and got.content == data
    blob = files.blob_path(vault, doc["file_id"])
    raw = blob.read_bytes()
    assert data[:64] not in raw  # cifrado en disco
    # Alterar un byte: la descarga debe fallar
    tampered = bytearray(raw)
    tampered[50] ^= 1
    blob.write_bytes(bytes(tampered))
    r = client.get(f"/api/projects/{pid}/documents/{doc['id']}/file")
    assert r.status_code == 500
    assert "alterado" in r.json()["detail"]


def test_filename_is_cleaned(client):
    create(client)
    pid = new_project(client)["id"]
    doc = upload(client, pid, b"x", name="../../etc/passwd")
    items = client.get(f"/api/projects/{pid}/documents").json()["items"]
    assert items[0]["file_name"] == "passwd"
    assert doc["title"] == "passwd"


def test_delete_project_removes_blobs(client, vault):
    create(client)
    pid = new_project(client)["id"]
    doc = upload(client, pid)
    blob = files.blob_path(vault, doc["file_id"])
    assert blob.exists()
    assert client.delete(f"/api/projects/{pid}").status_code == 200
    assert not blob.exists()
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_scope_and_rules(client):
    create(client)
    pid = new_project(client)["id"]
    a = client.post(
        f"/api/projects/{pid}/scope",
        json={"value": "api.tuempresa.com/v1", "kind": "api", "env": "Producción"},
    ).json()
    client.post(
        f"/api/projects/{pid}/scope",
        json={"value": "pagos.tuempresa.com", "kind": "web", "in_scope": False},
    )
    client.put(
        f"/api/projects/{pid}/scope/{a['id']}",
        json={"value": "api.tuempresa.com/v2", "kind": "api"},
    )
    rules = [
        {"kind": "condicion", "label": "Tipo de prueba", "value": "Caja gris"},
        {"kind": "prohibido", "value": "Denegación de servicio"},
        {"kind": "prohibido", "value": ""},
    ]
    assert len(client.put(f"/api/projects/{pid}/rules", json={"rules": rules}).json()["rules"]) == 2
    sc = client.get(f"/api/projects/{pid}/scope").json()
    assert [i["value"] for i in sc["items"]] == ["api.tuempresa.com/v2", "pagos.tuempresa.com"]
    assert client.get(f"/api/projects/{pid}").json()["targets"] == ["api.tuempresa.com/v2"]


def test_upcoming(client):
    create(client)
    soon = (date.today() + timedelta(days=5)).isoformat()
    report = (date.today() + timedelta(days=10)).isoformat()
    p = new_project(client, end_date=soon, report_date=report, retest_days=20)
    up = client.get("/api/projects").json()["upcoming"]
    kinds = {u["kind"] for u in up}
    assert {"fin", "informe", "retest"} <= kinds
    assert up[0]["days"] == 5
    assert all(u["project_id"] == p["id"] for u in up)


def test_requires_session(client):
    create(client)
    client.cookies.clear()
    assert client.get("/api/projects").status_code == 401


def test_migration_makes_backup_first(client, vault):
    from reves import db as rdb

    from .conftest import PASSWORD

    create(client)
    key = bytes(vault._dek)
    vault.close()
    con = rdb.open_db(vault.db_path, key)
    for t in (
        "finding_templates",
        "commands",
        "report_templates",
        "report_cfg",
        "evidence",
        "findings",
        "challenge_files",
        "challenges",
        "flags",
        "note_assets",
        "notes",
        "log_entries",
        "log_sessions",
        "log_ips",
        "bb_reports",
        "catalog",
        "documents",
        "files",
        "scope_rules",
        "scope_items",
        "stage_events",
        "projects",
    ):
        con.execute(f"DROP TABLE {t}")
    con.execute("PRAGMA user_version = 1")
    con.close()
    assert client.post("/api/vault/unlock", json={"password": PASSWORD}).status_code == 200
    names = [p.name for p in (vault.dir / "backups").iterdir()]
    assert any(n.startswith("antes-de-v2") for n in names)
    client.headers["X-Reves-CSRF"] = client.get("/api/vault/status").json()["csrf"]
    assert client.get("/api/projects").status_code == 200


def test_catalog_drives_rules(client):
    create(client)
    cat = client.get("/api/catalog").json()
    fixed = [x for x in cat["service"] if x["builtin"]]
    assert len(fixed) == 8 and all(x["name"].startswith("Pentesting") for x in fixed)
    # Los de fábrica no se renombran ni se borran
    web = next(x for x in fixed if x["grp"] == "web")
    assert (
        client.patch(f"/api/catalog/service/{web['id']}", json={"name": "X"}).json()["name"]
        == "Pentesting web"
    )
    assert client.delete(f"/api/catalog/service/{web['id']}").status_code == 409
    assert client.delete("/api/catalog/asset_type/web").status_code == 409
    assert {d["id"] for d in cat["doc_type"]} >= {"nda", "autorizacion"}
    # Un pentester que no usa NDA lo deja de exigir
    client.patch("/api/catalog/doc_type/nda", json={"required": False})
    t = client.post(
        "/api/catalog/doc_type", json={"name": "Contrato marco", "grp": "legal", "required": True}
    ).json()
    pid = new_project(client)["id"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "app.tuempresa.com", "kind": "web"})
    for kind in ("alcance", "autorizacion"):
        client.post(
            f"/api/projects/{pid}/documents",
            json={"title": kind, "kind": kind, "status": "firmado"},
        )
    r = client.post(f"/api/projects/{pid}/stage", json={"stage": "ejecucion"})
    assert (
        r.status_code == 409
        and "Contrato marco" in r.json()["detail"]
        and "NDA" not in r.json()["detail"]
    )
    client.post(
        f"/api/projects/{pid}/documents", json={"title": "c", "kind": t["id"], "status": "firmado"}
    )
    assert client.post(f"/api/projects/{pid}/stage", json={"stage": "ejecucion"}).status_code == 200


def test_catalog_crud_and_usage(client):
    create(client)
    s = client.post("/api/catalog/service", json={"name": "Red Team"}).json()
    assert client.post("/api/catalog/service", json={"name": "red team"}).status_code == 409
    assert (
        client.patch(f"/api/catalog/service/{s['id']}", json={"name": "Red Team externo"}).json()[
            "name"
        ]
        == "Red Team externo"
    )
    a = client.post("/api/catalog/asset_type", json={"name": "Wi-Fi", "color": "#ff8a3d"}).json()
    assert (
        client.post("/api/catalog/asset_type", json={"name": "x", "color": "red"}).status_code
        == 400
    )
    pid = new_project(client)["id"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "SSID corp", "kind": a["id"]})
    r = client.delete(f"/api/catalog/asset_type/{a['id']}")
    assert r.status_code == 409 and "en uso" in r.json()["detail"].lower()
    assert (
        client.post(
            f"/api/projects/{pid}/scope", json={"value": "x", "kind": "inexistente"}
        ).status_code
        == 400
    )
    assert client.delete(f"/api/catalog/service/{s['id']}").status_code == 200
    assert client.get("/api/catalog/nope").status_code in (404, 405)


def test_catalog_usage_and_rename_propagates(client):
    create(client)
    s = client.post("/api/catalog/service", json={"name": "Red Team"}).json()
    pid = new_project(client, service="Red Team")["id"]
    client.post(
        f"/api/projects/{pid}/scope",
        json={"value": "x.tuapp.com", "kind": "web", "env": "Producción"},
    )
    cat = client.get("/api/catalog").json()
    assert next(i for i in cat["service"] if i["id"] == s["id"])["uses"] == 1
    assert next(i for i in cat["asset_type"] if i["id"] == "web")["uses"] == 1
    client.patch(f"/api/catalog/service/{s['id']}", json={"name": "Red Team externo"})
    assert client.get(f"/api/projects/{pid}").json()["service"] == "Red Team externo"
    env = client.post("/api/catalog/env", json={"name": "Preprod", "icon": "layers"}).json()
    client.post(f"/api/projects/{pid}/scope", json={"value": "y.tuapp.com", "env": "Preprod"})
    client.patch(f"/api/catalog/env/{env['id']}", json={"name": "Staging"})
    envs = [i["env"] for i in client.get(f"/api/projects/{pid}/scope").json()["items"]]
    assert "Staging" in envs
    assert client.post("/api/catalog/env", json={"name": "Z", "icon": "<svg>"}).status_code == 400


def test_natural_person_client(client):
    create(client)
    p = new_project(
        client, client_type="persona", contact_name="Ana Torres", location="Ciudad, País"
    )
    assert p["client_type"] == "persona" and p["location"] == "Ciudad, País"
    assert new_project(client, name="x")["client_type"] == "empresa"
    assert (
        client.post(
            "/api/projects", json={"kind": "cliente", "name": "y", "client_type": "otro"}
        ).status_code
        == 400
    )


def test_flows_are_distinct(client):
    create(client)
    bb = new_project(
        client, kind="bugbounty", name="Programa", platform="HackerOne", program_type="bbp"
    )
    assert bb["stages"] == ["reconocimiento", "pruebas", "reportes", "cierre"]
    assert bb["blockers"] == [] and bb["bounty"]["total"] == 0
    ctf = new_project(client, kind="practica", practice_type="ctf", name="picoCTF", team="0xRojo")
    assert ctf["stages"][1] == "competencia" and ctf["team"] == "0xRojo"
    env = new_project(client, kind="practica", practice_type="entorno", name="Homelab")
    assert env["stages"][2] == "remediacion"
    assert client.post("/api/projects", json={"kind": "practica", "name": "x"}).status_code == 400
    assert (
        client.post(
            "/api/projects", json={"kind": "bugbounty", "name": "x", "program_type": "zzz"}
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/projects", json={"kind": "bugbounty", "name": "x", "program_url": "ftp://x"}
        ).status_code
        == 400
    )
    # Un bug bounty no exige documentos para avanzar
    assert (
        client.post(f"/api/projects/{bb['id']}/stage", json={"stage": "pruebas"}).status_code == 200
    )


def test_bounty_reports_and_stats(client):
    create(client)
    pid = new_project(client, kind="bugbounty", name="Programa")["id"]
    base = f"/api/projects/{pid}/reports"
    a = client.post(
        base,
        json={
            "title": "IDOR en facturas",
            "severity": "alta",
            "status": "triaged",
            "bounty": 750,
            "currency": "usd",
        },
    ).json()
    assert a["currency"] == "USD"
    client.post(
        base, json={"title": "XSS reflejado", "status": "duplicado", "duplicate_of": "#1234"}
    )
    client.post(base, json={"title": "Fuga de versión", "status": "informativo"})
    client.post(base, json={"title": "SSRF", "status": "enviado"})
    client.post(base, json={"title": "Borrador", "status": "borrador"})
    client.patch(f"{base}/{a['id']}", json={"paid": True, "paid_at": "2026-12-01"})
    st = client.get(f"/api/projects/{pid}").json()["bounty"]
    assert st["total"] == 4 and st["drafts"] == 1 and st["valid"] == 1 and st["duplicates"] == 1
    assert st["pending"] == 1 and st["acceptance"] == 33 and st["earned"] == {"USD": 750.0}
    assert client.post(base, json={"title": "x", "status": "pagado"}).status_code == 400
    assert client.post(base, json={"title": "x", "bounty": -1}).status_code == 400
    other = new_project(client, name="Cliente")["id"]
    assert client.get(f"/api/projects/{other}/reports").status_code == 400
    assert client.delete(f"{base}/{a['id']}").status_code == 200


def test_old_kinds_migrate_to_practice(client, vault):
    from reves import db as rdb

    from .conftest import PASSWORD

    create(client)
    pid = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")["id"]
    client.post(f"/api/projects/{pid}/stage", json={"stage": "explotacion"})
    key = bytes(vault._dek)
    vault.close()
    con = rdb.open_db(vault.db_path, key)
    # Volver al esquema 4: tipo antiguo y etapa antigua
    con.execute("UPDATE projects SET kind = 'laboratorio', practice_type = '', stage = 'ejecucion'")
    con.execute("UPDATE stage_events SET stage = 'ejecucion' WHERE stage = 'explotacion'")
    for t in (
        "finding_templates",
        "commands",
        "report_templates",
        "report_cfg",
        "evidence",
        "findings",
        "challenge_files",
        "challenges",
        "flags",
        "note_assets",
        "notes",
        "log_entries",
        "log_sessions",
        "log_ips",
        "bb_reports",
    ):
        con.execute(f"DROP TABLE {t}")
    con.execute("DELETE FROM catalog WHERE kind IN ('platform', 'service', 'ctf_category')")
    con.execute("ALTER TABLE catalog DROP COLUMN icon")
    con.execute("ALTER TABLE catalog DROP COLUMN builtin")
    con.execute("ALTER TABLE projects DROP COLUMN extra")
    for col in (
        "practice_type",
        "platform",
        "program_url",
        "program_type",
        "program_private",
        "difficulty",
        "os_name",
        "flag_user",
        "flag_root",
        "team",
        "ranking",
    ):
        con.execute(f"ALTER TABLE projects DROP COLUMN {col}")
    con.execute("PRAGMA user_version = 4")
    con.close()
    assert client.post("/api/vault/unlock", json={"password": PASSWORD}).status_code == 200
    client.headers["X-Reves-CSRF"] = client.get("/api/vault/status").json()["csrf"]
    p = client.get(f"/api/projects/{pid}").json()
    assert (
        p["kind"] == "practica"
        and p["practice_type"] == "laboratorio"
        and p["stage"] == "explotacion"
    )
    assert "explotacion" in p["stage_dates"]
    assert any(i["name"] == "Hack The Box" for i in client.get("/api/catalog").json()["platform"])
