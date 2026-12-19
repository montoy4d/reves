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
