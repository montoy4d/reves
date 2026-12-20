"""Configuración fija de Reves."""

import ipaddress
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


def bind_host() -> str:
    """Dirección en la que escucha el servidor.

    Por defecto 127.0.0.1. La imagen de Docker usa REVES_HOST=0.0.0.0 porque, dentro del
    contenedor, 127.0.0.1 no es alcanzable desde el anfitrión; el aislamiento lo da el
    puerto publicado solo en 127.0.0.1 del anfitrión (ver docs/despliegue-docker.md).
    """
    return os.environ.get("REVES_HOST", "").strip() or HOST


def parse_host(value: str) -> str:
    """Acepta solo direcciones IP literales: nada de nombres que dependan del DNS."""
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError as exc:
        raise ValueError(f"dirección no válida: {value!r}") from exc


def is_loopback(host: str) -> bool:
    return ipaddress.ip_address(host).is_loopback


def default_port() -> str:
    return os.environ.get("REVES_PORT", "").strip() or str(DEFAULT_PORT)


def default_data_dir() -> Path:
    env = os.environ.get("REVES_DATA_DIR")
    return Path(env).expanduser() if env else Path.home() / ".reves"
