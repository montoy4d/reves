"""Rutas de la API para proyectos, alcance y documentos."""

from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from reves import files, projects
from reves.vault import Vault


class ProjectIn(BaseModel):
    kind: str | None = None
    practice_type: str | None = None
    platform: str | None = None
    program_url: str | None = None
    program_type: str | None = None
    program_private: bool | None = None
    difficulty: str | None = None
    os_name: str | None = None
    flag_user: bool | None = None
    flag_root: bool | None = None
    team: str | None = None
    ranking: str | None = None
    code: str | None = None
    name: str | None = None
    service: str | None = None
    client_type: str | None = None
    company: str | None = None
    contact_name: str | None = None
    contact_role: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    emergency: str | None = None
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    report_date: str | None = None
    retest_enabled: bool | None = None
    retest_days: int | None = None
    description: str | None = None
    archived: bool | None = None


class StageIn(BaseModel):
    stage: str


class ScopeItemIn(BaseModel):
    value: str
    kind: str = "otro"
    env: str = ""
    in_scope: bool = True
    notes: str = ""


class RulesIn(BaseModel):
    rules: list[dict[str, Any]] = Field(default_factory=list)


class DocumentIn(BaseModel):
    title: str | None = None
    kind: str | None = None
    status: str | None = None
    doc_date: str | None = None
    valid_until: str | None = None


def router(session) -> APIRouter:
    r = APIRouter(prefix="/api")

    @r.get("/projects")
    def list_projects(v: Vault = Depends(session)):
        return {"items": projects.list_all(v), "upcoming": projects.upcoming(v)}

    @r.post("/projects")
    def create_project(body: ProjectIn, v: Vault = Depends(session)):
        return projects.create(v, body.model_dump(exclude_unset=True))

    @r.get("/projects/{pid}")
    def get_project(pid: str, v: Vault = Depends(session)):
        return {**projects.get(v, pid), "upcoming": projects.upcoming(v, pid)}

    @r.patch("/projects/{pid}")
    def update_project(pid: str, body: ProjectIn, v: Vault = Depends(session)):
        data = body.model_dump(exclude_unset=True)
        data.pop("kind", None)
        data.pop("practice_type", None)
        return projects.update(v, pid, data)

    @r.delete("/projects/{pid}")
    def delete_project(pid: str, v: Vault = Depends(session)):
        projects.delete(v, pid)
        return {"ok": True}

    @r.post("/projects/{pid}/stage")
    def set_stage(pid: str, body: StageIn, v: Vault = Depends(session)):
        return projects.set_stage(v, pid, body.stage)

    # alcance
    @r.get("/projects/{pid}/scope")
    def get_scope(pid: str, v: Vault = Depends(session)):
        return projects.scope(v, pid)

    @r.post("/projects/{pid}/scope")
    def add_scope(pid: str, body: ScopeItemIn, v: Vault = Depends(session)):
        return projects.save_scope_item(v, pid, body.model_dump())

    @r.put("/projects/{pid}/scope/{item_id}")
    def edit_scope(pid: str, item_id: str, body: ScopeItemIn, v: Vault = Depends(session)):
        return projects.save_scope_item(v, pid, body.model_dump(), item_id)

    @r.delete("/projects/{pid}/scope/{item_id}")
    def del_scope(pid: str, item_id: str, v: Vault = Depends(session)):
        projects.delete_scope_item(v, pid, item_id)
        return {"ok": True}

    @r.put("/projects/{pid}/rules")
    def put_rules(pid: str, body: RulesIn, v: Vault = Depends(session)):
        return {"rules": projects.save_rules(v, pid, body.rules)}

    # documentos
    @r.get("/projects/{pid}/documents")
    def list_docs(pid: str, v: Vault = Depends(session)):
        return {"items": projects.documents(v, pid)}

    @r.post("/projects/{pid}/documents")
    def add_doc(pid: str, body: DocumentIn, v: Vault = Depends(session)):
        return projects.add_document(v, pid, body.model_dump(exclude_unset=True), None)

    @r.post("/projects/{pid}/documents/upload")
    async def upload_doc(
        pid: str,
        request: Request,
        name: str = Query(..., max_length=255),
        kind: str = Query("anexo"),
        title: str | None = Query(None, max_length=200),
        status: str = Query("adjunto"),
        v: Vault = Depends(session),
    ):
        projects.get(v, pid)  # el proyecto debe existir antes de recibir el archivo
        meta = await files.save_stream(v, name, request.stream())
        data = {"title": title or meta["name"].rsplit(".", 1)[0], "kind": kind, "status": status}
        try:
            return projects.add_document(v, pid, data, meta["id"])
        except projects.ProjectError:
            with v.conn() as con:
                files.delete(v, con, meta["id"])
            raise

    @r.patch("/projects/{pid}/documents/{did}")
    def edit_doc(pid: str, did: str, body: DocumentIn, v: Vault = Depends(session)):
        return projects.update_document(v, pid, did, body.model_dump(exclude_unset=True))

    @r.delete("/projects/{pid}/documents/{did}")
    def del_doc(pid: str, did: str, v: Vault = Depends(session)):
        projects.delete_document(v, pid, did)
        return {"ok": True}

    @r.get("/projects/{pid}/documents/{did}/file")
    def download_doc(pid: str, did: str, v: Vault = Depends(session)):
        fid = projects.document_file(v, pid, did)
        meta = files.get_meta(v, fid)
        disposition = f"attachment; filename*=UTF-8''{quote(meta['name'])}"
        stream = files.read_stream(v, fid)
        first = next(stream, b"")  # si el inicio está alterado, falla antes de responder

        def body():
            yield first
            yield from stream

        return StreamingResponse(
            body(),
            media_type="application/octet-stream",
            headers={"Content-Disposition": disposition, "Content-Length": str(meta["size"])},
        )

    return r


