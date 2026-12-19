"""Práctica: flags de laboratorios y retos de CTF (cada uno con su flag, nota y archivos)."""

import uuid
from typing import TYPE_CHECKING

from reves import catalog, db, files
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

STATUSES = ("pendiente", "en_curso", "resuelto")


def _practice(con, pid: str, ptype: str | None = None) -> dict:
    p = db.row(con.execute("SELECT * FROM projects WHERE id = ?", (pid,)))
    if not p:
        raise ProjectError("Proyecto no encontrado.", 404)
    if p["kind"] != "practica" or (ptype and p["practice_type"] != ptype):
        raise ProjectError("Esta sección no aplica a este proyecto.")
    return p


def _txt(v, field: str, limit: int, required: bool = False) -> str:
    v = str(v or "").strip()
    if required and not v:
        raise ProjectError(f"Falta {field}.")
    if len(v) > limit:
        raise ProjectError(f"{field[0].upper()}{field[1:]} es demasiado largo.")
    return v


# --- flags de laboratorio --------------------------------------------------------
def list_flags(vault: "Vault", pid: str) -> list[dict]:
    with vault.conn() as con:
        _practice(con, pid)
        return db.rows(
            con.execute("SELECT * FROM flags WHERE project_id = ? ORDER BY created_at", (pid,))
        )


def save_flag(vault: "Vault", pid: str, data: dict, fid: str | None = None) -> dict:
    with vault.conn() as con:
        _practice(con, pid)
        fields = {}
        if "name" in data or not fid:
            fields["name"] = _txt(data.get("name"), "el nombre de la flag", 80, True)
        if "value" in data:
            fields["value"] = _txt(data.get("value"), "la flag", 500)
        if "description" in data:
            fields["description"] = _txt(data.get("description"), "la descripción", 1000)
        if fid:
            if not con.execute(
                "SELECT 1 FROM flags WHERE id = ? AND project_id = ?", (fid, pid)
            ).fetchone():
                raise ProjectError("Flag no encontrada.", 404)
            if fields:
                sets = ", ".join(f"{k} = :{k}" for k in fields)
                con.execute(f"UPDATE flags SET {sets} WHERE id = :id", {**fields, "id": fid})  # noqa: S608
        else:
            fid = uuid.uuid4().hex
            con.execute(
                "INSERT INTO flags(id, project_id, name, value, description, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?)",
                (
                    fid,
                    pid,
                    fields["name"],
                    fields.get("value", ""),
                    fields.get("description", ""),
                    now(),
                ),
            )
        return db.row(con.execute("SELECT * FROM flags WHERE id = ?", (fid,)))


def delete_flag(vault: "Vault", pid: str, fid: str) -> None:
    with vault.conn() as con:
        _practice(con, pid)
        con.execute("DELETE FROM flags WHERE id = ? AND project_id = ?", (fid, pid))


# --- retos de CTF -------------------------------------------------------------------
def _ch(con, pid: str, cid: str) -> dict:
    c = db.row(con.execute("SELECT * FROM challenges WHERE id = ? AND project_id = ?", (cid, pid)))
    if not c:
        raise ProjectError("Reto no encontrado.", 404)
    return c


def _with_files(con, c: dict) -> dict:
    c["files"] = db.rows(
        con.execute(
            "SELECT id, file_id, path, name, size, created_at FROM challenge_files "
            "WHERE challenge_id = ? ORDER BY created_at",
            (c["id"],),
        )
    )
    return c


def list_challenges(vault: "Vault", pid: str) -> dict:
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        items = [
            _with_files(con, c)
            for c in db.rows(
                con.execute(
                    "SELECT * FROM challenges WHERE project_id = ? ORDER BY created_at", (pid,)
                )
            )
        ]
    solved = [c for c in items if c["status"] == "resuelto"]
    return {
        "items": items,
        "stats": {
            "total": len(items),
            "solved": len(solved),
            "points": sum(c["points"] for c in solved),
            "points_total": sum(c["points"] for c in items),
        },
    }


def _ch_fields(con, data: dict, creating: bool) -> dict:
    out = {}
    if "name" in data or creating:
        out["name"] = _txt(data.get("name"), "el nombre del reto", 120, True)
    if "category" in data or creating:
        cat = data.get("category") or "misc"
        if not catalog.exists(con, "ctf_category", cat):
            raise ProjectError("Categoría no válida.")
        out["category"] = cat
    if "points" in data:
        try:
            pts = int(data["points"] or 0)
        except (TypeError, ValueError):
            raise ProjectError("Los puntos deben ser un número.") from None
        if not 0 <= pts <= 100000:
            raise ProjectError("Los puntos van de 0 a 100000.")
        out["points"] = pts
    if "status" in data:
        if data["status"] not in STATUSES:
            raise ProjectError("Estado no válido.")
        out["status"] = data["status"]
    for key, label, limit in (
        ("target", "la conexión", 500),
        ("flag", "la flag", 500),
        ("note", "la nota", 20000),
    ):
        if key in data:
            out[key] = _txt(data[key], label, limit)
    return out


