"""Bitácora: qué hiciste, cuándo, desde dónde y contra qué. Tu respaldo ante el cliente."""

import csv
import io
import ipaddress
import re
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from reves import db
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?$")


def _project(con, pid: str) -> dict:
    p = db.row(con.execute("SELECT id, kind FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    if p["kind"] not in ("cliente", "bugbounty"):
        raise ProjectError("La bitácora es para proyectos de cliente y de bug bounty.")
    return p


# --- comprobación de alcance --------------------------------------------------
def _host(value: str) -> str:
    v = value.strip().lower()
    if not v:
        return ""
    if "://" not in v:
        v = "x://" + v
    try:
        parts = urlsplit(v)
        host = parts.hostname or ""
    except ValueError:
        return ""
    return host.strip("[]")


def _net(value: str):
    try:
        return ipaddress.ip_network(value.strip(), strict=False)
    except ValueError:
        return None


def _matches(target_host: str, target_ip, item: str) -> bool:
    item = item.strip().lower()
    net = _net(item) if "/" in item or re.match(r"^[\d.:]+$", item) else None
    if net is not None:
        return target_ip is not None and target_ip in net
    ih = _host(item.lstrip("*."))
    if not ih:
        return False
    if item.startswith("*."):
        return target_host == ih or target_host.endswith("." + ih)
    return target_host == ih


def scope_state(con, pid: str, target: str) -> str:
    """'in' dentro del alcance, 'out' en la lista de fuera de alcance, 'unknown' no figura."""
    host = _host(target)
    if not host:
        return ""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    items = db.rows(
        con.execute("SELECT value, in_scope FROM scope_items WHERE project_id = ?", (pid,))
    )
    if any(not i["in_scope"] and _matches(host, ip, i["value"]) for i in items):
        return "out"
    if any(i["in_scope"] and _matches(host, ip, i["value"]) for i in items):
        return "in"
    return "unknown"


def check(vault: "Vault", pid: str, target: str) -> str:
    with vault.conn() as con:
        _project(con, pid)
        return scope_state(con, pid, target)


# --- IPs de ataque -------------------------------------------------------------
def ips(vault: "Vault", pid: str) -> list[dict]:
    with vault.conn() as con:
        _project(con, pid)
        return db.rows(
            con.execute(
                "SELECT id, ip, label FROM log_ips WHERE project_id = ? ORDER BY rowid", (pid,)
            )
        )


def add_ip(vault: "Vault", pid: str, ip: str, label: str = "") -> dict:
    ip = ip.strip()
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise ProjectError("Escribe una IP válida (IPv4 o IPv6).") from None
    label = label.strip()[:60]
    with vault.conn() as con:
        _project(con, pid)
        if con.execute(
            "SELECT 1 FROM log_ips WHERE project_id = ? AND ip = ?", (pid, ip)
        ).fetchone():
            raise ProjectError("Esa IP ya está registrada.", 409)
        iid = uuid.uuid4().hex
        con.execute(
            "INSERT INTO log_ips(id, project_id, ip, label) VALUES(?, ?, ?, ?)",
            (iid, pid, ip, label),
        )
        return {"id": iid, "ip": ip, "label": label}


def delete_ip(vault: "Vault", pid: str, iid: str) -> None:
    with vault.conn() as con:
        _project(con, pid)
        con.execute("DELETE FROM log_ips WHERE id = ? AND project_id = ?", (iid, pid))


# --- sesiones de prueba -------------------------------------------------------
def _open_session(con, pid: str) -> dict | None:
    return db.row(
        con.execute(
            "SELECT * FROM log_sessions WHERE project_id = ? AND ended_at IS NULL "
            "ORDER BY started_at DESC LIMIT 1",
            (pid,),
        )
    )


def start_session(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _project(con, pid)
        current = _open_session(con, pid)
        if current:
            return current
        sid = uuid.uuid4().hex
        con.execute(
            "INSERT INTO log_sessions(id, project_id, started_at) VALUES(?, ?, ?)",
            (sid, pid, now()),
        )
        return db.row(con.execute("SELECT * FROM log_sessions WHERE id = ?", (sid,)))


def end_session(vault: "Vault", pid: str) -> dict | None:
    with vault.conn() as con:
        _project(con, pid)
        current = _open_session(con, pid)
        if not current:
            return None
        con.execute("UPDATE log_sessions SET ended_at = ? WHERE id = ?", (now(), current["id"]))
        return db.row(con.execute("SELECT * FROM log_sessions WHERE id = ?", (current["id"],)))


# --- entradas -------------------------------------------------------------------
def _clean(data: dict) -> dict:
    out = {}
    for key, limit in (
        ("source_ip", 64),
        ("target", 300),
        ("tool", 80),
        ("activity", 1000),
        ("result", 1000),
    ):
        if key in data:
            v = str(data[key] or "").strip()
            if len(v) > limit:
                raise ProjectError("Uno de los campos es demasiado largo.")
            out[key] = v
    if "activity" in out and not out["activity"]:
        raise ProjectError("Describe la actividad.")
    if "ts" in data and data["ts"]:
        ts = str(data["ts"]).strip()
        if not TS_RE.match(ts):
            raise ProjectError("Fecha y hora con formato inválido.")
        out["ts"] = ts
    return out


def entries(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _project(con, pid)
        items = db.rows(
            con.execute(
                "SELECT * FROM log_entries WHERE project_id = ? ORDER BY ts DESC, created_at DESC",
                (pid,),
            )
        )
        sessions = db.rows(
            con.execute(
                "SELECT * FROM log_sessions WHERE project_id = ? ORDER BY started_at DESC", (pid,)
            )
        )
        for e in items:
            e["edited"] = bool(e["edited"])
        return {"items": items, "sessions": sessions, "open_session": _open_session(con, pid)}


def add(vault: "Vault", pid: str, data: dict) -> dict:
    fields = _clean(data)
    if not fields.get("activity"):
        raise ProjectError("Describe la actividad.")
    with vault.conn() as con:
        _project(con, pid)
        session = _open_session(con, pid)
        row = {
            "id": uuid.uuid4().hex,
            "project_id": pid,
            "session_id": session["id"] if session else None,
            "ts": fields.pop("ts", None) or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source_ip": "",
            "target": "",
            "tool": "",
            "result": "",
            "created_at": now(),
            **fields,
        }
        row["scope_state"] = scope_state(con, pid, row["target"])
        cols = ", ".join(row)
        con.execute(
            f"INSERT INTO log_entries({cols}) VALUES({', '.join(':' + c for c in row)})", row
        )  # noqa: S608
        con.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now(), pid))
        out = db.row(con.execute("SELECT * FROM log_entries WHERE id = ?", (row["id"],)))
        out["edited"] = bool(out["edited"])
        return out


def update(vault: "Vault", pid: str, eid: str, data: dict) -> dict:
    fields = _clean(data)
    with vault.conn() as con:
        _project(con, pid)
        if not fields:
            raise ProjectError("Nada que cambiar.")
        if "target" in fields:
            fields["scope_state"] = scope_state(con, pid, fields["target"])
        fields["edited"] = 1
        sets = ", ".join(f"{k} = :{k}" for k in fields)
        n = con.execute(
            f"UPDATE log_entries SET {sets} WHERE id = :id AND project_id = :pid",  # noqa: S608
            {**fields, "id": eid, "pid": pid},
        ).rowcount
        if not n:
            raise ProjectError("Entrada no encontrada.", 404)
        out = db.row(con.execute("SELECT * FROM log_entries WHERE id = ?", (eid,)))
        out["edited"] = bool(out["edited"])
        return out


def delete(vault: "Vault", pid: str, eid: str) -> None:
    with vault.conn() as con:
        _project(con, pid)
        con.execute("DELETE FROM log_entries WHERE id = ? AND project_id = ?", (eid, pid))


def export_csv(vault: "Vault", pid: str) -> str:
    data = entries(vault, pid)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "fecha_hora_utc",
            "ip_origen",
            "objetivo",
            "herramienta",
            "actividad",
            "resultado",
            "alcance",
            "editada",
        ]
    )
    state = {"in": "dentro", "out": "FUERA", "unknown": "no figura", "": ""}
    for e in sorted(data["items"], key=lambda x: x["ts"]):
        row = [
            e["ts"],
            e["source_ip"],
            e["target"],
            e["tool"],
            e["activity"],
            e["result"],
            state[e["scope_state"]],
            "sí" if e["edited"] else "",
        ]
        # Evita inyección de fórmulas al abrir el CSV en una hoja de cálculo.
        w.writerow(["'" + c if c[:1] in ("=", "+", "-", "@") else c for c in row])
    return "\ufeff" + buf.getvalue()
