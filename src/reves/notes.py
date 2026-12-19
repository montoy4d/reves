"""Notas en Markdown: de un proyecto, generales o el write-up de una práctica."""

import io
import re
import uuid
import zipfile
from typing import TYPE_CHECKING

from reves import db, files
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

KINDS = ("nota", "writeup")
MAX_BODY = 2_000_000
MAX_IMAGE = 20 * 1024 * 1024
# Colores sutiles para distinguir notas en la lista ("" = sin color).
NOTE_COLORS = ("", "rojo", "ambar", "verde", "azul", "violeta")
IMAGE_MIMES = ("image/png", "image/jpeg", "image/gif", "image/webp")
ASSET_RE = re.compile(r"/api/files/([0-9a-f]{32})")


def _row(con, nid: str) -> dict:
    n = db.row(con.execute("SELECT * FROM notes WHERE id = ?", (nid,)))
    if not n:
        raise ProjectError("Nota no encontrada.", 404)
    n["pinned"] = bool(n["pinned"])
    return n


def _check_project(con, pid: str | None) -> None:
    if pid and not con.execute("SELECT 1 FROM projects WHERE id = ?", (pid,)).fetchone():
        raise ProjectError("Proyecto no encontrado.", 404)


def list_notes(vault: "Vault", pid: str | None, kind: str = "nota") -> list[dict]:
    with vault.conn() as con:
        _check_project(con, pid)
        q = (
            "SELECT id, project_id, kind, title, pinned, color, created_at, updated_at, "
            "substr(body, 1, 240) AS excerpt FROM notes WHERE kind = ? AND "
        )
        q += "project_id = ?" if pid else "project_id IS NULL"
        args = (kind, pid) if pid else (kind,)
        out = db.rows(con.execute(q + " ORDER BY pinned DESC, updated_at DESC", args))
        for n in out:
            n["pinned"] = bool(n["pinned"])
        return out


def get(vault: "Vault", nid: str) -> dict:
    with vault.conn() as con:
        return _row(con, nid)


def _clean(data: dict) -> dict:
    out = {}
    if "title" in data:
        t = str(data["title"] or "").strip()[:200]
        out["title"] = t or "Sin título"
    if "body" in data:
        body = str(data["body"] or "")
        if len(body) > MAX_BODY:
            raise ProjectError("La nota es demasiado larga.")
        out["body"] = body
    if "pinned" in data:
        out["pinned"] = 1 if data["pinned"] else 0
    if "color" in data:
        if data["color"] not in NOTE_COLORS:
            raise ProjectError("Color no válido.")
        out["color"] = data["color"]
    return out


def create(vault: "Vault", pid: str | None, data: dict, kind: str = "nota") -> dict:
    if kind not in KINDS:
        raise ProjectError("Tipo de nota no válido.")
    fields = {"title": "Sin título", "body": "", "pinned": 0, **_clean(data)}
    with vault.conn() as con:
        _check_project(con, pid)
        if kind == "writeup":
            if not pid:
                raise ProjectError("El write-up pertenece a un proyecto.")
            existing = con.execute(
                "SELECT id FROM notes WHERE project_id = ? AND kind = 'writeup'", (pid,)
            ).fetchone()
            if existing:
                return _row(con, existing[0])
        nid = uuid.uuid4().hex
        con.execute(
            "INSERT INTO notes(id, project_id, kind, title, body, pinned, created_at, updated_at) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (nid, pid, kind, fields["title"], fields["body"], fields["pinned"], now(), now()),
        )
        return _row(con, nid)


def update(vault: "Vault", nid: str, data: dict) -> dict:
    fields = _clean(data)
    with vault.conn() as con:
        _row(con, nid)
        if fields:
            # Fijar o colorear no cuenta como editar: la nota no salta al inicio de la lista.
            if "title" in fields or "body" in fields:
                fields["updated_at"] = now()
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            con.execute(f"UPDATE notes SET {sets} WHERE id = :id", {**fields, "id": nid})  # noqa: S608
        return _row(con, nid)


def delete(vault: "Vault", nid: str) -> None:
    with vault.conn() as con:
        _row(con, nid)
        assets = [
            r[0] for r in con.execute("SELECT file_id FROM note_assets WHERE note_id = ?", (nid,))
        ]
        con.execute("BEGIN")
        try:
            con.execute("DELETE FROM note_assets WHERE note_id = ?", (nid,))
            con.execute("DELETE FROM notes WHERE id = ?", (nid,))
            for fid in assets:
                con.execute("DELETE FROM files WHERE id = ?", (fid,))
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    for fid in assets:
        files.blob_path(vault, fid).unlink(missing_ok=True)


async def add_asset(vault: "Vault", nid: str, name: str, stream) -> dict:
    with vault.conn() as con:
        _row(con, nid)
    meta = await files.save_stream(vault, name, stream)
    if meta["mime"] not in IMAGE_MIMES:
        with vault.conn() as con:
            files.delete(vault, con, meta["id"])
        raise ProjectError("Solo se pueden insertar imágenes PNG, JPG, GIF o WebP.")
    if meta["size"] > MAX_IMAGE:
        with vault.conn() as con:
            files.delete(vault, con, meta["id"])
        raise ProjectError("La imagen supera el límite de 20 MB.")
    with vault.conn() as con:
        con.execute("INSERT INTO note_assets(file_id, note_id) VALUES(?, ?)", (meta["id"], nid))
    return {**meta, "url": f"/api/files/{meta['id']}"}


def is_inline_asset(vault: "Vault", file_id: str) -> bool:
    with vault.conn() as con:
        return bool(
            con.execute("SELECT 1 FROM note_assets WHERE file_id = ?", (file_id,)).fetchone()
        )


def export_zip(vault: "Vault", nid: str) -> tuple[str, bytes]:
    """Markdown con sus imágenes en una carpeta, listo para compartir o publicar."""
    note = get(vault, nid)
    body = note["body"]
    buf = io.BytesIO()
    used: dict[str, str] = {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fid in dict.fromkeys(ASSET_RE.findall(body)):
            try:
                meta = files.get_meta(vault, fid)
            except files.FileError:
                continue
            name = f"imagenes/{len(used) + 1:02d}-{files.clean_name(meta['name'])}"
            zf.writestr(name, b"".join(files.read_stream(vault, fid)))
            used[fid] = name
        for fid, name in used.items():
            body = body.replace(f"/api/files/{fid}", name)
        zf.writestr("nota.md", f"# {note['title']}\n\n{body}".encode())
    slug = re.sub(r"[^a-z0-9]+", "-", note["title"].lower()).strip("-")[:60] or "nota"
    return slug, buf.getvalue()
