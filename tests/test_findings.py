import pytest

from .conftest import create
from .test_notes_log import PNG
from .test_projects import new_project


@pytest.mark.parametrize(
    ("vector", "score"),
    [
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8),
        ("CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N", 6.5),
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", 6.1),
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", 10.0),
        ("CVSS:3.1/AV:P/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N", 1.6),
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N", 0.0),
    ],
)
def test_cvss31(vector, score):
    from reves import findings

    assert findings.cvss31(vector) == score


def test_findings_flow(client):
    create(client)
    pid = new_project(client)["id"]
    base = f"/api/projects/{pid}/findings"
    f = client.post(base, json={"title": "IDOR en facturas", "asset": "api.tuempresa.com"}).json()
    assert f["code"] == "H-01" and f["status"] == "abierto"
    f = client.patch(
        f"{base}/{f['id']}", json={"cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N"}
    ).json()
    assert f["cvss_score"] == 6.5 and f["severity"] == "media"
    assert client.patch(f"{base}/{f['id']}", json={"cvss_vector": "CVSS:3.1/x"}).status_code == 400
    g = client.post(base, json={"title": "SQLi", "severity": "critica"}).json()
    assert g["code"] == "H-02"
    d = client.get(base).json()
    assert [x["code"] for x in d["items"]] == ["H-02", "H-01"]  # ordenados por severidad
    assert d["stats"]["severity"]["critica"] == 1

    # Evidencia ligada al hallazgo; al borrar el hallazgo, la evidencia queda
    ev = client.post(
        f"/api/projects/{pid}/evidence",
        params={"name": "poc.png", "finding_id": f["id"]},
        content=PNG,
    ).json()
    assert client.get(base).json()["items"][1]["evidence"][0]["id"] == ev["id"]
    assert client.get(f"/api/files/{ev['file_id']}").status_code == 200
    client.patch(f"/api/projects/{pid}/evidence/{ev['id']}", json={"caption": "Factura ajena"})
    client.delete(f"{base}/{f['id']}")
    items = client.get(f"/api/projects/{pid}/evidence").json()["items"]
    assert items[0]["finding_id"] is None and items[0]["caption"] == "Factura ajena"
    got = client.get(f"/api/projects/{pid}/evidence/{ev['id']}/file")
    assert got.content == PNG
    # Al borrar el proyecto no quedan archivos huérfanos
    client.delete(f"/api/projects/{pid}")
    assert client.get(f"/api/files/{ev['file_id']}").status_code == 404


def test_findings_only_where_they_apply(client):
    create(client)
    lab = new_project(client, kind="practica", practice_type="laboratorio", name="Lab")
    assert client.get(f"/api/projects/{lab['id']}/findings").status_code == 400
    assert client.get(f"/api/projects/{lab['id']}/evidence").status_code == 400
    env = new_project(client, kind="practica", practice_type="entorno", name="Homelab")
    assert client.get(f"/api/projects/{env['id']}/findings").status_code == 200
    bb = new_project(client, kind="bugbounty", name="BB")
    assert client.get(f"/api/projects/{bb['id']}/findings").status_code == 400
    r = client.post(f"/api/projects/{bb['id']}/reports", json={"title": "XSS"}).json()
    ev = client.post(
        f"/api/projects/{bb['id']}/evidence",
        params={"name": "x.png", "report_id": r["id"]},
        content=PNG,
    )
    assert ev.status_code == 200 and ev.json()["report_id"] == r["id"]
