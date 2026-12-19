"""Respaldos .reves: un archivo que agrupa la bóveda ya cifrada.

Contenido del zip:
    manifest.json   formato, fecha y sha256 de cada parte
    vault.json      cabecera de la bóveda
    reves.db        base de datos cifrada
    blobs/...       archivos cifrados (desde la parte 2)
"""

import hashlib
import io
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from reves import config, db, storage

if TYPE_CHECKING:
    from reves.vault import Vault

AUTO_RE = re.compile(r"^auto-(\d{8})-(\d{6})\.reves$")


def backups_dir(vault: "Vault") -> Path:
    return vault.dir / "backups"


def _parts(vault: "Vault") -> list[tuple[str, Path]]:
    parts = [("vault.json", vault.header_path), ("reves.db", vault.db_path)]
    blobs = vault.dir / "blobs"
    if blobs.is_dir():
        parts += [
            (f"blobs/{p.relative_to(blobs).as_posix()}", p)
            for p in sorted(blobs.rglob("*"))
            if p.is_file()
        ]
    return parts


def build(vault: "Vault") -> bytes:
    """Arma el respaldo en memoria. La base no tiene transacciones abiertas entre peticiones."""
    buf = io.BytesIO()
    manifest = {
        "format": "reves-backup",
        "version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "files": {},
    }
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for name, path in _parts(vault):
            data = path.read_bytes()
            manifest["files"][name] = hashlib.sha256(data).hexdigest()
            zf.writestr(name, data)
        zf.writestr("manifest.json", json.dumps(manifest, indent=2))
    return buf.getvalue()


def verify(data: bytes) -> dict:
    """Comprueba que un .reves esté completo y sin daños."""
    try:
        return _verify(data)
    except (ValueError, zipfile.BadZipFile, KeyError):
        # Respaldos que versiones anteriores escribieron en modo texto en Windows.
        if b"\r\n" in data:
            return _verify(data.replace(b"\r\n", b"\n"))
        raise


def repair_text_mode(vault: "Vault") -> int:
    """Corrige en disco los respaldos dañados por el modo texto de Windows."""
    d = backups_dir(vault)
    fixed = 0
    if not d.is_dir():
        return 0
    for p in d.glob("*.reves"):
        data = p.read_bytes()
        try:
            _verify(data)
            continue
        except (ValueError, zipfile.BadZipFile, KeyError):
            pass
        repaired = data.replace(b"\r\n", b"\n")
        try:
            _verify(repaired)
        except (ValueError, zipfile.BadZipFile, KeyError):
            continue
        storage.write_private(p, repaired)
        fixed += 1
    return fixed


def _verify(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        manifest = json.loads(zf.read("manifest.json"))
        if manifest.get("format") != "reves-backup":
            raise ValueError("no es un respaldo de Reves")
        for name, digest in manifest["files"].items():
            if hashlib.sha256(zf.read(name)).hexdigest() != digest:
                raise ValueError(f"respaldo dañado: {name}")
    return manifest


def list_auto(vault: "Vault") -> list[dict]:
    d = backups_dir(vault)
    if not d.is_dir():
        return []
    out = []
    for p in sorted(d.iterdir(), reverse=True):
        m = AUTO_RE.match(p.name)
        if m:
            when = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
            out.append(
                {
                    "name": p.name,
                    "created_at": when.isoformat(timespec="minutes"),
                    "size": p.stat().st_size,
                }
            )
    return out


def create_auto(vault: "Vault") -> Path:
    d = backups_dir(vault)
    storage.ensure_private_dir(d)
    path = d / f"auto-{datetime.now():%Y%m%d-%H%M%S}.reves"
    storage.write_private(path, build(vault))
    keep = vault.setting_int("backups_keep", config.DEFAULT_BACKUPS_KEEP)
    for old in list_auto(vault)[keep:]:
        (d / old["name"]).unlink(missing_ok=True)
    return path


def create_named(vault: "Vault", label: str) -> Path:
    """Copia que no entra en la rotación automática (por ejemplo, antes de migrar)."""
    d = backups_dir(vault)
    storage.ensure_private_dir(d)
    path = d / f"{label}-{datetime.now():%Y%m%d-%H%M%S}.reves"
    storage.write_private(path, build(vault))
    return path


def repair_once(vault: "Vault") -> None:
    """Una sola vez por bóveda: repara archivos escritos en modo texto (Windows)."""
    con = vault._con
    if con is None or db.get_setting(con, "repair_crlf") == "1":
        return
    try:
        from reves import files

        n = files.repair_text_mode(vault) + repair_text_mode(vault)
        db.set_setting(con, "repair_crlf", "1")
        if n:
            db.audit(con, "repair_crlf", str(n))
    except OSError:
        pass


def auto_backup_if_due(vault: "Vault") -> None:
    """Primera apertura de cada día: guarda una copia automática."""
    today = f"{datetime.now():%Y%m%d}"
    if any(b["name"].startswith(f"auto-{today}") for b in list_auto(vault)):
        return
    try:
        create_auto(vault)
        if vault._con is not None:
            db.audit(vault._con, "backup_auto")
    except OSError:
        # Un fallo del respaldo nunca debe impedir abrir la bóveda.
        pass
