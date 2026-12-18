"""Primitivas criptográficas de Reves.

- Argon2id para la contraseña maestra y el PIN.
- HKDF-SHA256 para la clave de recuperación.
- AES-256-GCM para envolver la llave de datos (DEK).
"""

import base64
import os
import secrets
from dataclasses import dataclass

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

KEY_LEN = 32
RECOVERY_BYTES = 20  # 160 bits -> 32 caracteres base32 -> 8 grupos de 4


class CryptoError(Exception):
    """Llave incorrecta o datos alterados."""


@dataclass(frozen=True)
class KdfParams:
    m_kib: int = 65536
    t: int = 3
    p: int = 4

    def as_dict(self) -> dict:
        return {"alg": "argon2id", "m_kib": self.m_kib, "t": self.t, "p": self.p}

    @classmethod
    def from_dict(cls, d: dict) -> "KdfParams":
        if d.get("alg") != "argon2id":
            raise CryptoError("KDF no soportado")
        return cls(m_kib=int(d["m_kib"]), t=int(d["t"]), p=int(d["p"]))


# Parámetros del PIN: más ligeros, porque el PIN solo protege una llave que vive en memoria.
PIN_KDF = KdfParams(m_kib=19456, t=2, p=1)


def b64e(b: bytes) -> str:
    return base64.b64encode(b).decode()


def b64d(s: str) -> bytes:
    return base64.b64decode(s.encode(), validate=True)


def new_key() -> bytearray:
    return bytearray(os.urandom(KEY_LEN))


def new_salt() -> bytes:
    return os.urandom(16)


def argon2id(secret: str, salt: bytes, params: KdfParams) -> bytes:
    return hash_secret_raw(
        secret.encode("utf-8"), salt, params.t, params.m_kib, params.p, KEY_LEN, Type.ID
    )


def hkdf(material: bytes, salt: bytes, info: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=KEY_LEN, salt=salt, info=info).derive(material)


def wrap(kek: bytes, key: bytes | bytearray, aad: bytes) -> dict:
    nonce = os.urandom(12)
    ct = AESGCM(kek).encrypt(nonce, bytes(key), aad)
    return {"nonce": b64e(nonce), "ct": b64e(ct)}


def unwrap(kek: bytes, blob: dict, aad: bytes) -> bytearray:
    try:
        return bytearray(AESGCM(kek).decrypt(b64d(blob["nonce"]), b64d(blob["ct"]), aad))
    except (InvalidTag, KeyError, ValueError) as exc:
        raise CryptoError("llave incorrecta") from exc


def zero(buf: bytearray | None) -> None:
    """Sobrescribe una llave en memoria (lo mejor que permite Python)."""
    if buf is not None:
        for i in range(len(buf)):
            buf[i] = 0


# --- Clave de recuperación -------------------------------------------------

_B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def new_recovery_code() -> tuple[str, bytes]:
    raw = secrets.token_bytes(RECOVERY_BYTES)
    text = base64.b32encode(raw).decode()
    return "-".join(text[i : i + 4] for i in range(0, len(text), 4)), raw


def parse_recovery_code(code: str) -> bytes:
    clean = "".join(ch for ch in code.upper() if ch.isalnum())
    clean = clean.replace("0", "O").replace("1", "I").replace("8", "B")
    if len(clean) != 32 or any(ch not in _B32 for ch in clean):
        raise CryptoError("clave de recuperación con formato inválido")
    return base64.b32decode(clean)
