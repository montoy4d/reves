from .conftest import create
from .test_notes_log import PNG
from .test_projects import new_project


def test_brand_and_logo(client):
    create(client)
    b = client.put(
        "/api/brand", json={"name": "Ana Pérez", "company": "Tu Marca", "color": "#123abc"}
    )
    assert b.json()["name"] == "Ana Pérez" and b.json()["color"] == "#123abc"
    assert client.put("/api/brand", json={"color": "rojo"}).status_code == 400
    assert client.put("/api/brand", json={"email": "x"}).status_code == 400
    lg = client.post("/api/brand/logo", params={"name": "logo.png"}, content=PNG).json()
    assert lg["logo"] and client.get(f"/api/files/{lg['logo']}").status_code == 200
    assert (
        client.post("/api/brand/logo", params={"name": "a.png"}, content=b"no").status_code == 400
    )
    old = lg["logo"]
    client.delete("/api/brand/logo")
    assert client.get(f"/api/files/{old}").status_code == 404


def test_report_cfg_and_data(client):
    create(client)
    pid = new_project(client)["id"]
    cfg = client.get(f"/api/projects/{pid}/report").json()
    assert cfg["lang"] == "es" and "hallazgos" in cfg["sections"]
    cfg = client.put(
        f"/api/projects/{pid}/report",
        json={
            "lang": "en",
            "kind": "retest",
            "version": "1.1",
            "sections": ["hallazgos", "resumen"],
        },
    ).json()
    assert cfg["sections"] == ["resumen", "hallazgos"] and cfg["kind"] == "retest"
    assert client.put(f"/api/projects/{pid}/report", json={"sections": ["x"]}).status_code == 400
    client.post(f"/api/projects/{pid}/scope", json={"value": "app.tuempresa.com", "kind": "web"})
    f = client.post(f"/api/projects/{pid}/findings", json={"title": "XSS"}).json()
    client.post(
        f"/api/projects/{pid}/evidence",
        params={"name": "a.png", "finding_id": f["id"]},
        content=PNG,
    )
    d = client.get(f"/api/projects/{pid}/report/data").json()
    assert d["scope"][0]["type"] == "Web" and d["findings"][0]["evidence"]
    assert d["cfg"]["version"] == "1.1" and "brand" in d
    lab = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")
    assert client.get(f"/api/projects/{lab['id']}/report").status_code == 400


def test_library_and_commands(client):
    create(client)
    items = client.get("/api/library/findings").json()["items"]
    assert len(items) >= 10 and items[0]["severity"] == "critica"
    idor = next(i for i in items if "IDOR" in i["title"])
    assert idor["cvss_score"] == 7.1
    pid = new_project(client)["id"]
    f = client.post(
        f"/api/projects/{pid}/findings/from-library",
        json={"template_id": idor["id"], "asset": "api.tuempresa.com"},
    ).json()
    assert f["code"] == "H-01" and f["asset"] == "api.tuempresa.com" and f["cvss_score"] == 7.1
    client.patch(f"/api/projects/{pid}/findings/{f['id']}", json={"title": "IDOR en facturas"})
    t = client.post(f"/api/projects/{pid}/findings/{f['id']}/to-library").json()
    assert t["title"] == "IDOR en facturas"
    cmds = client.get("/api/library/commands").json()
    assert cmds["items"] and "objetivo" in cmds["vars"]
    bad = client.post("/api/library/commands", json={"name": "x", "command": "nmap {host}"})
    assert bad.status_code == 400
    ok = client.post(
        "/api/library/commands", json={"name": "Ping", "command": "ping -c 1 {objetivo}"}
    )
    assert ok.status_code == 200


def test_word_export_default_and_custom(client):
    import io

    from docx import Document

    create(client)
    pid = new_project(client)["id"]
    client.post(f"/api/projects/{pid}/scope", json={"value": "app.tuempresa.com", "kind": "web"})
    f = client.post(
        f"/api/projects/{pid}/findings",
        json={
            "title": "SQLi",
            "description": "Texto con **negrita** y `código`.\n\n```bash\nsqlmap -u x\n```",
        },
    ).json()
    client.post(
        f"/api/projects/{pid}/evidence",
        params={"name": "a.png", "finding_id": f["id"]},
        content=PNG,
    )
    r = client.get(f"/api/projects/{pid}/report/docx")
    assert r.status_code == 200
    text = "\n".join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
    assert "SQLi" in text and "Resumen ejecutivo" in text

    sample = client.get("/api/report-templates/sample").content
    t = client.post("/api/report-templates", params={"name": "mia.docx"}, content=sample).json()
    out = client.get(f"/api/projects/{pid}/report/docx", params={"template": t["id"]})
    assert out.status_code == 200, out.text
    body = "\n".join(p.text for p in Document(io.BytesIO(out.content)).paragraphs)
    assert "H-01 · SQLi" in body and "{{" not in body
    assert (
        client.post("/api/report-templates", params={"name": "x.docx"}, content=b"no").status_code
        == 400
    )


def test_custom_template_is_sandboxed(client):
    import io

    from docx import Document

    create(client)
    pid = new_project(client)["id"]
    doc = Document()
    doc.add_paragraph("{{ ''.__class__.__mro__[1].__subclasses__() }}")
    buf = io.BytesIO()
    doc.save(buf)
    t = client.post(
        "/api/report-templates", params={"name": "mala.docx"}, content=buf.getvalue()
    ).json()
    r = client.get(f"/api/projects/{pid}/report/docx", params={"template": t["id"]})
    assert r.status_code == 400


def test_to_library_updates_same_title(client):
    create(client)
    pid = new_project(client)["id"]
    f = client.post(f"/api/projects/{pid}/findings", json={"title": "Fuga en logs"}).json()
    a = client.post(f"/api/projects/{pid}/findings/{f['id']}/to-library").json()
    client.patch(f"/api/projects/{pid}/findings/{f['id']}", json={"impact": "Nuevo"})
    b = client.post(f"/api/projects/{pid}/findings/{f['id']}/to-library").json()
    assert a["id"] == b["id"] and b["updated"] and b["impact"] == "Nuevo"


def test_library_seeds_in_english(client):
    create(client)
    items = client.get("/api/library/findings", params={"lang": "en"}).json()["items"]
    assert any(i["title"] == "SQL injection" for i in items)
    cmds = client.get("/api/library/commands").json()["items"]
    assert cmds[0]["name"] == "Full TCP port scan"


def test_tour_seen_per_vault(client):
    create(client)
    assert client.get("/api/tour").json() == {"seen": False}
    client.post("/api/tour/seen")
    assert client.get("/api/tour").json() == {"seen": True}


def test_template_zip_bomb_is_rejected(client, monkeypatch):
    import io
    import zipfile

    from reves import wordexport

    create(client)
    monkeypatch.setattr(wordexport, "MAX_UNPACKED", 1024 * 1024)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", b"\0" * (4 * 1024 * 1024))  # comprime a unos KB
    assert len(buf.getvalue()) < 100 * 1024
    r = client.post("/api/report-templates", params={"name": "bomba.docx"}, content=buf.getvalue())
    assert r.status_code == 400
    assert client.get("/api/report-templates").json()["items"] == []
