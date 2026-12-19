"""Reportes de bug bounty: lo enviado a cada programa, su estado y su recompensa."""

import re
import uuid
from typing import TYPE_CHECKING

from reves import db
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

# Estados comunes a HackerOne, Bugcrowd, Intigriti y similares.
STATUSES = (
    "borrador",
    "enviado",
    "mas_info",
    "triaged",
    "aceptado",
    "resuelto",
    "duplicado",
    "informativo",
    "no_aplica",
    "fuera_alcance",
)
VALID = ("triaged", "aceptado", "resuelto")
PENDING = ("enviado", "mas_info")
REJECTED = ("informativo", "no_aplica", "fuera_alcance")
SEVERITIES = ("critica", "alta", "media", "baja", "informativa")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


def _text(v, field: str, limit: int) -> str:
    v = str(v or "").strip()
    if len(v) > limit:
        raise ProjectError(f"{field} es demasiado largo.")
    return v


def _clean(data: dict) -> dict:
    out = {}
    for key, limit, label in (
        ("title", 200, "El título"),
        ("asset", 300, "El activo"),
        ("weakness", 120, "La debilidad"),
        ("cvss", 120, "El CVSS"),
        ("report_ref", 80, "El ID del reporte"),
        ("duplicate_of", 120, "La referencia del duplicado"),
        ("notes", 5000, "La nota"),
        ("body", 100000, "El reporte"),
    ):
        if key in data:
            out[key] = _text(data[key], label, limit)
    if "title" in out and not out["title"]:
        raise ProjectError("El reporte necesita un título.")
    if "report_url" in data:
        url = _text(data["report_url"], "El enlace", 500)
        if url and not re.match(r"^https?://", url):
            raise ProjectError("El enlace del reporte debe empezar con http:// o https://.")
        out["report_url"] = url
    if "status" in data:
        if data["status"] not in STATUSES:
            raise ProjectError("Estado de reporte no válido.")
        out["status"] = data["status"]
    if "severity" in data:
        if data["severity"] not in SEVERITIES:
            raise ProjectError("Severidad no válida.")
        out["severity"] = data["severity"]
    for key in ("submitted_at", "paid_at"):
        if key in data:
            v = data[key] or None
            if v and not DATE_RE.match(v):
                raise ProjectError("Fecha con formato inválido (AAAA-MM-DD).")
            out[key] = v
    if out.get("submitted_at") and out.get("paid_at") and out["paid_at"] < out["submitted_at"]:
        raise ProjectError("El pago no puede ser anterior al envío del reporte.")
    if "bounty" in data:
        try:
            amount = round(float(data["bounty"] or 0), 2)
        except (TypeError, ValueError):
            raise ProjectError("La recompensa debe ser un número.") from None
        if amount < 0 or amount > 10_000_000:
            raise ProjectError("La recompensa no es válida.")
        out["bounty"] = amount
    if "currency" in data:
        cur = str(data["currency"] or "USD").strip().upper()
        if not CURRENCY_RE.match(cur):
            raise ProjectError("La moneda debe tener 3 letras (USD, EUR…).")
        out["currency"] = cur
    if "paid" in data:
        out["paid"] = 1 if data["paid"] else 0
    return out


def _project(con, pid: str) -> dict:
    p = db.row(con.execute("SELECT id, kind FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    if p["kind"] != "bugbounty":
        raise ProjectError("Los reportes solo existen en proyectos de bug bounty.")
    return p


def _out(r: dict) -> dict:
    r["paid"] = bool(r["paid"])
    return r


def list_reports(vault: "Vault", pid: str) -> list[dict]:
    with vault.conn() as con:
        _project(con, pid)
        return [
            _out(r)
            for r in db.rows(
                con.execute(
                    "SELECT * FROM bb_reports WHERE project_id = ? "
                    "ORDER BY coalesce(submitted_at, created_at) DESC",
                    (pid,),
                )
            )
        ]


def save(vault: "Vault", pid: str, data: dict, rid: str | None = None) -> dict:
    fields = _clean(data)
    with vault.conn() as con:
        _project(con, pid)
        if rid:
            if fields:
                fields["updated_at"] = now()
                sets = ", ".join(f"{k} = :{k}" for k in fields)
                n = con.execute(
                    f"UPDATE bb_reports SET {sets} WHERE id = :id AND project_id = :pid",  # noqa: S608
                    {**fields, "id": rid, "pid": pid},
                ).rowcount
                if not n:
                    raise ProjectError("Reporte no encontrado.", 404)
        else:
            if not fields.get("title"):
                raise ProjectError("El reporte necesita un título.")
            rid = uuid.uuid4().hex
            row = {"id": rid, "project_id": pid, "created_at": now(), "updated_at": now(), **fields}
            cols = ", ".join(row)
            con.execute(
                f"INSERT INTO bb_reports({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
                row,
            )
        con.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now(), pid))
        return _out(db.row(con.execute("SELECT * FROM bb_reports WHERE id = ?", (rid,))))


def delete(vault: "Vault", pid: str, rid: str) -> None:
    with vault.conn() as con:
        _project(con, pid)
        if not con.execute(
            "DELETE FROM bb_reports WHERE id = ? AND project_id = ?", (rid, pid)
        ).rowcount:
            raise ProjectError("Reporte no encontrado.", 404)


def stats_con(con, pid: str) -> dict:
    reports = db.rows(
        con.execute(
            "SELECT status, bounty, currency, paid FROM bb_reports WHERE project_id = ?", (pid,)
        )
    )
    sent = [r for r in reports if r["status"] != "borrador"]
    valid = [r for r in sent if r["status"] in VALID]
    closed = [r for r in sent if r["status"] not in PENDING]
    earned: dict[str, float] = {}
    pending: dict[str, float] = {}
    for r in reports:
        if r["bounty"] > 0:
            bucket = earned if r["paid"] else pending
            bucket[r["currency"]] = round(bucket.get(r["currency"], 0) + r["bounty"], 2)
    return {
        "total": len(sent),
        "drafts": len(reports) - len(sent),
        "valid": len(valid),
        "duplicates": sum(r["status"] == "duplicado" for r in sent),
        "rejected": sum(r["status"] in REJECTED for r in sent),
        "pending": sum(r["status"] in PENDING for r in sent),
        "acceptance": round(len(valid) / len(closed) * 100) if closed else None,
        "earned": earned,
        "to_collect": pending,
    }
