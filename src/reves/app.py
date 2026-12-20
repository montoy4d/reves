"""Aplicación web local de Reves."""

import asyncio
import contextlib
import hmac
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from reves import __version__, api_projects, backups, catalog, db, files, projects
from reves.config import DEFAULT_PORT, allowed_hosts, allowed_origins, default_data_dir
from reves.vault import Vault, VaultError

STATIC = Path(__file__).parent / "static"
COOKIE = "reves_session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
PRE_SESSION = {
    "/api/vault/create",
    "/api/vault/unlock",
    "/api/vault/unlock-pin",
    "/api/vault/recover",
}

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; font-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

PLACEHOLDER = """<!doctype html><meta charset="utf-8"><title>Reves</title>
<body style="background:#0d0d10;color:#ececef;font-family:system-ui;display:grid;place-items:center;
min-height:100vh;margin:0"><p>La interfaz no está compilada. Ejecuta <code>npm run build</code> en
<code>frontend/</code>.</p></body>"""


# --- modelos ---------------------------------------------------------------
# Tope de longitud en todo secreto que entra: Argon2 recibe el texto completo y un cuerpo
# enorme solo serviría para gastar memoria y CPU.
Secret = Field(max_length=1024)
Code = Field(max_length=128)


class CreateIn(BaseModel):
    password: str = Secret
    pin: str = Secret


class PasswordIn(BaseModel):
    password: str = Secret


class PinIn(BaseModel):
    pin: str = Secret


class RecoverIn(BaseModel):
    code: str = Code
    new_password: str = Secret


class ChangePasswordIn(BaseModel):
    current: str = Secret
    new: str = Secret


class ChangePinIn(BaseModel):
    password: str = Secret
    pin: str = Secret


class SettingsIn(BaseModel):
    idle_minutes: int | None = None
    master_hours: int | None = None
    backups_keep: int | None = None
    retest_default: int | None = None
    retest_days: int | None = None


