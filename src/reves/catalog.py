"""Catálogos que arma cada usuario: servicios, tipos de documento, tipos de activo y entornos."""

import re
import uuid
from typing import TYPE_CHECKING

from reves import db

if TYPE_CHECKING:
    from reves.vault import Vault

KINDS = ("service", "doc_type", "asset_type", "env", "platform", "ctf_category")
# Íconos que el usuario puede elegir para lo que agrega (los dibuja la interfaz).
ICONS = (
    "web",
    "api",
    "domain",
    "host",
    "range",
    "mobile",
    "cube",
    "server",
    "cloud",
    "wifi",
    "database",
    "container",
    "key",
    "lock",
    "code",
    "terminal",
    "chip",
    "mail",
    "user",
    "tree",
    "perimeter",
    "shield",
    "layers",
    "bolt",
    "beaker",
    "doc",
    "doc-lock",
    "doc-pen",
    "doc-target",
    "doc-seal",
    "clip",
    "eye",
    "magnifier",
    "network",
    "picture",
    "puzzle",
    "chain",
    "pwn",
    "reverse",
    "bug",
    "flag",
    "briefcase",
    "bucket",
    "router",
    "firewall",
    "desktop",
    "laptop",
    "printer",
    "camera",
    "usb",
    "antenna",
    "factory",
    "card",
    "cart",
    "bank",
    "fingerprint",
    "qr",
    "cert",
    "token",
    "git",
    "package",
    "sitemap",
    "vm",
    "phone",
    "car",
    "watch",
    "home",
    "cookie",
    "skull",
    "ghost",
    "crown",
    "target",
    "siren",
    "scroll",
    "robot",
    "satellite",
    "dna",
)
# Perfil de un servicio: cambia ejemplos del alcance, herramientas sugeridas y datos propios.
PROFILES = ("web", "api", "movil", "infra_ext", "infra_int", "ad", "cloud", "wifi", "general")
DEFAULTS = {
    "service": ("shield", "#8d8d96"),
    "doc_type": ("doc", "#8d8d96"),
    "asset_type": ("cube", "#8d8d96"),
    "env": ("layers", "#8d8d96"),
    "platform": ("beaker", "#8794c4"),
    "ctf_category": ("puzzle", "#8d8d96"),
}
DOC_GROUPS = ("legal", "anexo", "otro")
PLATFORM_GROUPS = ("bugbounty", "practica")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
USAGE = {
    "doc_type": ("documents", "kind", "documento"),
    "asset_type": ("scope_items", "kind", "activo"),
    "ctf_category": ("challenges", "category", "reto"),
}


class CatalogError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def _check_kind(kind: str) -> None:
    if kind not in KINDS:
        raise CatalogError("Catálogo no válido.", 404)


def _out(r: dict) -> dict:
    r["required"] = bool(r["required"])
    r["expires"] = bool(r["expires"])
    r["builtin"] = bool(r.get("builtin"))
    return r


def items(con, kind: str) -> list[dict]:
    return [
        _out(r)
        for r in db.rows(
            con.execute("SELECT * FROM catalog WHERE kind = ? ORDER BY position, name", (kind,))
        )
    ]


def _usage(con, kind: str, item: dict) -> int:
    """Cuántas veces se usa cada elemento, para mostrarlo y evitar borrados accidentales."""
    q = {
        "doc_type": ("SELECT count(*) FROM documents WHERE kind = ?", item["id"]),
        "asset_type": ("SELECT count(*) FROM scope_items WHERE kind = ?", item["id"]),
        "service": ("SELECT count(*) FROM projects WHERE service = ?", item["name"]),
        "env": ("SELECT count(*) FROM scope_items WHERE env = ?", item["name"]),
        "platform": ("SELECT count(*) FROM projects WHERE platform = ?", item["name"]),
        "ctf_category": ("SELECT count(*) FROM challenges WHERE category = ?", item["id"]),
    }[kind]
    return con.execute(q[0], (q[1],)).fetchone()[0]


def all_items(vault: "Vault") -> dict:
    with vault.conn() as con:
        out = {}
        for k in KINDS:
            out[k] = items(con, k)
            for it in out[k]:
                it["uses"] = _usage(con, k, it)
        return out


def exists(con, kind: str, item_id: str) -> bool:
    return bool(
        con.execute("SELECT 1 FROM catalog WHERE kind = ? AND id = ?", (kind, item_id)).fetchone()
    )


def _builtin(con, kind: str, item_id: str) -> bool:
    r = con.execute(
        "SELECT builtin FROM catalog WHERE kind = ? AND id = ?", (kind, item_id)
    ).fetchone()
    return bool(r and r[0])


def profile_of(con, service_name: str) -> str:
    r = con.execute(
        "SELECT grp FROM catalog WHERE kind = 'service' AND name = ?", (service_name or "",)
    ).fetchone()
    return r[0] if r and r[0] in PROFILES else "general"


