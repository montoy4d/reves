import io
import zipfile

from .conftest import create
from .test_projects import new_project

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)


def test_general_and_project_notes(client):
    create(client)
    g = client.post(
        "/api/notes", json={"title": "Cheatsheet nmap", "body": "`nmap -sC -sV`"}
    ).json()
    pid = new_project(client)["id"]
    n = client.post(f"/api/projects/{pid}/notes", json={"title": "Enumeración"}).json()
    assert [x["id"] for x in client.get("/api/notes").json()["items"]] == [g["id"]]
    assert [x["id"] for x in client.get(f"/api/projects/{pid}/notes").json()["items"]] == [n["id"]]
    client.patch(f"/api/notes/{n['id']}", json={"body": "## Puertos\n- 22\n- 443", "pinned": True})
    got = client.get(f"/api/notes/{n['id']}").json()
    assert got["pinned"] is True and "443" in got["body"]
    assert client.post("/api/notes", json={"title": ""}).json()["title"] == "Sin título"


def test_writeup_is_unique(client):
    create(client)
    pid = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")["id"]
    a = client.post(f"/api/projects/{pid}/notes?kind=writeup", json={"title": "Write-up"}).json()
    b = client.post(f"/api/projects/{pid}/notes?kind=writeup", json={"title": "Otro"}).json()
    assert a["id"] == b["id"]


def test_note_images_and_export(client):
    create(client)
    n = client.post("/api/notes", json={"title": "Con captura"}).json()
    r = client.post(f"/api/notes/{n['id']}/assets", params={"name": "shot.png"}, content=PNG)
    assert r.status_code == 200, r.text
    url = r.json()["url"]
    img = client.get(url)
    assert (
        img.status_code == 200 and img.headers["content-type"] == "image/png" and img.content == PNG
    )
    assert "sandbox" in img.headers["content-security-policy"]
    bad = client.post(
        f"/api/notes/{n['id']}/assets", params={"name": "x.svg"}, content=b"<svg onload=alert(1)>"
    )
    assert bad.status_code == 400
    client.patch(f"/api/notes/{n['id']}", json={"body": f"Mira:\n\n![c]({url})"})
    z = client.get(f"/api/notes/{n['id']}/export")
    with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
        md = zf.read("nota.md").decode()
        assert "imagenes/01-shot.png" in md and "/api/files/" not in md
        assert zf.read("imagenes/01-shot.png") == PNG
    client.delete(f"/api/notes/{n['id']}")
    assert client.get(url).status_code == 404


def test_logbook_flow_and_scope(client):
    create(client)
    pid = new_project(client)["id"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "app.tuempresa.com", "kind": "web"})
    client.post(f"/api/projects/{pid}/scope", json={"value": "203.0.113.0/24", "kind": "rango"})
    client.post(
        f"/api/projects/{pid}/scope", json={"value": "*.dev.tuempresa.com", "kind": "dominio"}
    )
    client.post(
        f"/api/projects/{pid}/scope",
        json={"value": "pagos.tuempresa.com", "kind": "web", "in_scope": False},
    )
    base = f"/api/projects/{pid}/log"
    chk = lambda t: client.get(f"{base}/check", params={"target": t}).json()["state"]  # noqa: E731
    assert chk("https://app.tuempresa.com/login") == "in"
    assert chk("203.0.113.77:8443") == "in"
    assert chk("x.dev.tuempresa.com") == "in"
    assert chk("pagos.tuempresa.com") == "out"
    assert chk("google.com") == "unknown"
    assert (
        client.post(f"{base}/ips", json={"ip": "198.51.100.24", "label": "VPS"}).status_code == 200
    )
    assert client.post(f"{base}/ips", json={"ip": "nope"}).status_code == 400
    s = client.post(f"{base}/session/start").json()
    e = client.post(
        base,
        json={
            "source_ip": "198.51.100.24",
            "target": "app.tuempresa.com",
            "tool": "nmap",
            "activity": "Escaneo de puertos",
        },
    ).json()
    assert e["session_id"] == s["id"] and e["scope_state"] == "in"
    out = client.post(
        base, json={"target": "pagos.tuempresa.com", "activity": "Prueba", "tool": "=cmd"}
    ).json()
    assert out["scope_state"] == "out"
    client.post(f"{base}/session/end")
    data = client.get(base).json()
    assert (
        len(data["items"]) == 2 and data["open_session"] is None and data["sessions"][0]["ended_at"]
    )
    ed = client.patch(f"{base}/{e['id']}", json={"result": "22, 443 abiertos"}).json()
    assert ed["edited"] is True
    csv = client.get(f"{base}/export.csv").text
    assert "FUERA" in csv and "'=cmd" in csv
    lab = new_project(client, kind="practica", practice_type="ctf", name="CTF")["id"]
    assert client.get(f"/api/projects/{lab}/log").status_code == 400


