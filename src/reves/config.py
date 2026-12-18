"""Configuración fija de Reves."""

import os
from pathlib import Path

# Reves solo acepta conexiones de este mismo equipo.
HOST = "127.0.0.1"
DEFAULT_PORT = 7340

# Valores por defecto de Ajustes -> Seguridad y Respaldos.
DEFAULT_IDLE_MINUTES = 30
DEFAULT_MASTER_HOURS = 12
DEFAULT_BACKUPS_KEEP = 7
PIN_MAX_ATTEMPTS = 5
PIN_LENGTH = 6
MIN_PASSWORD_LENGTH = 12


def allowed_hosts(port: int) -> list[str]:
    """Valores aceptados en la cabecera Host (protección contra DNS rebinding)."""
    return [f"127.0.0.1:{port}", f"localhost:{port}", "127.0.0.1", "localhost"]


def allowed_origins(port: int) -> set[str]:
    return {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}


def default_data_dir() -> Path:
    env = os.environ.get("REVES_DATA_DIR")
    return Path(env).expanduser() if env else Path.home() / ".reves"
