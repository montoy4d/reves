"""Rutas de la API para proyectos, alcance y documentos."""

from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response, StreamingResponse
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
    extra: dict[str, Any] | None = None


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
    icon: str | None = None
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
    body: str | None = None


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


class NoteIn(BaseModel):
    title: str | None = None
    body: str | None = None
    pinned: bool | None = None
    color: str | None = None
    challenge_id: str | None = None


class IpIn(BaseModel):
    ip: str
    label: str = ""


class LogIn(BaseModel):
    ts: str | None = None
    source_ip: str | None = None
    target: str | None = None
    tool: str | None = None
    activity: str | None = None
    result: str | None = None


def notes_router(session) -> APIRouter:
    from fastapi.responses import Response

    from reves import notes

    r = APIRouter(prefix="/api")

    @r.get("/notes")
    def general_notes(v: Vault = Depends(session)):
        return {"items": notes.list_notes(v, None)}

    @r.post("/notes")
    def new_general(body: NoteIn, v: Vault = Depends(session)):
        return notes.create(v, None, body.model_dump(exclude_unset=True))

    @r.get("/projects/{pid}/notes")
    def project_notes(pid: str, kind: str = "nota", v: Vault = Depends(session)):
        return {"items": notes.list_notes(v, pid, kind)}

    @r.post("/projects/{pid}/notes")
    def new_project_note(pid: str, body: NoteIn, kind: str = "nota", v: Vault = Depends(session)):
        return notes.create(v, pid, body.model_dump(exclude_unset=True), kind)

    @r.get("/notes/{nid}")
    def get_note(nid: str, v: Vault = Depends(session)):
        return notes.get(v, nid)

    @r.patch("/notes/{nid}")
    def edit_note(nid: str, body: NoteIn, v: Vault = Depends(session)):
        return notes.update(v, nid, body.model_dump(exclude_unset=True))

    @r.delete("/notes/{nid}")
    def del_note(nid: str, v: Vault = Depends(session)):
        notes.delete(v, nid)
        return {"ok": True}

    @r.post("/notes/{nid}/assets")
    async def add_asset(
        nid: str,
        request: Request,
        name: str = Query(..., max_length=255),
        v: Vault = Depends(session),
    ):
        return await notes.add_asset(v, nid, name, request.stream())

    @r.get("/notes/{nid}/export")
    def export_note(nid: str, v: Vault = Depends(session)):
        slug, data = notes.export_zip(v, nid)
        return Response(
            data,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{slug}.zip"'},
        )

    @r.get("/projects/{pid}/writeups/export")
    def export_writeups(pid: str, v: Vault = Depends(session)):
        slug, data = notes.export_writeups(v, pid)
        return Response(
            data,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{slug}-writeups.zip"'},
        )

    @r.get("/projects/{pid}/writeups/document")
    def writeups_document(pid: str, v: Vault = Depends(session)):
        title, md = notes.writeups_md(v, pid)
        return {"title": title, "markdown": md}

    @r.get("/files/{fid}")
    def inline_file(fid: str, v: Vault = Depends(session)):
        # Solo imágenes insertadas en notas se muestran en línea; nunca SVG ni HTML.
        from reves import findings, report

        if not (
            notes.is_inline_asset(v, fid)
            or findings.is_inline_evidence(v, fid)
            or report.is_logo(v, fid)
        ):
            raise projects.ProjectError("Archivo no encontrado.", 404)
        meta = files.get_meta(v, fid)
        if meta["mime"] not in notes.IMAGE_MIMES:
            raise projects.ProjectError("Archivo no encontrado.", 404)
        return Response(
            b"".join(files.read_stream(v, fid)),
            media_type=meta["mime"],
            headers={
                "Content-Security-Policy": "default-src 'none'; sandbox",
                "Cache-Control": "private, max-age=3600",
            },
        )

    return r


