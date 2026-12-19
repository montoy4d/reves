"""Proyectos, alcance y documentos."""

import json
import re
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING

from reves import catalog, db, files

if TYPE_CHECKING:
    from reves.vault import Vault

KINDS = ("cliente", "bugbounty", "practica")
PRACTICE_TYPES = ("laboratorio", "ctf", "entorno")
CLIENT_STAGES = ("contacto", "propuesta", "documentos", "ejecucion", "informe", "retest", "cierre")
# Cada tipo de proyecto recorre su propio camino.
FLOWS = {
    "bugbounty": ("reconocimiento", "pruebas", "reportes", "cierre"),
    "laboratorio": ("reconocimiento", "explotacion", "escalada", "cierre"),
    "ctf": ("preparacion", "competencia", "writeups", "cierre"),
    "entorno": ("preparacion", "pruebas", "remediacion", "cierre"),
}
PROGRAM_TYPES = ("", "bbp", "vdp")
RULE_KINDS = ("condicion", "prohibido")
DOC_STATUS = ("borrador", "enviado", "firmado", "aceptado", "adjunto")

PROJECT_FIELDS = (
    "code",
    "name",
    "service",
    "client_type",
    "company",
    "contact_name",
    "contact_role",
    "contact_email",
    "contact_phone",
    "emergency",
    "location",
    "start_date",
    "end_date",
    "report_date",
    "retest_enabled",
    "retest_days",
    "description",
    "archived",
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
    "extra",
)
EXTRA_KEYS = (
    "test_roles",
    "auth",
    "api_docs",
    "app_platform",
    "app_id",
    "app_version",
    "ad_domain",
    "dc",
    "cloud_provider",
    "cloud_accounts",
    "ssids",
    "site",
    "segments",
    "vpn",
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ProjectError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> date:
    return datetime.now().date()


def parse_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def stages_for(kind: str, retest: bool = True, practice_type: str = "") -> tuple[str, ...]:
    if kind == "cliente":
        return CLIENT_STAGES if retest else tuple(s for s in CLIENT_STAGES if s != "retest")
    if kind == "bugbounty":
        return FLOWS["bugbounty"]
    return FLOWS.get(practice_type, FLOWS["entorno"])


def stages_of(p: dict) -> tuple[str, ...]:
    return stages_for(p["kind"], bool(p["retest_enabled"]), p.get("practice_type", ""))


def _check_fields(data: dict) -> dict:
    out = {}
    for key in PROJECT_FIELDS:
        if (
            key not in data
            or data[key] is None
            and key not in ("start_date", "end_date", "report_date")
        ):
            continue
        value = data[key]
        if key.endswith("_date"):
            if value in ("", None):
                value = None
            elif not isinstance(value, str) or not DATE_RE.match(value):
                raise ProjectError("Fecha con formato inválido (AAAA-MM-DD).")
        elif key == "extra":
            if not isinstance(value, dict):
                raise ProjectError("Datos del servicio no válidos.")
            clean = {}
            for k, val in value.items():
                if k not in EXTRA_KEYS:
                    continue
                val = str(val or "").strip()
                if len(val) > 500:
                    raise ProjectError("Uno de los datos del servicio es demasiado largo.")
                if val:
                    clean[k] = val
            value = json.dumps(clean, ensure_ascii=False)
        elif key == "client_type":
            if value not in ("empresa", "persona"):
                raise ProjectError("El cliente debe ser una empresa o una persona natural.")
        elif key == "program_type":
            if value not in PROGRAM_TYPES:
                raise ProjectError("El programa debe ser BBP o VDP.")
        elif key == "program_url":
            value = str(value).strip()
            if value and not re.match(r"^https?://", value):
                raise ProjectError("El enlace del programa debe empezar con http:// o https://.")
        elif key in ("retest_enabled", "archived", "program_private", "flag_user", "flag_root"):
            value = 1 if value else 0
        elif key == "retest_days":
            value = int(value)
            if not 1 <= value <= 365:
                raise ProjectError("Los días de gracia del re-test van de 1 a 365.")
        else:
            value = str(value).strip()
            if len(value) > 2000:
                raise ProjectError("Uno de los campos es demasiado largo.")
        out[key] = value
    if "name" in out and not out["name"]:
        raise ProjectError("El proyecto necesita un nombre.")
    _check_order(out)
    return out


def _check_order(d: dict) -> None:
    """Fechas con sentido: el fin y la entrega del informe no van antes del inicio."""
    s, e, r = d.get("start_date"), d.get("end_date"), d.get("report_date")
    if s and e and e < s:
        raise ProjectError("La fecha de fin no puede ser anterior a la de inicio.")
    if r and (s and r < s or e and r < e):
        raise ProjectError("La entrega del informe no puede ser anterior a las pruebas.")


# --- proyectos ---------------------------------------------------------------
def next_code(con) -> str:
    year = today().year
    n = con.execute("SELECT count(*) FROM projects WHERE code LIKE ?", (f"{year}-%",)).fetchone()[0]
    return f"{year}-{n + 1:03d}"


def create(vault: "Vault", data: dict) -> dict:
    kind = data.get("kind")
    if kind not in KINDS:
        raise ProjectError("Tipo de proyecto no válido.")
    practice_type = data.get("practice_type") or ""
    if kind == "practica" and practice_type not in PRACTICE_TYPES:
        raise ProjectError("Elige el tipo de práctica: laboratorio, CTF o entorno propio.")
    if kind != "practica":
        practice_type = ""
    fields = _check_fields(data)
    if kind == "practica" and practice_type != "ctf":
        fields.pop("end_date", None)
    if not fields.get("name"):
        raise ProjectError("El proyecto necesita un nombre.")
    with vault.conn() as con:
        settings = vault.get_settings()
        pid = uuid.uuid4().hex
        stage = stages_for(kind, True, practice_type)[0]
        row = {
            "id": pid,
            "kind": kind,
            "practice_type": practice_type,
            "stage": stage,
            "code": fields.pop("code", "") or next_code(con),
            "retest_enabled": settings["retest_default"] if kind == "cliente" else 0,
            "retest_days": settings["retest_days"],
            "created_at": now(),
            "updated_at": now(),
            **fields,
        }
        if kind != "cliente":
            row["retest_enabled"] = 0
        cols = ", ".join(row)
        con.execute(
            f"INSERT INTO projects({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
            row,
        )
        con.execute(
            "INSERT INTO stage_events(project_id, stage, ts) VALUES(?, ?, ?)", (pid, stage, now())
        )
        db.audit(con, "project_created", pid)
    return get(vault, pid)


def _get_row(con, pid: str) -> dict:
    p = db.row(con.execute("SELECT * FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    return p


def _decorate(con, p: dict) -> dict:
    for flag in ("retest_enabled", "archived", "program_private", "flag_user", "flag_root"):
        p[flag] = bool(p[flag])
    try:
        p["extra"] = json.loads(p.get("extra") or "{}")
    except ValueError:
        p["extra"] = {}
    p["profile"] = catalog.profile_of(con, p["service"]) if p["kind"] == "cliente" else ""
    p["stages"] = list(stages_of(p))
    events = db.rows(
        con.execute(
            "SELECT stage, max(ts) AS ts FROM stage_events WHERE project_id = ? GROUP BY stage",
            (p["id"],),
        )
    )
    p["stage_dates"] = {e["stage"]: e["ts"] for e in events}
    p["targets"] = [
        r[0]
        for r in con.execute(
            "SELECT value FROM scope_items WHERE project_id = ? AND in_scope = 1 "
            "ORDER BY position, created_at LIMIT 3",
            (p["id"],),
        )
    ]
    p["doc_count"] = con.execute(
        "SELECT count(*) FROM documents WHERE project_id = ?", (p["id"],)
    ).fetchone()[0]
    p["blockers"] = blockers(con, p, "ejecucion") if p["kind"] == "cliente" else []
    if p["kind"] == "practica":
        p["flag_count"] = con.execute(
            "SELECT count(*) FROM flags WHERE project_id = ?", (p["id"],)
        ).fetchone()[0]
        total, solved, pts = con.execute(
            "SELECT count(*), coalesce(sum(status = 'resuelto'), 0), "
            "coalesce(sum(CASE WHEN status = 'resuelto' THEN points ELSE 0 END), 0) "
            "FROM challenges WHERE project_id = ?",
            (p["id"],),
        ).fetchone()
        p["ctf"] = {"total": total, "solved": solved, "points": pts}
    if p["kind"] == "bugbounty":
        from reves import bounty

        p["bounty"] = bounty.stats_con(con, p["id"])
    return p


def get(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        return _decorate(con, _get_row(con, pid))


def list_all(vault: "Vault") -> list[dict]:
    with vault.conn() as con:
        items = db.rows(con.execute("SELECT * FROM projects ORDER BY archived, updated_at DESC"))
        return [_decorate(con, p) for p in items]


def update(vault: "Vault", pid: str, data: dict) -> dict:
    fields = _check_fields(data)
    with vault.conn() as con:
        p = _get_row(con, pid)
        if p["kind"] != "cliente":
            fields.pop("retest_enabled", None)
            fields.pop("client_type", None)
        merged = {**p, **fields}
        _check_order(merged)
        if fields:
            fields["updated_at"] = now()
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            con.execute(f"UPDATE projects SET {sets} WHERE id = :id", {**fields, "id": pid})  # noqa: S608
        # Si se desactiva el re-test estando en esa etapa, pasa a cierre.
        if p["stage"] == "retest" and not merged["retest_enabled"]:
            _set_stage(con, pid, "cierre")
        return _decorate(con, _get_row(con, pid))


def delete(vault: "Vault", pid: str) -> None:
    with vault.conn() as con:
        _get_row(con, pid)
        # Todos los archivos cifrados del proyecto: documentos, imágenes de notas,
        # archivos de retos y evidencias.
        file_ids = [
            r[0]
            for r in con.execute(
                "SELECT file_id FROM documents WHERE project_id = ? AND file_id IS NOT NULL "
                "UNION SELECT a.file_id FROM note_assets a JOIN notes n ON n.id = a.note_id "
                "WHERE n.project_id = ? "
                "UNION SELECT f.file_id FROM challenge_files f JOIN challenges c "
                "ON c.id = f.challenge_id WHERE c.project_id = ? AND f.file_id IS NOT NULL "
                "UNION SELECT file_id FROM evidence WHERE project_id = ?",
                (pid, pid, pid, pid),
            )
        ]
        con.execute("BEGIN")
        try:
            for t in ("evidence", "findings"):
                con.execute(f"DELETE FROM {t} WHERE project_id = ?", (pid,))  # noqa: S608
            con.execute(
                "DELETE FROM note_assets WHERE note_id IN "
                "(SELECT id FROM notes WHERE project_id = ?)",
                (pid,),
            )
            con.execute(
                "DELETE FROM challenge_files WHERE challenge_id IN "
                "(SELECT id FROM challenges WHERE project_id = ?)",
                (pid,),
            )
            con.execute("DELETE FROM projects WHERE id = ?", (pid,))
            for fid in file_ids:
                con.execute("DELETE FROM files WHERE id = ?", (fid,))
            db.audit(con, "project_deleted", pid)
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
        for fid in file_ids:
            files.blob_path(vault, fid).unlink(missing_ok=True)


# --- etapas ------------------------------------------------------------------
def blockers(con, p: dict, target: str) -> list[str]:
    """Qué falta para entrar a una etapa. Solo aplica a proyectos de cliente."""
    if p["kind"] != "cliente":
        return []
    stages = stages_of(p)
    if stages.index(target) < stages.index("ejecucion"):
        return []
    out = []
    docs = db.rows(
        con.execute(
            "SELECT kind, status, valid_until FROM documents WHERE project_id = ?", (p["id"],)
        )
    )
    signed = [d for d in docs if d["status"] in ("firmado", "aceptado")]
    for t in catalog.items(con, "doc_type"):
        if not t["required"]:
            continue
        mine = [d for d in signed if d["kind"] == t["id"]]
        if not mine:
            out.append(f"firmar {t['name']}")
        elif t["expires"] and target == "ejecucion":
            limits = [parse_date(d["valid_until"]) for d in mine if d["valid_until"]]
            if limits and max(limits) < today():
                out.append(f"renovar {t['name']} (venció)")
    in_scope = con.execute(
        "SELECT count(*) FROM scope_items WHERE project_id = ? AND in_scope = 1", (p["id"],)
    ).fetchone()[0]
    if not in_scope:
        out.append("agregar un activo al alcance")
    return out


def _set_stage(con, pid: str, stage: str) -> None:
    con.execute("UPDATE projects SET stage = ?, updated_at = ? WHERE id = ?", (stage, now(), pid))
    con.execute(
        "INSERT INTO stage_events(project_id, stage, ts) VALUES(?, ?, ?)", (pid, stage, now())
    )


def set_stage(vault: "Vault", pid: str, stage: str) -> dict:
    with vault.conn() as con:
        p = _get_row(con, pid)
        stages = stages_of(p)
        if stage not in stages:
            raise ProjectError("Etapa no válida para este proyecto.")
        current = stages.index(p["stage"]) if p["stage"] in stages else 0
        if stages.index(stage) > current and stage != "cierre":
            missing = blockers(con, p, stage)
            if missing:
                raise ProjectError(
                    "Antes de pasar a esta etapa falta: " + "; ".join(missing) + ".", 409
                )
        _set_stage(con, pid, stage)
        # Labs y entornos propios no tienen fecha de fin fija: es el día en que los terminas.
        if p["kind"] == "practica" and p["practice_type"] != "ctf":
            end = today().isoformat() if stage == "cierre" else None
            con.execute("UPDATE projects SET end_date = ? WHERE id = ?", (end, pid))
        db.audit(con, "stage_changed", f"{pid}:{stage}")
        return _decorate(con, _get_row(con, pid))


# --- alcance -----------------------------------------------------------------
def scope(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _get_row(con, pid)
        items = db.rows(
            con.execute(
                "SELECT * FROM scope_items WHERE project_id = ? "
                "ORDER BY in_scope DESC, position, created_at",
                (pid,),
            )
        )
        for i in items:
            i["in_scope"] = bool(i["in_scope"])
        rules = db.rows(
            con.execute("SELECT * FROM scope_rules WHERE project_id = ? ORDER BY position", (pid,))
        )
        return {"items": items, "rules": rules}


def _text(v, field: str, limit: int = 500, required: bool = False) -> str:
    v = str(v or "").strip()
    if required and not v:
        raise ProjectError(f"Falta {field}.")
    if len(v) > limit:
        raise ProjectError(f"{field.capitalize()} es demasiado largo.")
    return v


def save_scope_item(vault: "Vault", pid: str, data: dict, item_id: str | None = None) -> dict:
    kind = data.get("kind") or "otro"
    row = {
        "value": _text(data.get("value"), "el activo", 300, required=True),
        "kind": kind,
        "env": _text(data.get("env"), "el entorno", 60),
        "in_scope": 1 if data.get("in_scope", True) else 0,
        "notes": _text(data.get("notes"), "la nota", 500),
    }
    with vault.conn() as con:
        _get_row(con, pid)
        if not catalog.exists(con, "asset_type", kind):
            raise ProjectError("Tipo de activo no válido.")
        if item_id:
            n = con.execute(
                "UPDATE scope_items SET value=:value, kind=:kind, env=:env, in_scope=:in_scope, "
                "notes=:notes WHERE id=:id AND project_id=:pid",
                {**row, "id": item_id, "pid": pid},
            ).rowcount
            if not n:
                raise ProjectError("Activo no encontrado.", 404)
        else:
            pos = con.execute(
                "SELECT coalesce(max(position), 0) + 1 FROM scope_items WHERE project_id = ?",
                (pid,),
            ).fetchone()[0]
            item_id = uuid.uuid4().hex
            con.execute(
                "INSERT INTO scope_items(id, project_id, value, kind, env, in_scope, notes, "
                "position, created_at) "
                "VALUES(:id, :pid, :value, :kind, :env, :in_scope, :notes, :pos, :ts)",
                {**row, "id": item_id, "pid": pid, "pos": pos, "ts": now()},
            )
        con.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now(), pid))
    return {**row, "id": item_id, "in_scope": bool(row["in_scope"])}


def delete_scope_item(vault: "Vault", pid: str, item_id: str) -> None:
    with vault.conn() as con:
        con.execute("DELETE FROM scope_items WHERE id = ? AND project_id = ?", (item_id, pid))


def save_rules(vault: "Vault", pid: str, rules: list[dict]) -> list[dict]:
    """Reemplaza las condiciones y la lista de lo no permitido."""
    clean = []
    for i, r in enumerate(rules[:100]):
        kind = r.get("kind")
        if kind not in RULE_KINDS:
            raise ProjectError("Tipo de regla no válido.")
        value = _text(r.get("value"), "el valor", 300)
        if not value:
            continue
        clean.append(
            {
                "id": uuid.uuid4().hex,
                "kind": kind,
                "label": _text(r.get("label"), "la etiqueta", 80),
                "value": value,
                "position": i,
            }
        )
    with vault.conn() as con:
        _get_row(con, pid)
        con.execute("DELETE FROM scope_rules WHERE project_id = ?", (pid,))
        for r in clean:
            con.execute(
                "INSERT INTO scope_rules(id, project_id, kind, label, value, position) "
                "VALUES(:id, :pid, :kind, :label, :value, :position)",
                {**r, "pid": pid},
            )
        con.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now(), pid))
    return clean


# --- documentos --------------------------------------------------------------
def documents(vault: "Vault", pid: str) -> list[dict]:
    with vault.conn() as con:
        _get_row(con, pid)
        return db.rows(
            con.execute(
                "SELECT d.*, f.name AS file_name, f.size AS file_size, f.mime AS file_mime, "
                "f.sha256 AS file_sha256 FROM documents d LEFT JOIN files f ON f.id = d.file_id "
                "WHERE d.project_id = ? ORDER BY d.created_at DESC",
                (pid,),
            )
        )


def _doc_fields(data: dict) -> dict:
    out = {}
    if "title" in data:
        out["title"] = _text(data["title"], "el título", 200, required=True)
    if "kind" in data:
        out["kind"] = str(data["kind"] or "")
    if "status" in data:
        if data["status"] not in DOC_STATUS:
            raise ProjectError("Estado de documento no válido.")
        out["status"] = data["status"]
    for k in ("doc_date", "valid_until"):
        if k in data:
            v = data[k] or None
            if v and not DATE_RE.match(v):
                raise ProjectError("Fecha con formato inválido (AAAA-MM-DD).")
            out[k] = v
    if out.get("doc_date") and out.get("valid_until") and out["valid_until"] < out["doc_date"]:
        raise ProjectError("El vencimiento no puede ser anterior a la fecha del documento.")
    return out


def add_document(vault: "Vault", pid: str, data: dict, file_id: str | None) -> dict:
    fields = {"kind": "anexo", "status": "adjunto", **_doc_fields(data)}
    if not fields.get("title"):
        raise ProjectError("Falta el título del documento.")
    with vault.conn() as con:
        _get_row(con, pid)
        if not catalog.exists(con, "doc_type", fields["kind"]):
            raise ProjectError("Tipo de documento no válido.")
        did = uuid.uuid4().hex
        row = {
            "id": did,
            "project_id": pid,
            "file_id": file_id,
            "doc_date": None,
            "valid_until": None,
            "created_at": now(),
            "updated_at": now(),
            **fields,
        }
        cols = ", ".join(row)
        con.execute(
            f"INSERT INTO documents({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
            row,
        )
        con.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now(), pid))
        db.audit(con, "document_added", did)
    return row