def save_challenge(vault: "Vault", pid: str, data: dict, cid: str | None = None) -> dict:
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        fields = _ch_fields(con, data, not cid)
        # Escribir la flag marca el reto como resuelto, salvo que se indique otro estado.
        if fields.get("flag") and "status" not in fields:
            fields["status"] = "resuelto"
        if "status" in fields:
            fields["solved_at"] = now() if fields["status"] == "resuelto" else None
        fields["updated_at"] = now()
        if cid:
            old = _ch(con, pid, cid)
            if fields.get("status") == "resuelto" and old["solved_at"]:
                fields["solved_at"] = old["solved_at"]
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            con.execute(f"UPDATE challenges SET {sets} WHERE id = :id", {**fields, "id": cid})  # noqa: S608
        else:
            cid = uuid.uuid4().hex
            row = {"id": cid, "project_id": pid, "created_at": now(), **fields}
            cols = ", ".join(row)
            con.execute(
                f"INSERT INTO challenges({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
                row,
            )
        return _with_files(con, _ch(con, pid, cid))


def delete_challenge(vault: "Vault", pid: str, cid: str) -> None:
    from reves import notes

    with vault.conn() as con:
        _practice(con, pid, "ctf")
        wids = [r[0] for r in con.execute("SELECT id FROM notes WHERE challenge_id = ?", (cid,))]
    for nid in wids:
        notes.delete(vault, nid)
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        _ch(con, pid, cid)
        fids = [
            r[0]
            for r in con.execute(
                "SELECT file_id FROM challenge_files WHERE challenge_id = ? "
                "AND file_id IS NOT NULL",
                (cid,),
            )
        ]
        con.execute("DELETE FROM challenge_files WHERE challenge_id = ?", (cid,))
        con.execute("DELETE FROM challenges WHERE id = ?", (cid,))
        for fid in fids:
            files.delete(vault, con, fid)


async def add_file(vault: "Vault", pid: str, cid: str, name: str, stream) -> dict:
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        _ch(con, pid, cid)
    meta = await files.save_stream(vault, name, stream)
    row = {
        "id": uuid.uuid4().hex,
        "challenge_id": cid,
        "file_id": meta["id"],
        "path": "",
        "name": meta["name"],
        "size": meta["size"],
        "created_at": now(),
    }
    with vault.conn() as con:
        con.execute(
            "INSERT INTO challenge_files(id, challenge_id, file_id, path, name, size, created_at) "
            "VALUES(:id, :challenge_id, :file_id, :path, :name, :size, :created_at)",
            row,
        )
    return row


def add_path(vault: "Vault", pid: str, cid: str, path: str) -> dict:
    """Solo registra dónde está el archivo en tu equipo; Reves no lo copia ni lo abre."""
    path = _txt(path, "la ruta", 1000, True)
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        _ch(con, pid, cid)
        name = files.clean_name(path)
        row = {
            "id": uuid.uuid4().hex,
            "challenge_id": cid,
            "file_id": None,
            "path": path,
            "name": name,
            "size": 0,
            "created_at": now(),
        }
        con.execute(
            "INSERT INTO challenge_files(id, challenge_id, file_id, path, name, size, created_at) "
            "VALUES(:id, :challenge_id, :file_id, :path, :name, :size, :created_at)",
            row,
        )
        return row


def _cf(con, pid: str, cid: str, xid: str) -> dict:
    _ch(con, pid, cid)
    r = db.row(
        con.execute("SELECT * FROM challenge_files WHERE id = ? AND challenge_id = ?", (xid, cid))
    )
    if not r:
        raise ProjectError("Archivo no encontrado.", 404)
    return r


def file_of(vault: "Vault", pid: str, cid: str, xid: str) -> dict:
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        r = _cf(con, pid, cid, xid)
    if not r["file_id"]:
        raise ProjectError("Ese archivo está en tu equipo, no dentro de Reves.")
    return r


def delete_file(vault: "Vault", pid: str, cid: str, xid: str) -> None:
    with vault.conn() as con:
        _practice(con, pid, "ctf")
        r = _cf(con, pid, cid, xid)
        con.execute("DELETE FROM challenge_files WHERE id = ?", (xid,))
        if r["file_id"]:
            files.delete(vault, con, r["file_id"])
