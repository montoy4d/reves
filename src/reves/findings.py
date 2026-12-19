"""Hallazgos del pentest (con CVSS 3.1) y evidencias cifradas ligadas a hallazgos,
reportes de bug bounty o entradas de la bitácora."""

import math
import re
import uuid
from typing import TYPE_CHECKING

from reves import db, files
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

SEVERITIES = ("critica", "alta", "media", "baja", "informativa")
STATUSES = ("abierto", "corregido", "verificado", "aceptado", "falso_positivo")
FINDING_KINDS = ("cliente", "practica")  # en práctica, solo el entorno propio
EVIDENCE_KINDS = ("cliente", "bugbounty", "practica")
TEXT_FIELDS = (
    ("title", 200, "El título"),
    ("cwe", 120, "El CWE"),
    ("asset", 300, "El activo"),
    ("description", 50000, "La descripción"),
    ("impact", 20000, "El impacto"),
    ("steps", 50000, "Los pasos"),
    ("recommendation", 20000, "La recomendación"),
    ("refs", 5000, "Las referencias"),
    ("retest_note", 5000, "La nota del re-test"),
)

# --- CVSS 3.1 (puntaje base, según la especificación de FIRST) ---------------------------
_W = {
    "AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2},
    "AC": {"L": 0.77, "H": 0.44},
    "UI": {"N": 0.85, "R": 0.62},
    "C": {"H": 0.56, "L": 0.22, "N": 0.0},
    "I": {"H": 0.56, "L": 0.22, "N": 0.0},
    "A": {"H": 0.56, "L": 0.22, "N": 0.0},
}
CVSS_RE = re.compile(
    r"^CVSS:3\.1/AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[HLN]/I:[HLN]/A:[HLN]$"
)


def _roundup(x: float) -> float:
    i = round(x * 100000)
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def cvss31(vector: str) -> float:
    if not CVSS_RE.match(vector):
        raise ProjectError("Vector CVSS 3.1 no válido.")
    m = dict(part.split(":") for part in vector.split("/")[1:])
    changed = m["S"] == "C"
    pr = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[m["PR"]]
    iss = 1 - (1 - _W["C"][m["C"]]) * (1 - _W["I"][m["I"]]) * (1 - _W["A"][m["A"]])
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    expl = 8.22 * _W["AV"][m["AV"]] * _W["AC"][m["AC"]] * pr * _W["UI"][m["UI"]]
    if impact <= 0:
        return 0.0
    total = 1.08 * (impact + expl) if changed else impact + expl
    return _roundup(min(total, 10))


def severity_of(score: float) -> str:
    if score >= 9:
        return "critica"
    if score >= 7:
        return "alta"
    if score >= 4:
        return "media"
    if score > 0:
        return "baja"
    return "informativa"


