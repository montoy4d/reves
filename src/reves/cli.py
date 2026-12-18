"""Comando `reves`: inicia el servidor local y abre el navegador."""

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

from reves import __version__
from reves.app import create_app
from reves.config import DEFAULT_PORT, HOST, default_data_dir
from reves.vault import Vault


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="reves",
        description="El expediente completo de cada pentest, local y cifrado.",
    )
    parser.add_argument(
        "--port", type=int, default=DEFAULT_PORT, help="puerto local (por defecto 7340)"
    )
    parser.add_argument(
        "--data-dir", type=Path, default=None, help="carpeta de datos (por defecto ~/.reves)"
    )
    parser.add_argument("--no-browser", action="store_true", help="no abrir el navegador")
    parser.add_argument("--version", action="version", version=f"reves {__version__}")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("el puerto debe estar entre 1024 y 65535")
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
    print("Solo accesible desde este equipo. Ctrl+C para detener.")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(
        create_app(args.port, vault),
        host=HOST,
        port=args.port,
        log_level="warning",
        server_header=False,
        proxy_headers=False,
    )
