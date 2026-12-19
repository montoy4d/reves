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
