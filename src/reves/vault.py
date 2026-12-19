"""La bóveda de Reves: creación, desbloqueo, PIN, bloqueo y recuperación.

Estados:
    none        no existe bóveda en la carpeta de datos
    closed      bóveda cerrada: pide contraseña maestra o clave de recuperación
    pin_locked  bloqueada por inactividad: basta el PIN
    unlocked    abierta
"""

import contextlib
import secrets
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from reves import backups, config, crypto, db, storage
from reves.crypto import CryptoError, KdfParams
from reves.db import DatabaseError

VAULT_FORMAT = "reves-vault"
VAULT_VERSION = 1
AAD_PASS = b"reves:v1:dek:password"
AAD_REC = b"reves:v1:dek:recovery"
AAD_PIN = b"reves:v1:dek:pin"
REC_INFO = b"reves recovery v1"


class VaultError(Exception):
    """Error que se muestra al usuario tal cual."""

    def __init__(self, message: str, status: int = 400, retry_after: float | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.retry_after = retry_after


def check_password(pw: str) -> None:
    if len(pw) < config.MIN_PASSWORD_LENGTH:
        raise VaultError(
            f"La contraseña maestra debe tener al menos {config.MIN_PASSWORD_LENGTH} caracteres."
        )


def check_pin(pin: str) -> None:
    if len(pin) != config.PIN_LENGTH or not pin.isdigit():
        raise VaultError(f"El PIN debe tener {config.PIN_LENGTH} dígitos.")
    if len(set(pin)) == 1 or pin in "0123456789" or pin in "9876543210":
        raise VaultError("Ese PIN es demasiado fácil de adivinar.")


class Vault:
    def __init__(
        self,
        data_dir: Path,
        kdf: KdfParams | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.dir = Path(data_dir)
        self.kdf = kdf or KdfParams()
        self.pin_kdf = crypto.PIN_KDF if kdf is None else kdf
        self.clock = clock
        self._lock = threading.RLock()
        self._dek: bytearray | None = None
        self._con = None
        self._pin_wrapped: dict | None = None
        self._pin_salt: bytes | None = None
        self._pin_fails = 0
        self._pass_fails = 0
        self._next_pass_at = 0.0
        self._master_at = 0.0
        self._last_activity = 0.0
        self._sessions: dict[str, str] = {}  # cookie -> token CSRF
        self._instance = storage.InstanceLock(self.dir / "reves.lock")

    # --- rutas -----------------------------------------------------------
    @property
    def header_path(self) -> Path:
        return self.dir / "vault.json"

    @property
    def db_path(self) -> Path:
        return self.dir / "reves.db"

    # --- estado ----------------------------------------------------------
    @property
    def state(self) -> str:
        if self._con is not None:
            return "unlocked"
        if self._pin_wrapped is not None:
            return "pin_locked"
        return "closed" if self.header_path.exists() else "none"

    def setting_int(self, key: str, default: int) -> int:
        if self._con is None:
            return default
        return int(db.get_setting(self._con, key, str(default)))

    def status(self) -> dict:
        with self._lock:
            out = {"state": self.state, "data_dir": str(self.dir)}
            if self.state == "pin_locked":
                out["pin_attempts_left"] = config.PIN_MAX_ATTEMPTS - self._pin_fails
            return out

    def acquire_instance(self) -> bool:
        storage.ensure_private_dir(self.dir)
        return self._instance.acquire()

    # --- sesiones del navegador -------------------------------------------
    def new_session(self) -> tuple[str, str]:
        cookie, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self._sessions[cookie] = csrf
        return cookie, csrf

    def csrf_for(self, cookie: str | None) -> str | None:
        return self._sessions.get(cookie) if cookie else None

    # --- crear -----------------------------------------------------------
    def create(self, password: str, pin: str) -> str:
        with self._lock:
            if self.state != "none":
                raise VaultError("Ya existe una bóveda en esta carpeta.", 409)
            check_password(password)
            check_pin(pin)
            storage.ensure_private_dir(self.dir)
            dek = crypto.new_key()
            code, raw = crypto.new_recovery_code()
            salt_pass, salt_rec = crypto.new_salt(), crypto.new_salt()
            header = {
                "format": VAULT_FORMAT,
                "version": VAULT_VERSION,
                "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "kdf": {**self.kdf.as_dict(), "salt": crypto.b64e(salt_pass)},
                "recovery": {"alg": "hkdf-sha256", "salt": crypto.b64e(salt_rec)},
                "wrapped_dek_pass": crypto.wrap(
                    crypto.argon2id(password, salt_pass, self.kdf), dek, AAD_PASS
                ),
                "wrapped_dek_recovery": crypto.wrap(
                    crypto.hkdf(raw, salt_rec, REC_INFO), dek, AAD_REC
                ),
            }
            con = self._db(dek)
            db.set_setting(con, "pin", pin)
            db.set_setting(con, "idle_minutes", str(config.DEFAULT_IDLE_MINUTES))
            db.set_setting(con, "master_hours", str(config.DEFAULT_MASTER_HOURS))
            db.set_setting(con, "backups_keep", str(config.DEFAULT_BACKUPS_KEEP))
            db.audit(con, "vault_created")
            storage.write_json(self.header_path, header)
            self._open(dek, con, master=True)
            return code

    # --- desbloquear -----------------------------------------------------
    def unlock_password(self, password: str) -> None:
        with self._lock:
            if self.state == "none":
                raise VaultError("Todavía no existe una bóveda.", 409)
            wait = self._next_pass_at - self.clock()
            if wait > 0:
                raise VaultError(
                    "Demasiados intentos. Espera unos segundos.", 429, retry_after=round(wait, 1)
                )
            header = storage.read_json(self.header_path)
            kdf = KdfParams.from_dict(header["kdf"])
            kek = crypto.argon2id(password, crypto.b64d(header["kdf"]["salt"]), kdf)
            try:
                dek = crypto.unwrap(kek, header["wrapped_dek_pass"], AAD_PASS)
            except CryptoError:
                self._pass_fails += 1
                self._next_pass_at = self.clock() + min(2 ** (self._pass_fails - 1), 60)
                raise VaultError("Contraseña incorrecta.", 401) from None
            self._pass_fails = 0
            self._next_pass_at = 0.0
            if self.state == "unlocked":
                # Otro navegador o pestaña sin sesión: se verifica igual la contraseña.
                crypto.zero(dek)
                self._master_at = self._last_activity = self.clock()
                return
            self._open(dek, self._db(dek), master=True)
            db.audit(self._con, "unlock_password")

    def unlock_pin(self, pin: str) -> None:
        with self._lock:
            if self.state != "pin_locked":
                raise VaultError("El PIN no está disponible: usa la contraseña maestra.", 409)
            kek = crypto.argon2id(pin, self._pin_salt, self.pin_kdf)
            try:
                dek = crypto.unwrap(kek, self._pin_wrapped, AAD_PIN)
            except CryptoError:
                self._pin_fails += 1
                left = config.PIN_MAX_ATTEMPTS - self._pin_fails
                if left <= 0:
                    self.close()
                    raise VaultError(
                        "Demasiados intentos de PIN. Usa tu contraseña maestra.", 401
                    ) from None
                raise VaultError(f"PIN incorrecto. Te quedan {left} intentos.", 401) from None
            self._open(dek, self._db(dek), master=False)
            db.audit(self._con, "unlock_pin")

    def recover(self, code: str, new_password: str) -> None:
        with self._lock:
            if self.state == "none":
                raise VaultError("Todavía no existe una bóveda.", 409)
            check_password(new_password)
            wait = self._next_pass_at - self.clock()
            if wait > 0:
                raise VaultError(
                    "Demasiados intentos. Espera unos segundos.", 429, retry_after=round(wait, 1)
                )
            header = storage.read_json(self.header_path)
            try:
                raw = crypto.parse_recovery_code(code)
                kek = crypto.hkdf(raw, crypto.b64d(header["recovery"]["salt"]), REC_INFO)
                dek = crypto.unwrap(kek, header["wrapped_dek_recovery"], AAD_REC)
            except CryptoError:
                self._pass_fails += 1
                self._next_pass_at = self.clock() + min(2 ** (self._pass_fails - 1), 60)
                raise VaultError("Clave de recuperación incorrecta.", 401) from None
            self._pass_fails = 0
            self._rewrap_password(header, dek, new_password)
            self._open(dek, self._db(dek), master=True)
            db.audit(self._con, "recovered")

    def _db(self, dek: bytearray):
        def premigrate(version: int) -> None:
            with contextlib.suppress(OSError):
                backups.create_named(self, f"antes-de-v{version + 1}")

        try:
            return db.open_db(self.db_path, dek, before_migrate=premigrate)
        except DatabaseError:
            raise VaultError("No se pudo abrir la base de datos de la bóveda.", 500) from None

    @contextlib.contextmanager
    def conn(self):
        """Conexión a la base, con el candado de la bóveda tomado."""
        with self._lock:
            con = self.require_open()
            yield con

    def file_key(self, file_id: str) -> bytes:
        if self._dek is None:
            raise VaultError("La bóveda está bloqueada.", 423)
        return crypto.hkdf(bytes(self._dek), file_id.encode(), b"reves file v1")

    def _open(self, dek: bytearray, con, master: bool) -> None:
        if self._dek is not None and self._dek is not dek:
            crypto.zero(self._dek)
        self._dek, self._con = dek, con
        self._pin_wrapped = self._pin_salt = None
        self._pin_fails = 0
        now = self.clock()
        self._last_activity = now
        if master:
            self._master_at = now
        backups.repair_once(self)
        backups.auto_backup_if_due(self)

    # --- bloquear y cerrar -------------------------------------------------
    def lock(self) -> None:
        """Bloqueo con PIN: la DEK queda solo envuelta con el PIN, en memoria."""
        with self._lock:
            if self.state != "unlocked":
                return
            pin = db.get_setting(self._con, "pin")
            db.audit(self._con, "locked")
            self._pin_salt = crypto.new_salt()
            kek = crypto.argon2id(pin, self._pin_salt, self.pin_kdf)
            self._pin_wrapped = crypto.wrap(kek, self._dek, AAD_PIN)
            self._pin_fails = 0
            self._close_db()

    def close(self) -> None:
        """Cierre total: hace falta la contraseña maestra."""
        with self._lock:
            self._close_db()
            self._pin_wrapped = self._pin_salt = None
            self._pin_fails = 0
            self._sessions.clear()

    def _close_db(self) -> None:
        if self._con is not None:
            self._con.close()
            self._con = None
        crypto.zero(self._dek)
        self._dek = None

    def touch(self) -> None:
        with self._lock:
            if self.state == "unlocked":
                self._last_activity = self.clock()

    def tick(self) -> None:
        """Se llama periódicamente: aplica el autobloqueo y el límite de horas."""
        with self._lock:
            now = self.clock()
            state = self.state
            if state in ("unlocked", "pin_locked"):
                hours = self._master_hours_cached
                if now - self._master_at >= hours * 3600:
                    self.close()
                    return
            if state == "unlocked":
                idle = self.setting_int("idle_minutes", config.DEFAULT_IDLE_MINUTES)
                if now - self._last_activity >= idle * 60:
                    self.lock()

    @property
    def _master_hours_cached(self) -> int:
        if self._con is not None:
            self._master_hours = self.setting_int("master_hours", config.DEFAULT_MASTER_HOURS)
        return getattr(self, "_master_hours", config.DEFAULT_MASTER_HOURS)

    # --- ajustes de seguridad (requieren bóveda abierta) -------------------
    def require_open(self):
        if self._con is None:
            raise VaultError("La bóveda está bloqueada.", 423)
        return self._con

    def verify_password(self, password: str) -> dict:
        header = storage.read_json(self.header_path)
        kdf = KdfParams.from_dict(header["kdf"])
        kek = crypto.argon2id(password, crypto.b64d(header["kdf"]["salt"]), kdf)
        try:
            crypto.zero(crypto.unwrap(kek, header["wrapped_dek_pass"], AAD_PASS))
        except CryptoError:
            raise VaultError("La contraseña actual no es correcta.", 401) from None
        return header

    def _rewrap_password(self, header: dict, dek: bytearray, new_password: str) -> None:
        salt = crypto.new_salt()
        header["kdf"] = {**self.kdf.as_dict(), "salt": crypto.b64e(salt)}
        header["wrapped_dek_pass"] = crypto.wrap(
            crypto.argon2id(new_password, salt, self.kdf), dek, AAD_PASS
        )
        storage.write_json(self.header_path, header)

    def change_password(self, current: str, new: str) -> None:
        with self._lock:
            con = self.require_open()
            check_password(new)
            header = self.verify_password(current)
            self._rewrap_password(header, self._dek, new)
            db.audit(con, "password_changed")

    def change_pin(self, password: str, new_pin: str) -> None:
        with self._lock:
            con = self.require_open()
            check_pin(new_pin)
            self.verify_password(password)
            db.set_setting(con, "pin", new_pin)
            db.audit(con, "pin_changed")

    def new_recovery_code(self, password: str) -> str:
        with self._lock:
            con = self.require_open()
            header = self.verify_password(password)
            code, raw = crypto.new_recovery_code()
            salt = crypto.new_salt()
            header["recovery"] = {"alg": "hkdf-sha256", "salt": crypto.b64e(salt)}
            header["wrapped_dek_recovery"] = crypto.wrap(
                crypto.hkdf(raw, salt, REC_INFO), self._dek, AAD_REC
            )
            storage.write_json(self.header_path, header)
            db.audit(con, "recovery_regenerated")
            return code

    def security_summary(self) -> dict:
        """Fechas de los últimos cambios de seguridad, desde el registro de eventos."""
        with self._lock:
            con = self.require_open()

            def last(*kinds: str) -> str | None:
                marks = ",".join("?" * len(kinds))
                row = con.execute(
                    f"SELECT max(ts) FROM audit_events WHERE kind IN ({marks})",  # noqa: S608
                    kinds,
                ).fetchone()
                return row[0] if row else None

            return {
                "password": last("vault_created", "password_changed", "recovered"),
                "pin": last("vault_created", "pin_changed"),
                "recovery": last("vault_created", "recovery_regenerated"),
            }

    def get_settings(self) -> dict:
        with self._lock:
            self.require_open()
            return {
                "idle_minutes": self.setting_int("idle_minutes", config.DEFAULT_IDLE_MINUTES),
                "master_hours": self.setting_int("master_hours", config.DEFAULT_MASTER_HOURS),
                "backups_keep": self.setting_int("backups_keep", config.DEFAULT_BACKUPS_KEEP),
                "retest_default": self.setting_int("retest_default", 1),
                "retest_days": self.setting_int("retest_days", 30),
            }

    def update_settings(self, values: dict) -> dict:
        limits = {
            "idle_minutes": (5, 240),
            "master_hours": (1, 24),
            "backups_keep": (1, 30),
            "retest_default": (0, 1),
            "retest_days": (1, 365),
        }
        with self._lock:
            con = self.require_open()
            for key, (lo, hi) in limits.items():
                if key in values and values[key] is not None:
                    v = int(values[key])
                    if not lo <= v <= hi:
                        raise VaultError(f"Valor fuera de rango para {key}: {lo} a {hi}.")
                    db.set_setting(con, key, str(v))
            return self.get_settings()