def update_document(vault: "Vault", pid: str, did: str, data: dict) -> dict:
    fields = _doc_fields(data)
    with vault.conn() as con:
        if "kind" in fields and not catalog.exists(con, "doc_type", fields["kind"]):
            raise ProjectError("Tipo de documento no válido.")
        if fields:
            fields["updated_at"] = now()
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            n = con.execute(
                f"UPDATE documents SET {sets} WHERE id = :id AND project_id = :pid",  # noqa: S608
                {**fields, "id": did, "pid": pid},
            ).rowcount
            if not n:
                raise ProjectError("Documento no encontrado.", 404)
        doc = db.row(con.execute("SELECT * FROM documents WHERE id = ?", (did,)))
        if not doc:
            raise ProjectError("Documento no encontrado.", 404)
        return doc


def delete_document(vault: "Vault", pid: str, did: str) -> None:
    with vault.conn() as con:
        doc = db.row(
            con.execute("SELECT * FROM documents WHERE id = ? AND project_id = ?", (did, pid))
        )
        if not doc:
            raise ProjectError("Documento no encontrado.", 404)
        con.execute("DELETE FROM documents WHERE id = ?", (did,))
        if doc["file_id"]:
            files.delete(vault, con, doc["file_id"])
        db.audit(con, "document_deleted", did)