def logbook_router(session) -> APIRouter:
    from fastapi.responses import Response

    from reves import logbook

    r = APIRouter(prefix="/api/projects/{pid}/log")

    @r.get("")
    def entries(pid: str, v: Vault = Depends(session)):
        return {**logbook.entries(v, pid), "ips": logbook.ips(v, pid)}

    @r.post("")
    def add(pid: str, body: LogIn, v: Vault = Depends(session)):
        return logbook.add(v, pid, body.model_dump(exclude_unset=True))

    @r.get("/check")
    def check(pid: str, target: str = Query("", max_length=300), v: Vault = Depends(session)):
        return {"state": logbook.check(v, pid, target)}

    @r.get("/export.csv")
    def export(pid: str, v: Vault = Depends(session)):
        return Response(
            logbook.export_csv(v, pid),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="bitacora.csv"'},
        )

    @r.post("/ips")
    def add_ip(pid: str, body: IpIn, v: Vault = Depends(session)):
        return logbook.add_ip(v, pid, body.ip, body.label)

    @r.delete("/ips/{iid}")
    def del_ip(pid: str, iid: str, v: Vault = Depends(session)):
        logbook.delete_ip(v, pid, iid)
        return {"ok": True}

    @r.post("/session/start")
    def start(pid: str, v: Vault = Depends(session)):
        return logbook.start_session(v, pid)

    @r.post("/session/end")
    def end(pid: str, v: Vault = Depends(session)):
        return {"session": logbook.end_session(v, pid)}

    @r.patch("/{eid}")
    def edit(pid: str, eid: str, body: LogIn, v: Vault = Depends(session)):
        return logbook.update(v, pid, eid, body.model_dump(exclude_unset=True))

    @r.delete("/{eid}")
    def remove(pid: str, eid: str, v: Vault = Depends(session)):
        logbook.delete(v, pid, eid)
        return {"ok": True}

    return r


class FlagIn(BaseModel):
    name: str | None = None
    value: str | None = None
    description: str | None = None


class ChallengeIn(BaseModel):
    name: str | None = None
    category: str | None = None
    points: int | None = None
    status: str | None = None
    target: str | None = None
    flag: str | None = None
    note: str | None = None


class PathIn(BaseModel):
    path: str


def practice_router(session) -> APIRouter:
    from reves import practice

    r = APIRouter(prefix="/api/projects/{pid}")

    @r.get("/flags")
    def flags(pid: str, v: Vault = Depends(session)):
        return {"items": practice.list_flags(v, pid)}

    @r.post("/flags")
    def add_flag(pid: str, body: FlagIn, v: Vault = Depends(session)):
        return practice.save_flag(v, pid, body.model_dump(exclude_unset=True))

    @r.patch("/flags/{fid}")
    def edit_flag(pid: str, fid: str, body: FlagIn, v: Vault = Depends(session)):
        return practice.save_flag(v, pid, body.model_dump(exclude_unset=True), fid)

    @r.delete("/flags/{fid}")
    def del_flag(pid: str, fid: str, v: Vault = Depends(session)):
        practice.delete_flag(v, pid, fid)
        return {"ok": True}

    @r.get("/challenges")
    def challenges(pid: str, v: Vault = Depends(session)):
        return practice.list_challenges(v, pid)

    @r.post("/challenges")
    def add_ch(pid: str, body: ChallengeIn, v: Vault = Depends(session)):
        return practice.save_challenge(v, pid, body.model_dump(exclude_unset=True))

    @r.patch("/challenges/{cid}")
    def edit_ch(pid: str, cid: str, body: ChallengeIn, v: Vault = Depends(session)):
        return practice.save_challenge(v, pid, body.model_dump(exclude_unset=True), cid)

    @r.delete("/challenges/{cid}")
    def del_ch(pid: str, cid: str, v: Vault = Depends(session)):
        practice.delete_challenge(v, pid, cid)
        return {"ok": True}

    @r.post("/challenges/{cid}/files")
    async def up_file(
        pid: str, cid: str, request: Request, name: str = Query(...), v: Vault = Depends(session)
    ):
        return await practice.add_file(v, pid, cid, name, request.stream())

    @r.post("/challenges/{cid}/paths")
    def add_path(pid: str, cid: str, body: PathIn, v: Vault = Depends(session)):
        return practice.add_path(v, pid, cid, body.path)

    @r.get("/challenges/{cid}/files/{xid}")
    def get_file(pid: str, cid: str, xid: str, v: Vault = Depends(session)):
        row = practice.file_of(v, pid, cid, xid)
        stream = files.read_stream(v, row["file_id"])
        first = next(stream, b"")

        def body():
            yield first
            yield from stream

        return StreamingResponse(
            body(),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(row['name'])}",
                "Content-Length": str(row["size"]),
            },
        )

    @r.delete("/challenges/{cid}/files/{xid}")
    def del_file(pid: str, cid: str, xid: str, v: Vault = Depends(session)):
        practice.delete_file(v, pid, cid, xid)
        return {"ok": True}

    return r


