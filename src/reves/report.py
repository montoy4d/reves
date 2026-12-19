"""Informe del pentest: tu marca (perfil del autor), la configuración de cada informe y los
datos que la interfaz usa para armarlo (proyecto, alcance, hallazgos, evidencias, bitácora)."""

import re
from typing import TYPE_CHECKING

from reves import db, files, findings, logbook
from reves.projects import ProjectError, now
from reves.projects import get as get_project

if TYPE_CHECKING:
    from reves.vault import Vault

SECTIONS = (
    "resumen",
    "alcance",
    "metodologia",
    "hallazgos",
    "remediacion",
    "conclusiones",
    "bitacora",
)
BRAND_KEYS = {
    "brand_name": ("Tu nombre", 120),
    "brand_role": ("Tu cargo", 120),
    "brand_company": ("La empresa o marca", 120),
    "brand_email": ("El correo", 200),
    "brand_web": ("El sitio web", 200),
    "brand_color": ("El color", 7),
}
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
LOGO_MIMES = ("image/png", "image/jpeg", "image/webp")


# --- marca ------------------------------------------------------------------------------
def get_brand(vault: "Vault") -> dict:
    with vault.conn() as con:
        out = {k.removeprefix("brand_"): db.get_setting(con, k, "") or "" for k in BRAND_KEYS}
        out["color"] = out["color"] or "#b3262f"
        out["logo"] = db.get_setting(con, "brand_logo", "") or ""
        return out


def set_brand(vault: "Vault", data: dict) -> dict:
    with vault.conn() as con:
        for key, (label, limit) in BRAND_KEYS.items():
            short = key.removeprefix("brand_")
            if short not in data or data[short] is None:
                continue
            v = str(data[short]).strip()
            if len(v) > limit:
                raise ProjectError(f"{label} es demasiado largo.")
            if short == "color" and v and not COLOR_RE.match(v):
                raise ProjectError("Color no válido.")
            if short == "email" and v and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
                raise ProjectError("Correo no válido.")
            db.set_setting(con, key, v)
    return get_brand(vault)


async def set_logo(vault: "Vault", name: str, stream) -> dict:
    meta = await files.save_stream(vault, name, stream)
    with vault.conn() as con:
        if meta["mime"] not in LOGO_MIMES or meta["size"] > 5 * 1024 * 1024:
            files.delete(vault, con, meta["id"])
            raise ProjectError("El logo debe ser PNG, JPG o WebP de hasta 5 MB.")
        old = db.get_setting(con, "brand_logo", "")
        db.set_setting(con, "brand_logo", meta["id"])
        if old:
            files.delete(vault, con, old)
    return get_brand(vault)


def delete_logo(vault: "Vault") -> dict:
    with vault.conn() as con:
        old = db.get_setting(con, "brand_logo", "")
        db.set_setting(con, "brand_logo", "")
        if old:
            files.delete(vault, con, old)
    return get_brand(vault)


def is_logo(vault: "Vault", file_id: str) -> bool:
    with vault.conn() as con:
        return bool(file_id) and db.get_setting(con, "brand_logo", "") == file_id