# --- hallazgos ----------------------------------------------------------------------
def _project(con, pid: str, kinds=FINDING_KINDS) -> dict:
    p = db.row(con.execute("SELECT * FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    ok = p["kind"] in kinds and (p["kind"] != "practica" or p["practice_type"] == "entorno")
    if kinds is FINDING_KINDS and not ok:
        raise ProjectError("Los hallazgos son para proyectos de cliente o de entorno propio.")
    if kinds is EVIDENCE_KINDS and (
        p["kind"] not in kinds or p["kind"] == "practica" and p["practice_type"] != "entorno"
    ):
        raise ProjectError("Las evidencias no aplican a este proyecto.")
    return p


def _clean(data: dict) -> dict:
    out = {}
    for key, limit, label in TEXT_FIELDS:
        if key in data:
            v = str(data[key] or "").strip()
            if len(v) > limit:
                raise ProjectError(f"{label} es demasiado largo.")
            out[key] = v
    if "title" in out and not out["title"]:
        raise ProjectError("El hallazgo necesita un título.")
    if "status" in data:
        if data["status"] not in STATUSES:
            raise ProjectError("Estado no válido.")
        out["status"] = data["status"]
    if "severity" in data:
        if data["severity"] not in SEVERITIES:
            raise ProjectError("Severidad no válida.")
        out["severity"] = data["severity"]
    if "cvss_vector" in data:
        vec = str(data["cvss_vector"] or "").strip()
        if vec:
            out["cvss_score"] = cvss31(vec)
            # Con CVSS, la severidad sale del puntaje (no se contradicen).
            out["severity"] = severity_of(out["cvss_score"])
        else:
            out["cvss_score"] = None
        out["cvss_vector"] = vec
    if "retest_at" in data:
        v = data["retest_at"] or None
        if v and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ProjectError("Fecha con formato inválido (AAAA-MM-DD).")
        out["retest_at"] = v
    return out


def _decorate(con, f: dict) -> dict:
    f["code"] = f"H-{f['num']:02d}"
    f["evidence"] = db.rows(
        con.execute(
            "SELECT id, file_id, name, mime, size, caption FROM evidence WHERE finding_id = ? "
            "ORDER BY created_at",
            (f["id"],),
        )
    )
    return f


ORDER = "CASE severity " + " ".join(f"WHEN '{s}' THEN {i}" for i, s in enumerate(SEVERITIES))


def list_findings(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _project(con, pid)
        items = [
            _decorate(con, f)
            for f in db.rows(
                con.execute(
                    f"SELECT * FROM findings WHERE project_id = ? "  # noqa: S608
                    f"ORDER BY {ORDER} END, coalesce(cvss_score, 0) DESC, num",
                    (pid,),
                )
            )
        ]
    by_sev = {s: 0 for s in SEVERITIES}
    by_status = {s: 0 for s in STATUSES}
    for f in items:
        by_sev[f["severity"]] += 1
        by_status[f["status"]] += 1
    return {"items": items, "stats": {"severity": by_sev, "status": by_status}}


def _get(con, pid: str, fid: str) -> dict:
    f = db.row(con.execute("SELECT * FROM findings WHERE id = ? AND project_id = ?", (fid, pid)))
    if not f:
        raise ProjectError("Hallazgo no encontrado.", 404)
    return f


def save_finding(vault: "Vault", pid: str, data: dict, fid: str | None = None) -> dict:
    fields = _clean(data)
    with vault.conn() as con:
        _project(con, pid)
        if fid:
            _get(con, pid, fid)
            if fields:
                fields["updated_at"] = now()
                sets = ", ".join(f"{k} = :{k}" for k in fields)
                con.execute(f"UPDATE findings SET {sets} WHERE id = :id", {**fields, "id": fid})  # noqa: S608
        else:
            if not fields.get("title"):
                raise ProjectError("El hallazgo necesita un título.")
            (num,) = con.execute(
                "SELECT coalesce(max(num), 0) + 1 FROM findings WHERE project_id = ?", (pid,)
            ).fetchone()
            fid = uuid.uuid4().hex
            row = {
                "id": fid,
                "project_id": pid,
                "num": num,
                "created_at": now(),
                "updated_at": now(),
                **fields,
            }
            cols = ", ".join(row)
            con.execute(
                f"INSERT INTO findings({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
                row,
            )
        return _decorate(con, _get(con, pid, fid))


def delete_finding(vault: "Vault", pid: str, fid: str) -> None:
    with vault.conn() as con:
        _project(con, pid)
        _get(con, pid, fid)
        # Las evidencias se conservan: solo dejan de estar ligadas.
        con.execute("UPDATE evidence SET finding_id = NULL WHERE finding_id = ?", (fid,))
        con.execute("DELETE FROM findings WHERE id = ?", (fid,))


# --- evidencias -----------------------------------------------------------------------
def _ev(con, pid: str, eid: str) -> dict:
    e = db.row(con.execute("SELECT * FROM evidence WHERE id = ? AND project_id = ?", (eid, pid)))
    if not e:
        raise ProjectError("Evidencia no encontrada.", 404)
    return e


def _links(con, pid: str, data: dict) -> dict:
    out = {}
    for key, table, label in (
        ("finding_id", "findings", "Hallazgo"),
        ("report_id", "bb_reports", "Reporte"),
        ("log_entry_id", "log_entries", "Entrada de bitácora"),
    ):
        if key in data:
            v = data[key] or None
            if (
                v
                and not con.execute(
                    f"SELECT 1 FROM {table} WHERE id = ? AND project_id = ?",  # noqa: S608
                    (v, pid),
                ).fetchone()
            ):
                raise ProjectError(f"{label} no encontrado.", 404)
            out[key] = v
    if "caption" in data:
        cap = str(data["caption"] or "").strip()
        if len(cap) > 1000:
            raise ProjectError("La descripción de la evidencia es demasiado larga.")
        out["caption"] = cap
    return out


def list_evidence(vault: "Vault", pid: str) -> list[dict]:
    with vault.conn() as con:
        _project(con, pid, EVIDENCE_KINDS)
        return db.rows(
            con.execute(
                "SELECT * FROM evidence WHERE project_id = ? ORDER BY created_at DESC", (pid,)
            )
        )


async def add_evidence(vault: "Vault", pid: str, name: str, stream, links: dict) -> dict:
    with vault.conn() as con:
        _project(con, pid, EVIDENCE_KINDS)
        fields = _links(con, pid, links)
    meta = await files.save_stream(vault, name, stream)
    row = {
        "id": uuid.uuid4().hex,
        "project_id": pid,
        "file_id": meta["id"],
        "name": meta["name"],
        "mime": meta["mime"],
        "size": meta["size"],
        "caption": "",
        "finding_id": None,
        "report_id": None,
        "log_entry_id": None,
        "created_at": now(),
        **fields,
    }
    with vault.conn() as con:
        cols = ", ".join(row)
        con.execute(
            f"INSERT INTO evidence({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
            row,
        )
    return row


def update_evidence(vault: "Vault", pid: str, eid: str, data: dict) -> dict:
    with vault.conn() as con:
        _project(con, pid, EVIDENCE_KINDS)
        _ev(con, pid, eid)
        fields = _links(con, pid, data)
        if fields:
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            con.execute(f"UPDATE evidence SET {sets} WHERE id = :id", {**fields, "id": eid})  # noqa: S608
        return _ev(con, pid, eid)


def delete_evidence(vault: "Vault", pid: str, eid: str) -> None:
    with vault.conn() as con:
        _project(con, pid, EVIDENCE_KINDS)
        e = _ev(con, pid, eid)
        con.execute("DELETE FROM evidence WHERE id = ?", (eid,))
        files.delete(vault, con, e["file_id"])


def evidence_file(vault: "Vault", pid: str, eid: str) -> dict:
    with vault.conn() as con:
        _project(con, pid, EVIDENCE_KINDS)
        return _ev(con, pid, eid)


def is_inline_evidence(vault: "Vault", file_id: str) -> bool:
    with vault.conn() as con:
        return bool(con.execute("SELECT 1 FROM evidence WHERE file_id = ?", (file_id,)).fetchone())