class CatalogIn(BaseModel):
    name: str | None = None
    color: str | None = None
    grp: str | None = None
    required: bool | None = None
    expires: bool | None = None


class OrderIn(BaseModel):
    ids: list[str]


def catalog_router(session) -> APIRouter:
    from reves import catalog

    r = APIRouter(prefix="/api/catalog")

    @r.get("")
    def all_catalogs(v: Vault = Depends(session)):
        return catalog.all_items(v)

    @r.post("/{kind}")
    def add(kind: str, body: CatalogIn, v: Vault = Depends(session)):
        return catalog.create(v, kind, body.model_dump(exclude_none=True))

    @r.put("/{kind}/order")
    def order(kind: str, body: OrderIn, v: Vault = Depends(session)):
        return {"items": catalog.reorder(v, kind, body.ids)}

    @r.patch("/{kind}/{item_id}")
    def edit(kind: str, item_id: str, body: CatalogIn, v: Vault = Depends(session)):
        return catalog.update(v, kind, item_id, body.model_dump(exclude_none=True))

    @r.delete("/{kind}/{item_id}")
    def remove(kind: str, item_id: str, v: Vault = Depends(session)):
        catalog.delete(v, kind, item_id)
        return {"ok": True}

    return r


class ReportIn(BaseModel):
    title: str | None = None
    asset: str | None = None
    weakness: str | None = None
    severity: str | None = None
    cvss: str | None = None
    report_ref: str | None = None
    report_url: str | None = None
    status: str | None = None
    duplicate_of: str | None = None
    submitted_at: str | None = None
    bounty: float | None = None
    currency: str | None = None
    paid: bool | None = None
    paid_at: str | None = None
    notes: str | None = None


def bounty_router(session) -> APIRouter:
    from reves import bounty

    r = APIRouter(prefix="/api/projects/{pid}/reports")

    @r.get("")
    def list_reports(pid: str, v: Vault = Depends(session)):
        return {"items": bounty.list_reports(v, pid)}

    @r.post("")
    def add_report(pid: str, body: ReportIn, v: Vault = Depends(session)):
        return bounty.save(v, pid, body.model_dump(exclude_unset=True))

    @r.patch("/{rid}")
    def edit_report(pid: str, rid: str, body: ReportIn, v: Vault = Depends(session)):
        return bounty.save(v, pid, body.model_dump(exclude_unset=True), rid)

    @r.delete("/{rid}")
    def del_report(pid: str, rid: str, v: Vault = Depends(session)):
        bounty.delete(v, pid, rid)
        return {"ok": True}

    return r