# --- configuración del informe -------------------------------------------------------------
def _check(con, pid: str) -> dict:
    p = db.row(con.execute("SELECT kind, practice_type FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    if p["kind"] != "cliente" and not (p["kind"] == "practica" and p["practice_type"] == "entorno"):
        raise ProjectError("El informe es para proyectos de cliente o de entorno propio.")
    return p


def get_cfg(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _check(con, pid)
        r = db.row(con.execute("SELECT * FROM report_cfg WHERE project_id = ?", (pid,)))
    if not r:
        r = {
            "project_id": pid,
            "lang": "es",
            "kind": "inicial",
            "version": "1.0",
            "report_date": None,
            "sections": "",
            "exec_summary": "",
            "conclusions": "",
            "template_id": None,
        }
    r["sections"] = [s for s in (r["sections"] or ",".join(SECTIONS)).split(",") if s in SECTIONS]
    return r


def set_cfg(vault: "Vault", pid: str, data: dict) -> dict:
    cur = get_cfg(vault, pid)
    if "lang" in data:
        if data["lang"] not in ("es", "en"):
            raise ProjectError("Idioma no válido.")
        cur["lang"] = data["lang"]
    if "kind" in data:
        if data["kind"] not in ("inicial", "retest"):
            raise ProjectError("Tipo de informe no válido.")
        cur["kind"] = data["kind"]
    if "version" in data:
        v = str(data["version"] or "").strip()
        if not v or len(v) > 20:
            raise ProjectError("Versión no válida.")
        cur["version"] = v
    if "report_date" in data:
        d = data["report_date"] or None
        if d and not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            raise ProjectError("Fecha con formato inválido (AAAA-MM-DD).")
        cur["report_date"] = d
    if "sections" in data:
        secs = data["sections"] or []
        if not isinstance(secs, list) or any(s not in SECTIONS for s in secs):
            raise ProjectError("Secciones no válidas.")
        cur["sections"] = [s for s in SECTIONS if s in secs]
    for key, limit in (("exec_summary", 20000), ("conclusions", 20000)):
        if key in data:
            v = str(data[key] or "").strip()
            if len(v) > limit:
                raise ProjectError("Texto demasiado largo.")
            cur[key] = v
    if "template_id" in data:
        tid = data["template_id"] or None
        if tid:
            with vault.conn() as con:
                if not con.execute(
                    "SELECT 1 FROM report_templates WHERE id = ?", (tid,)
                ).fetchone():
                    raise ProjectError("Plantilla de Word no encontrada.")
        cur["template_id"] = tid
    with vault.conn() as con:
        con.execute(
            "INSERT INTO report_cfg(project_id, lang, kind, version, report_date, sections, "
            "exec_summary, conclusions, template_id, updated_at) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(project_id) DO UPDATE SET lang = excluded.lang, kind = excluded.kind, "
            "version = excluded.version, report_date = excluded.report_date, "
            "sections = excluded.sections, exec_summary = excluded.exec_summary, "
            "conclusions = excluded.conclusions, template_id = excluded.template_id, "
            "updated_at = excluded.updated_at",
            (
                pid,
                cur["lang"],
                cur["kind"],
                cur["version"],
                cur["report_date"],
                ",".join(cur["sections"]),
                cur["exec_summary"],
                cur["conclusions"],
                cur["template_id"],
                now(),
            ),
        )
    return get_cfg(vault, pid)


def data(vault: "Vault", pid: str) -> dict:
    """Todo lo que lleva el informe, en una sola respuesta."""
    with vault.conn() as con:
        _check(con, pid)
        scope = db.rows(
            con.execute(
                "SELECT value, kind, env, in_scope, notes FROM scope_items WHERE project_id = ? "
                "ORDER BY in_scope DESC, position, created_at",
                (pid,),
            )
        )
        rules = db.rows(
            con.execute(
                "SELECT kind, label, value FROM scope_rules WHERE project_id = ? ORDER BY position",
                (pid,),
            )
        )
        types = {
            r["id"]: r["name"]
            for r in db.rows(con.execute("SELECT id, name FROM catalog WHERE kind = 'asset_type'"))
        }
        evidence = db.rows(
            con.execute(
                "SELECT id, file_id, name, mime, caption, finding_id, log_entry_id FROM evidence "
                "WHERE project_id = ? ORDER BY created_at",
                (pid,),
            )
        )
    for s in scope:
        s["type"] = types.get(s["kind"], s["kind"])
    project = get_project(vault, pid)
    fl = findings.list_findings(vault, pid)
    for f in fl["items"]:
        f["evidence"] = [e for e in evidence if e["finding_id"] == f["id"]]
    if project["kind"] == "cliente":
        log = {**logbook.entries(vault, pid), "ips": logbook.ips(vault, pid)}
    else:
        log = {"items": [], "sessions": [], "ips": []}
    return {
        "project": project,
        "scope": scope,
        "rules": rules,
        "findings": fl["items"],
        "log": log,
        "brand": get_brand(vault),
        "cfg": get_cfg(vault, pid),
        "generated_at": now(),
    }