def document_file(vault: "Vault", pid: str, did: str) -> str:
    with vault.conn() as con:
        r = con.execute(
            "SELECT file_id FROM documents WHERE id = ? AND project_id = ?", (did, pid)
        ).fetchone()
    if not r or not r[0]:
        raise ProjectError("Este documento no tiene archivo.", 404)
    return r[0]


# --- próximas fechas -----------------------------------------------------------
def upcoming(vault: "Vault", pid: str | None = None, horizon_days: int = 60) -> list[dict]:
    """Fechas clave de los proyectos activos, de la más cercana a la más lejana."""
    limit = today() + timedelta(days=horizon_days)
    out = []
    with vault.conn() as con:
        q = "SELECT * FROM projects WHERE archived = 0 AND stage != 'cierre'"
        args: tuple = ()
        if pid:
            q, args = "SELECT * FROM projects WHERE id = ?", (pid,)
        for p in db.rows(con.execute(q, args)):
            stages = stages_of(p)
            idx = stages.index(p["stage"]) if p["stage"] in stages else 0
            pos = {s: i for i, s in enumerate(stages)}

            def add(when: str | None, label: str, kind: str, _p=p) -> None:
                d = parse_date(when)
                if d and d <= limit:
                    out.append(
                        {
                            "project_id": _p["id"],
                            "project": _p["name"],
                            "date": d.isoformat(),
                            "label": label,
                            "kind": kind,
                            "days": (d - today()).days,
                        }
                    )

            if p["kind"] != "cliente":
                ctf = p["practice_type"] == "ctf"
                if idx == 0:
                    add(p["start_date"], "Inicio del evento" if ctf else "Inicio", "inicio")
                if p["kind"] == "bugbounty":
                    add(p["end_date"], "Fecha objetivo", "fin")
                elif ctf:
                    add(p["end_date"], "Fin del evento", "fin")
                continue
            if idx < pos["ejecucion"]:
                add(p["start_date"], "Inicio de las pruebas", "inicio")
            if idx <= pos["ejecucion"]:
                add(p["end_date"], "Fin de las pruebas", "fin")
            if idx <= pos["informe"]:
                add(p["report_date"], "Entrega del informe", "informe")
            if idx <= pos["ejecucion"]:
                for t in catalog.items(con, "doc_type"):
                    if not t["expires"]:
                        continue
                    (vu,) = con.execute(
                        "SELECT max(valid_until) FROM documents WHERE project_id = ? AND kind = ? "
                        "AND status IN ('firmado', 'aceptado') AND valid_until IS NOT NULL",
                        (p["id"], t["id"]),
                    ).fetchone()
                    add(vu, f"Vence: {t['name']}", "vence")
            if p["retest_enabled"] and p["report_date"] and idx <= pos.get("retest", 99):
                deadline = parse_date(p["report_date"]) + timedelta(days=p["retest_days"])
                add(deadline.isoformat(), "Límite del re-test", "retest")
    out.sort(key=lambda x: x["date"])
    return out