class FindingIn(BaseModel):
    title: str | None = None
    severity: str | None = None
    cvss_vector: str | None = None
    cwe: str | None = None
    asset: str | None = None
    status: str | None = None
    description: str | None = None
    impact: str | None = None
    steps: str | None = None
    recommendation: str | None = None
    refs: str | None = None
    retest_note: str | None = None
    retest_at: str | None = None


class EvidenceIn(BaseModel):
    caption: str | None = None
    finding_id: str | None = None
    report_id: str | None = None
    log_entry_id: str | None = None


def findings_router(session) -> APIRouter:
    from reves import findings

    r = APIRouter(prefix="/api/projects/{pid}")

    @r.get("/findings")
    def list_f(pid: str, v: Vault = Depends(session)):
        return findings.list_findings(v, pid)

    @r.post("/findings")
    def add_f(pid: str, body: FindingIn, v: Vault = Depends(session)):
        return findings.save_finding(v, pid, body.model_dump(exclude_unset=True))

    @r.patch("/findings/{fid}")
    def edit_f(pid: str, fid: str, body: FindingIn, v: Vault = Depends(session)):
        return findings.save_finding(v, pid, body.model_dump(exclude_unset=True), fid)

    @r.delete("/findings/{fid}")
    def del_f(pid: str, fid: str, v: Vault = Depends(session)):
        findings.delete_finding(v, pid, fid)
        return {"ok": True}

    @r.get("/evidence")
    def list_e(pid: str, v: Vault = Depends(session)):
        return {"items": findings.list_evidence(v, pid)}

    @r.post("/evidence")
    async def add_e(
        pid: str,
        request: Request,
        name: str = Query(..., max_length=255),
        finding_id: str | None = None,
        report_id: str | None = None,
        log_entry_id: str | None = None,
        v: Vault = Depends(session),
    ):
        links = {
            k: val
            for k, val in (
                ("finding_id", finding_id),
                ("report_id", report_id),
                ("log_entry_id", log_entry_id),
            )
            if val
        }
        return await findings.add_evidence(v, pid, name, request.stream(), links)

    @r.patch("/evidence/{eid}")
    def edit_e(pid: str, eid: str, body: EvidenceIn, v: Vault = Depends(session)):
        return findings.update_evidence(v, pid, eid, body.model_dump(exclude_unset=True))

    @r.delete("/evidence/{eid}")
    def del_e(pid: str, eid: str, v: Vault = Depends(session)):
        findings.delete_evidence(v, pid, eid)
        return {"ok": True}

    @r.get("/evidence/{eid}/file")
    def get_e(pid: str, eid: str, v: Vault = Depends(session)):
        e = findings.evidence_file(v, pid, eid)
        stream = files.read_stream(v, e["file_id"])
        first = next(stream, b"")

        def body():
            yield first
            yield from stream

        return StreamingResponse(
            body(),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(e['name'])}",
                "Content-Length": str(e["size"]),
            },
        )

    return r


class BrandIn(BaseModel):
    name: str | None = None
    role: str | None = None
    company: str | None = None
    email: str | None = None
    web: str | None = None
    color: str | None = None


class ReportCfgIn(BaseModel):
    lang: str | None = None
    kind: str | None = None
    version: str | None = None
    report_date: str | None = None
    sections: list[str] | None = None
    exec_summary: str | None = None
    conclusions: str | None = None
    template_id: str | None = None


def report_router(session) -> APIRouter:
    from reves import report

    r = APIRouter(prefix="/api")

    @r.get("/brand")
    def brand(v: Vault = Depends(session)):
        return report.get_brand(v)

    @r.put("/brand")
    def put_brand(body: BrandIn, v: Vault = Depends(session)):
        return report.set_brand(v, body.model_dump(exclude_unset=True))

    @r.post("/brand/logo")
    async def logo(
        request: Request, name: str = Query(..., max_length=255), v: Vault = Depends(session)
    ):
        return await report.set_logo(v, name, request.stream())

    @r.delete("/brand/logo")
    def del_logo(v: Vault = Depends(session)):
        return report.delete_logo(v)

    @r.get("/projects/{pid}/report")
    def cfg(pid: str, v: Vault = Depends(session)):
        return report.get_cfg(v, pid)

    @r.put("/projects/{pid}/report")
    def put_cfg(pid: str, body: ReportCfgIn, v: Vault = Depends(session)):
        return report.set_cfg(v, pid, body.model_dump(exclude_unset=True))

    @r.get("/projects/{pid}/report/data")
    def data(pid: str, v: Vault = Depends(session)):
        return report.data(v, pid)

    return r