def _clean(kind: str, data: dict) -> dict:
    out = {}
    if "name" in data:
        name = re.sub(r"\s+", " ", str(data["name"] or "")).strip()
        if not name:
            raise CatalogError("Escribe un nombre.")
        if len(name) > 80:
            raise CatalogError("El nombre es demasiado largo (máximo 80 caracteres).")
        out["name"] = name
    if "color" in data and kind != "platform":
        if not COLOR_RE.match(str(data["color"] or "")):
            raise CatalogError("Color no válido.")
        out["color"] = data["color"].lower()
    if "icon" in data and kind != "platform":
        if data["icon"] not in ICONS:
            raise CatalogError("Ícono no válido.")
        out["icon"] = data["icon"]
    if kind == "service" and "grp" in data:
        if data["grp"] not in PROFILES:
            raise CatalogError("Tipo de servicio no válido.")
        out["grp"] = data["grp"]
    if kind == "platform" and "grp" in data:
        if data["grp"] not in PLATFORM_GROUPS:
            raise CatalogError("Grupo no válido.")
        out["grp"] = data["grp"]
    if kind == "doc_type":
        if "grp" in data:
            if data["grp"] not in DOC_GROUPS:
                raise CatalogError("Grupo no válido.")
            out["grp"] = data["grp"]
        for flag in ("required", "expires"):
            if flag in data:
                out[flag] = 1 if data[flag] else 0
    return out


def _unique(con, kind: str, name: str, skip: str | None = None) -> None:
    for rid, rname in con.execute("SELECT id, name FROM catalog WHERE kind = ?", (kind,)):
        if rid != skip and rname.casefold() == name.casefold():
            raise CatalogError(f"Ya existe «{rname}».", 409)


def create(vault: "Vault", kind: str, data: dict) -> dict:
    _check_kind(kind)
    fields = _clean(kind, data)
    if "name" not in fields:
        raise CatalogError("Escribe un nombre.")
    with vault.conn() as con:
        _unique(con, kind, fields["name"])
        pos = con.execute(
            "SELECT coalesce(max(position), 0) + 1 FROM catalog WHERE kind = ?", (kind,)
        ).fetchone()[0]
        row = {
            "id": uuid.uuid4().hex[:12],
            "kind": kind,
            "grp": {"doc_type": "otro", "platform": "practica", "service": "general"}.get(kind, ""),
            "icon": DEFAULTS[kind][0],
            "color": DEFAULTS[kind][1],
            "builtin": 0,
            "required": 0,
            "expires": 0,
            "position": pos,
            **fields,
        }
        row.update(fields)
        if kind == "platform":
            row["icon"], row["color"] = (
                ("bug", "#bea27a") if row["grp"] == "bugbounty" else ("beaker", "#8794c4")
            )
        con.execute(
            "INSERT INTO catalog(id, kind, name, color, grp, required, expires, position, icon, "
            "builtin) VALUES(:id, :kind, :name, :color, :grp, :required, :expires, :position, "
            ":icon, :builtin)",
            row,
        )
        return _out(row)


def update(vault: "Vault", kind: str, item_id: str, data: dict) -> dict:
    _check_kind(kind)
    fields = _clean(kind, data)
    with vault.conn() as con:
        if not exists(con, kind, item_id):
            raise CatalogError("Elemento no encontrado.", 404)
        if _builtin(con, kind, item_id):
            # Los de fábrica quedan fijos: solo se ajusta si un documento es obligatorio o vence.
            fields = {k: v for k, v in fields.items() if k in ("required", "expires")}
        if kind == "platform" and "grp" in fields:
            fields["icon"], fields["color"] = (
                ("bug", "#bea27a") if fields["grp"] == "bugbounty" else ("beaker", "#8794c4")
            )
        if "name" in fields:
            _unique(con, kind, fields["name"], skip=item_id)
        if fields:
            old = db.row(
                con.execute("SELECT name FROM catalog WHERE kind = ? AND id = ?", (kind, item_id))
            )
            sets = ", ".join(f"{k} = :{k}" for k in fields)
            con.execute(
                f"UPDATE catalog SET {sets} WHERE kind = :kind AND id = :id",  # noqa: S608
                {**fields, "kind": kind, "id": item_id},
            )
            # Servicios y entornos se guardan por nombre: al renombrar, se actualizan sus usos.
            if "name" in fields and old["name"] != fields["name"]:
                if kind == "service":
                    con.execute(
                        "UPDATE projects SET service = ? WHERE service = ?",
                        (fields["name"], old["name"]),
                    )
                elif kind == "platform":
                    con.execute(
                        "UPDATE projects SET platform = ? WHERE platform = ?",
                        (fields["name"], old["name"]),
                    )
                elif kind == "env":
                    con.execute(
                        "UPDATE scope_items SET env = ? WHERE env = ?",
                        (fields["name"], old["name"]),
                    )
        r = db.row(con.execute("SELECT * FROM catalog WHERE kind = ? AND id = ?", (kind, item_id)))
        return _out(r)


def delete(vault: "Vault", kind: str, item_id: str) -> None:
    _check_kind(kind)
    with vault.conn() as con:
        if not exists(con, kind, item_id):
            raise CatalogError("Elemento no encontrado.", 404)
        if _builtin(con, kind, item_id):
            raise CatalogError("Los elementos de fábrica no se pueden eliminar.", 409)
        if kind in USAGE:
            table, col, noun = USAGE[kind]
            n = con.execute(
                f"SELECT count(*) FROM {table} WHERE {col} = ?",  # noqa: S608
                (item_id,),
            ).fetchone()[0]
            if n:
                raise CatalogError(
                    f"Está en uso en {n} {noun}{'s' if n > 1 else ''}. "
                    "Cámbialos de tipo antes de eliminarlo.",
                    409,
                )
        con.execute("DELETE FROM catalog WHERE kind = ? AND id = ?", (kind, item_id))


def reorder(vault: "Vault", kind: str, ids: list[str]) -> list[dict]:
    _check_kind(kind)
    with vault.conn() as con:
        for i, item_id in enumerate(ids):
            con.execute(
                "UPDATE catalog SET position = ? WHERE kind = ? AND id = ?", (i + 1, kind, item_id)
            )
        return items(con, kind)