def test_windows_text_mode_blobs_are_repaired(client, vault):
    """Versiones anteriores escribían en modo texto en Windows: \\n pasaba a \\r\\n."""
    from reves import backups, db, files

    create(client)
    n = client.post("/api/notes", json={"title": "x"}).json()
    # Un PNG cuyo cifrado contenga saltos de línea es casi seguro con suficientes bytes.
    data = PNG + bytes(range(256)) * 64
    fid = client.post(
        f"/api/notes/{n['id']}/assets", params={"name": "a.png"}, content=data
    ).json()["id"]
    path = files.blob_path(vault, fid)
    good = path.read_bytes()
    assert b"\n" in good
    path.write_bytes(good.replace(b"\n", b"\r\n"))
    assert client.get(f"/api/files/{fid}").status_code == 500
    with vault.conn() as con:
        db.set_setting(con, "repair_crlf", "0")
    backups.repair_once(vault)
    assert path.read_bytes() == good
    r = client.get(f"/api/files/{fid}")
    assert r.status_code == 200 and r.content == data


def test_image_type_comes_from_content(client):
    create(client)
    n = client.post("/api/notes", json={"title": "x"}).json()
    # Extensión de imagen pero contenido de texto: no se acepta como imagen
    r = client.post(f"/api/notes/{n['id']}/assets", params={"name": "a.png"}, content=b"hola")
    assert r.status_code == 400
    # Contenido PNG con nombre sin extensión: sí
    r = client.post(f"/api/notes/{n['id']}/assets", params={"name": "captura"}, content=PNG)
    assert r.status_code == 200 and r.json()["mime"] == "image/png"


def test_lab_flags_and_ctf_challenges(client):
    from .test_projects import new_project

    create(client)
    lab = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")
    assert lab["end_date"] is None
    f = client.post(
        f"/api/projects/{lab['id']}/flags", json={"name": "user", "value": "HTB{x}"}
    ).json()
    client.patch(f"/api/projects/{lab['id']}/flags/{f['id']}", json={"description": "por SSH"})
    items = client.get(f"/api/projects/{lab['id']}/flags").json()["items"]
    assert items[0]["description"] == "por SSH"
    # Al completar el lab, la fecha de fin es la de hoy; al reabrirlo se borra
    done = client.post(f"/api/projects/{lab['id']}/stage", json={"stage": "cierre"}).json()
    assert done["end_date"]
    back = client.post(f"/api/projects/{lab['id']}/stage", json={"stage": "escalada"}).json()
    assert back["end_date"] is None
    # Los retos solo existen en CTF
    assert client.get(f"/api/projects/{lab['id']}/challenges").status_code == 400

    ctf = new_project(client, kind="practica", practice_type="ctf", name="CTF")
    base = f"/api/projects/{ctf['id']}/challenges"
    c = client.post(base, json={"name": "Login", "category": "web", "points": 100}).json()
    assert c["status"] == "pendiente"
    c = client.patch(f"{base}/{c['id']}", json={"flag": "flag{ok}"}).json()
    assert c["status"] == "resuelto" and c["solved_at"]
    assert client.post(base, json={"name": "x", "category": "nope"}).status_code == 400
    up = client.post(f"{base}/{c['id']}/files", params={"name": "dump.pcap"}, content=b"abc")
    assert up.status_code == 200
    client.post(f"{base}/{c['id']}/paths", json={"path": "C:\\\\ctf\\\\reto\\\\bin.elf"})
    d = client.get(base).json()
    assert d["stats"] == {"total": 1, "solved": 1, "points": 100, "points_total": 100}
    names = [x["name"] for x in d["items"][0]["files"]]
    assert names == ["dump.pcap", "bin.elf"]
    got = client.get(f"{base}/{c['id']}/files/{up.json()['id']}")
    assert got.content == b"abc"
    cat = client.get("/api/catalog").json()["ctf_category"]
    assert next(x for x in cat if x["id"] == "web")["uses"] == 1
    assert client.delete(f"{base}/{c['id']}").status_code == 200