class TemplateIn(BaseModel):
    title: str | None = None
    severity: str | None = None
    cvss_vector: str | None = None
    cwe: str | None = None
    description: str | None = None
    impact: str | None = None
    steps: str | None = None
    recommendation: str | None = None
    refs: str | None = None


class ApplyIn(BaseModel):
    template_id: str
    asset: str = ""


class CommandIn(BaseModel):
    name: str | None = None
    tool: str | None = None
    command: str | None = None
    category: str | None = None
    notes: str | None = None


def library_router(session) -> APIRouter:
    from reves import library, wordexport

    r = APIRouter(prefix="/api")

    @r.get("/library/findings")
    def tpls(lang: str = Query("es", pattern="^(es|en)$"), v: Vault = Depends(session)):
        return {"items": library.list_templates(v, lang)}

    @r.post("/library/findings")
    def add_tpl(body: TemplateIn, v: Vault = Depends(session)):
        return library.save_template(v, body.model_dump(exclude_unset=True))

    @r.patch("/library/findings/{tid}")
    def edit_tpl(tid: str, body: TemplateIn, v: Vault = Depends(session)):
        return library.save_template(v, body.model_dump(exclude_unset=True), tid)

    @r.delete("/library/findings/{tid}")
    def del_tpl(tid: str, v: Vault = Depends(session)):
        library.delete_template(v, tid)
        return {"ok": True}

    @r.post("/projects/{pid}/findings/from-library")
    def apply(pid: str, body: ApplyIn, v: Vault = Depends(session)):
        return library.apply(v, pid, body.template_id, body.asset)

    @r.post("/projects/{pid}/findings/{fid}/to-library")
    def to_lib(pid: str, fid: str, v: Vault = Depends(session)):
        return library.from_finding(v, pid, fid)

    @r.get("/library/commands")
    def cmds(lang: str = Query("es", pattern="^(es|en)$"), v: Vault = Depends(session)):
        return {"items": library.list_commands(v, lang), "vars": library.VARS}

    @r.post("/library/commands")
    def add_cmd(body: CommandIn, v: Vault = Depends(session)):
        return library.save_command(v, body.model_dump(exclude_unset=True))

    @r.patch("/library/commands/{cid}")
    def edit_cmd(cid: str, body: CommandIn, v: Vault = Depends(session)):
        return library.save_command(v, body.model_dump(exclude_unset=True), cid)

    @r.delete("/library/commands/{cid}")
    def del_cmd(cid: str, v: Vault = Depends(session)):
        library.delete_command(v, cid)
        return {"ok": True}

    @r.get("/report-templates")
    def rtpls(v: Vault = Depends(session)):
        return {"items": wordexport.list_templates(v)}

    @r.post("/report-templates")
    async def add_rtpl(
        request: Request, name: str = Query(..., max_length=255), v: Vault = Depends(session)
    ):
        return await wordexport.add_template(v, name, request.stream())

    @r.delete("/report-templates/{tid}")
    def del_rtpl(tid: str, v: Vault = Depends(session)):
        wordexport.delete_template(v, tid)
        return {"ok": True}

    @r.get("/report-templates/sample")
    def sample(v: Vault = Depends(session)):
        return Response(
            wordexport.sample_template(),
            media_type=DOCX,
            headers={"Content-Disposition": 'attachment; filename="plantilla-ejemplo-reves.docx"'},
        )

    @r.get("/projects/{pid}/report/docx")
    def docx(pid: str, template: str | None = None, v: Vault = Depends(session)):
        if template:
            name, data = wordexport.build_custom(v, pid, template)
        else:
            name, data = wordexport.build_default(v, pid)
        return Response(
            data,
            media_type=DOCX,
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"},
        )

    return r


DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
