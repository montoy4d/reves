"""Configuración fija de seguridad de Reves."""

# Reves solo acepta conexiones de este mismo equipo.
HOST = "127.0.0.1"
DEFAULT_PORT = 7340


def allowed_hosts(port: int) -> list[str]:
    """Valores aceptados en la cabecera Host (protección contra DNS rebinding)."""
    return [f"127.0.0.1:{port}", f"localhost:{port}", "127.0.0.1", "localhost"]