def create_app(
    port: int = DEFAULT_PORT, vault: Vault | None = None, tick_seconds: float = 5
) -> FastAPI:
    vault = vault or Vault(default_data_dir())
    origins = allowed_origins(port)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        async def ticker():
            while True:
                await asyncio.sleep(tick_seconds)
                await asyncio.to_thread(vault.tick)

        task = asyncio.create_task(ticker())
        try:
            yield
        finally:
            task.cancel()
            vault.close()

    app = FastAPI(
        title="Reves",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.vault = vault
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts(port))

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and origin not in origins:
                return JSONResponse({"detail": "Origen no permitido."}, 403)
            if request.method not in SAFE_METHODS:
                # Cabecera propia: obliga a una verificación previa que otros sitios no pasan.
                if request.headers.get("x-reves") != "1":
                    return JSONResponse({"detail": "Petición rechazada."}, 403)
                if path not in PRE_SESSION:
                    expected = vault.csrf_for(request.cookies.get(COOKIE))
                    sent = request.headers.get("x-reves-csrf", "")
                    if not expected or not hmac.compare_digest(sent, expected):
                        return JSONResponse({"detail": "Sesión no válida."}, 403)
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            # Una respuesta puede traer una política más estricta (imágenes de notas).
            if name == "Content-Security-Policy" and name.lower() in response.headers:
                continue
            response.headers[name] = value
        if path.startswith("/api/") or path == "/":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(VaultError)
    async def vault_error(_request: Request, exc: VaultError):
        headers = {"Retry-After": str(int(exc.retry_after) + 1)} if exc.retry_after else None
        body = {"detail": exc.message}
        if exc.retry_after:
            body["retry_after"] = exc.retry_after
        return JSONResponse(body, exc.status, headers=headers)

    # --- sesión ------------------------------------------------------------
    def start_session(request: Request, extra: dict | None = None) -> JSONResponse:
        cookie = request.cookies.get(COOKIE)
        csrf = vault.csrf_for(cookie)
        if not csrf:
            cookie, csrf = vault.new_session()
        resp = JSONResponse({**vault.status(), "csrf": csrf, **(extra or {})})
        resp.set_cookie(COOKIE, cookie, httponly=True, samesite="strict", path="/")
        return resp

    def session(request: Request) -> Vault:
        if not vault.csrf_for(request.cookies.get(COOKIE)):
            raise VaultError("Sesión no válida.", 401)
        vault.require_open()
        vault.touch()
        return vault

    @app.exception_handler(projects.ProjectError)
    async def project_error(_request: Request, exc: projects.ProjectError):
        return JSONResponse({"detail": exc.message}, exc.status)

    @app.exception_handler(files.FileError)
    async def file_error(_request: Request, exc: files.FileError):
        return JSONResponse({"detail": exc.message}, exc.status)

    @app.exception_handler(catalog.CatalogError)
    async def catalog_error(_request: Request, exc: catalog.CatalogError):
        return JSONResponse({"detail": exc.message}, exc.status)

    app.include_router(api_projects.router(session))
    app.include_router(api_projects.catalog_router(session))
    app.include_router(api_projects.bounty_router(session))
    app.include_router(api_projects.notes_router(session))
    app.include_router(api_projects.logbook_router(session))
    app.include_router(api_projects.practice_router(session))
    app.include_router(api_projects.findings_router(session))
    app.include_router(api_projects.report_router(session))
    app.include_router(api_projects.library_router(session))

    # --- bóveda ------------------------------------------------------------
    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__}

    @app.get("/api/vault/status")
    def status(request: Request):
        out = {**vault.status(), "version": __version__}
        csrf = vault.csrf_for(request.cookies.get(COOKIE))
        if csrf:
            out["csrf"] = csrf
        elif out["state"] in ("unlocked", "pin_locked"):
            # Un navegador sin sesión nunca ve la bóveda abierta: debe usar la contraseña.
            out["state"] = "closed"
            out.pop("pin_attempts_left", None)
        return out

    @app.post("/api/vault/create")
    def create(body: CreateIn, request: Request):
        code = vault.create(body.password, body.pin)
        return start_session(request, {"recovery_code": code})

    @app.post("/api/vault/unlock")
    def unlock(body: PasswordIn, request: Request):
        vault.unlock_password(body.password)
        return start_session(request)

    @app.post("/api/vault/unlock-pin")
    def unlock_pin(body: PinIn, request: Request):
        # El PIN solo sirve al navegador que ya tuvo sesión (status oculta el bloqueo a los
        # demás): otro proceso o usuario del equipo no puede probarlo contra la bóveda.
        if not vault.csrf_for(request.cookies.get(COOKIE)):
            raise VaultError("Sesión no válida. Usa tu contraseña maestra.", 401)
        vault.unlock_pin(body.pin)
        return start_session(request)

    @app.post("/api/vault/recover")
    def recover(body: RecoverIn, request: Request):
        vault.recover(body.code, body.new_password)
        return start_session(request)

    @app.post("/api/vault/lock")
    def lock():
        vault.lock()
        return vault.status()

    @app.post("/api/vault/close")
    def close():
        vault.close()
        resp = JSONResponse(vault.status())
        resp.delete_cookie(COOKIE, path="/")
        return resp

    @app.post("/api/vault/activity")
    def activity(_v: Vault = Depends(session)):
        return {"ok": True}

    # --- seguridad y ajustes -----------------------------------------------
    @app.get("/api/settings")
    def get_settings(v: Vault = Depends(session)):
        return v.get_settings()

    @app.put("/api/settings")
    def put_settings(body: SettingsIn, v: Vault = Depends(session)):
        return v.update_settings(body.model_dump())

    # El recorrido guiado se ofrece una vez por bóveda, no por navegador.
    @app.get("/api/tour")
    def tour_state(v: Vault = Depends(session)):
        with v.conn() as con:
            return {"seen": db.get_setting(con, "tour_seen") == "1"}

    @app.post("/api/tour/seen")
    def tour_seen(v: Vault = Depends(session)):
        with v.conn() as con:
            db.set_setting(con, "tour_seen", "1")
        return {"seen": True}

    @app.get("/api/security/summary")
    def security_summary(v: Vault = Depends(session)):
        return v.security_summary()

    @app.post("/api/security/password")
    def change_password(body: ChangePasswordIn, v: Vault = Depends(session)):
        v.change_password(body.current, body.new)
        return {"ok": True}

    @app.post("/api/security/pin")
    def change_pin(body: ChangePinIn, v: Vault = Depends(session)):
        v.change_pin(body.password, body.pin)
        return {"ok": True}

    @app.post("/api/security/recovery-key")
    def new_recovery(body: PasswordIn, v: Vault = Depends(session)):
        return {"recovery_code": v.new_recovery_code(body.password)}

    # --- respaldos ---------------------------------------------------------
    @app.get("/api/backups")
    def list_backups(v: Vault = Depends(session)):
        return {"folder": str(backups.backups_dir(v)), "items": backups.list_auto(v)}

    @app.post("/api/backups/now")
    def backup_now(v: Vault = Depends(session)):
        backups.create_auto(v)
        return {"folder": str(backups.backups_dir(v)), "items": backups.list_auto(v)}

    @app.post("/api/backups/export")
    def export_backup(v: Vault = Depends(session)):
        data = backups.build(v)
        name = f"reves-respaldo-{datetime.now():%Y-%m-%d}.reves"
        return Response(
            data,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    # --- interfaz ------------------------------------------------------------
    if (STATIC / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "No encontrado."}, 404)
        target = (STATIC / path).resolve()
        if path and target.is_file() and STATIC.resolve() in target.parents:
            return FileResponse(target)
        index = STATIC / "index.html"
        if index.is_file():
            return FileResponse(index)
        return HTMLResponse(PLACEHOLDER)

    return app
