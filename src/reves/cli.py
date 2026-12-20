"""Comando `reves`: inicia el servidor local y abre el navegador."""

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

from reves import __version__
from reves.app import create_app
from reves.config import HOST, bind_host, default_data_dir, default_port, is_loopback, parse_host
from reves.vault import Vault


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="reves",
        description="El expediente completo de cada pentest, local y cifrado.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=default_port(),
        help="puerto local (por defecto 7340 o REVES_PORT)",
    )
    parser.add_argument(
        "--host",
        default=bind_host(),
        help="dirección IP de escucha (por defecto 127.0.0.1 o REVES_HOST; 0.0.0.0 en Docker)",
    )
    parser.add_argument(
        "--data-dir", type=Path, default=None, help="carpeta de datos (por defecto ~/.reves)"
    )
    parser.add_argument("--no-browser", action="store_true", help="no abrir el navegador")
    parser.add_argument("--version", action="version", version=f"reves {__version__}")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("el puerto debe estar entre 1024 y 65535")
    try:
        args.host = parse_host(args.host)
    except ValueError as exc:
        parser.error(str(exc))
    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    vault = Vault((args.data_dir or default_data_dir()).expanduser())
    if not vault.acquire_instance():
        print("Reves ya está abierto con esta carpeta de datos.", file=sys.stderr)
        sys.exit(1)
    url = f"http://{HOST}:{args.port}"
    print(f"revǝs {__version__} · {url} · by Montoy4d")
    print(f"Datos: {vault.dir}")
    if is_loopback(args.host):
        print("Solo accesible desde este equipo. Ctrl+C para detener.")
    else:
        # Modo contenedor: el puerto debe publicarse solo en 127.0.0.1 del anfitrión.
        print(
            f"Escuchando en {args.host}:{args.port} (modo contenedor). Publica el puerto "
            f"solo en 127.0.0.1 del anfitrión: -p 127.0.0.1:{args.port}:{args.port}",
            file=sys.stderr,
        )
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(
        create_app(args.port, vault),
        host=args.host,
        port=args.port,
        log_level="warning",
        server_header=False,
        proxy_headers=False,
    )
