"""Aplicación web local de Reves."""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from reves import __version__
from reves.config import DEFAULT_PORT, allowed_hosts

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
}

PLACEHOLDER = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Reves</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0d0d10;color:#ececef;
font-family:Inter,system-ui,sans-serif}
.w{text-align:center;display:flex;flex-direction:column;gap:18px;align-items:center}
.l{font:600 56px ui-monospace,"JetBrains Mono",monospace;letter-spacing:-2px}.l span{color:#e0343f}
p{margin:0;color:#9a9aa3}.b{font:12px ui-monospace,monospace;color:#6f6f78}.b b{color:#b9b9c0}
</style></head>
<body><div class="w"><div class="l">re<span>v</span>&#477;s</div>
<p>Base del proyecto en funcionamiento. Las funciones llegan por etapas.</p>
<div class="b">v{version} &middot; 127.0.0.1 &middot; by <b>Montoy4d</b></div>
</div></body></html>"""


def create_app(port: int = DEFAULT_PORT) -> FastAPI:
    app = FastAPI(
        title="Reves",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts(port))

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers[name] = value
        return response

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        return PLACEHOLDER.replace("{version}", __version__)

    @app.get("/api/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "version": __version__})

    return app