def test_service_profile_and_extra(client):
    from .test_projects import new_project

    create(client)
    p = new_project(client, service="Pentesting móvil", extra={"app_platform": "Android", "x": 1})
    assert p["profile"] == "movil" and p["extra"] == {"app_platform": "Android"}
    n = client.post("/api/notes", json={"title": "c"}).json()
    assert client.patch(f"/api/notes/{n['id']}", json={"color": "verde"}).json()["color"] == "verde"
    assert client.patch(f"/api/notes/{n['id']}", json={"color": "#fff"}).status_code == 400


def test_writeups_per_challenge_and_combined(client):
    from .test_projects import new_project

    create(client)
    lab = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")
    w1 = client.post(f"/api/projects/{lab['id']}/notes?kind=writeup", json={"title": "W"}).json()
    w2 = client.post(f"/api/projects/{lab['id']}/notes?kind=writeup", json={"title": "X"}).json()
    assert w1["id"] == w2["id"]  # uno solo por proyecto

    ctf = new_project(client, kind="practica", practice_type="ctf", name="Evento")
    base = f"/api/projects/{ctf['id']}"
    c = client.post(f"{base}/challenges", json={"name": "Login", "category": "web"}).json()
    ev = client.post(
        f"{base}/notes?kind=writeup", json={"title": "General", "body": "# Resumen\nok"}
    )
    ch = client.post(
        f"{base}/notes?kind=writeup",
        json={"title": "Login", "body": "# Solución\nsqli", "challenge_id": c["id"]},
    ).json()
    assert ev.status_code == 200 and ch["challenge_id"] == c["id"]
    bad = client.post(f"{base}/notes?kind=writeup", json={"challenge_id": "nope"})
    assert bad.status_code == 404
    doc = client.get(f"{base}/writeups/document").json()
    md = doc["markdown"]
    assert md.index("## Resumen") < md.index("## Login · Web") and "### Solución" in md
    z = zipfile.ZipFile(io.BytesIO(client.get(f"{base}/writeups/export").content))
    assert "writeup.md" in z.namelist()
    items = client.get(f"{base}/notes?kind=writeup").json()["items"]
    assert len(items) == 2
    # Al borrar el reto se borra su write-up
    client.delete(f"{base}/challenges/{c['id']}")
    assert len(client.get(f"{base}/notes?kind=writeup").json()["items"]) == 1


def test_bounty_report_body(client):
    from .test_projects import new_project

    create(client)
    bb = new_project(client, kind="bugbounty", name="Programa")
    r = client.post(
        f"/api/projects/{bb['id']}/reports", json={"title": "IDOR", "body": "## Pasos\n1. x"}
    ).json()
    assert r["body"].startswith("## Pasos")
