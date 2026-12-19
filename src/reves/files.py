"""Archivos adjuntos cifrados (documentos, evidencias, plantillas).

Formato de cada blob en disco:
    b"RVB1" | prefijo de nonce (8 bytes) | bloques
Cada bloque: longitud (4 bytes, big endian) | texto cifrado AES-256-GCM
El nonce de cada bloque es prefijo + número de bloque (4 bytes). El dato autenticado
incluye el id del archivo, el número de bloque y si es el último, así nadie puede
reordenar, cortar ni mezclar bloques entre archivos.
"""

import hashlib
import io
import mimetypes
import os
import re
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from reves import db, storage

if TYPE_CHECKING:
    from reves.vault import Vault

MAGIC = b"RVB1"
CHUNK = 1024 * 1024
MAX_SIZE = 500 * 1024 * 1024


class FileError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_name(name: str) -> str:
    name = os.path.basename(name.replace("\\", "/")).strip()
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)[:180]
    return name or "archivo"


def sniff(head: bytes, name: str) -> str:
    """Tipo por contenido para imágenes (no depende de la extensión ni del registro de Windows)."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    guess = mimetypes.guess_type(name)[0] or "application/octet-stream"
    # Una extensión de imagen sin el contenido de una imagen no se trata como imagen.
    return "application/octet-stream" if guess.startswith("image/") else guess


def blob_path(vault: "Vault", file_id: str) -> Path:
    return vault.dir / "blobs" / file_id[:2] / f"{file_id}.bin"


def _aad(file_id: str, index: int, final: bool) -> bytes:
    return f"reves:file:{file_id}:{index}:{int(final)}".encode()


async def save_stream(vault: "Vault", name: str, stream: AsyncIterator[bytes]) -> dict:
    """Cifra un archivo mientras llega, sin guardarlo nunca en claro."""
    file_id = uuid.uuid4().hex
    key = vault.file_key(file_id)
    aes = AESGCM(key)
    prefix = os.urandom(8)
    path = blob_path(vault, file_id)
    storage.ensure_private_dir(path.parent.parent)
    storage.ensure_private_dir(path.parent)
    digest = hashlib.sha256()
    size = 0
    index = 0
    buf = bytearray()
    head = b""
    tmp = path.with_suffix(".part")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | storage.BINARY, 0o600)
    try:

        def write_chunk(data: bytes, final: bool) -> None:
            nonlocal index
            ct = aes.encrypt(prefix + index.to_bytes(4, "big"), data, _aad(file_id, index, final))
            os.write(fd, len(ct).to_bytes(4, "big") + ct)
            index += 1

        os.write(fd, MAGIC + prefix)
        async for part in stream:
            size += len(part)
            if size > MAX_SIZE:
                raise FileError("El archivo supera el límite de 500 MB.", 413)
            digest.update(part)
            if len(head) < 16:
                head += part[: 16 - len(head)]
            buf += part
            while len(buf) > CHUNK:
                write_chunk(bytes(buf[:CHUNK]), False)
                del buf[:CHUNK]
        if size == 0:
            raise FileError("El archivo está vacío.")
        write_chunk(bytes(buf), True)
        os.fsync(fd)
    except BaseException:
        os.close(fd)
        tmp.unlink(missing_ok=True)
        raise
    os.close(fd)
    os.replace(tmp, path)
    name = clean_name(name)
    mime = sniff(head, name)
    meta = {
        "id": file_id,
        "name": name,
        "mime": mime,
        "size": size,
        "sha256": digest.hexdigest(),
        "created_at": now(),
    }
    with vault.conn() as con:
        con.execute(
            "INSERT INTO files(id, name, mime, size, sha256, created_at) "
            "VALUES(:id, :name, :mime, :size, :sha256, :created_at)",
            meta,
        )
    return meta


def get_meta(vault: "Vault", file_id: str) -> dict:
    with vault.conn() as con:
        meta = db.row(con.execute("SELECT * FROM files WHERE id = ?", (file_id,)))
    if not meta:
        raise FileError("Archivo no encontrado.", 404)
    return meta


def _decrypt_all(aes: AESGCM, file_id: str, data: bytes) -> bool:
    try:
        for _ in _chunks(aes, file_id, io.BytesIO(data)):
            pass
        return True
    except FileError:
        return False


def repair_text_mode(vault: "Vault") -> int:
    """Repara blobs guardados en modo texto por versiones anteriores en Windows.

    Ese error solo agregó un \r antes de cada \n, así que quitarlo devuelve el original
    exacto. Se confirma descifrando todo con AES-GCM antes de reemplazar el archivo.
    """
    fixed = 0
    blobs = vault.dir / "blobs"
    if not blobs.is_dir():
        return 0
    for path in blobs.rglob("*.bin"):
        file_id = path.stem
        aes = AESGCM(vault.file_key(file_id))
        data = path.read_bytes()
        if b"\r\n" not in data or _decrypt_all(aes, file_id, data):
            continue
        fixed_data = data.replace(b"\r\n", b"\n")
        if _decrypt_all(aes, file_id, fixed_data):
            storage.write_private(path, fixed_data)
            fixed += 1
    return fixed


def _chunks(aes: AESGCM, file_id: str, fh) -> Iterator[bytes]:
    if fh.read(4) != MAGIC:
        raise FileError("Archivo dañado.", 500)
    prefix = fh.read(8)
    index = 0
    header = fh.read(4)
    while header:
        ct = fh.read(int.from_bytes(header, "big"))
        header = fh.read(4)
        final = not header
        try:
            yield aes.decrypt(prefix + index.to_bytes(4, "big"), ct, _aad(file_id, index, final))
        except InvalidTag:
            raise FileError("El archivo fue alterado o está dañado.", 500) from None
        index += 1


def read_stream(vault: "Vault", file_id: str) -> Iterator[bytes]:
    """Descifra al vuelo, bloque por bloque. Falla si el archivo fue alterado."""
    aes = AESGCM(vault.file_key(file_id))
    with open(blob_path(vault, file_id), "rb") as fh:
        yield from _chunks(aes, file_id, fh)


def delete(vault: "Vault", con, file_id: str) -> None:
    con.execute("DELETE FROM files WHERE id = ?", (file_id,))
    blob_path(vault, file_id).unlink(missing_ok=True)
