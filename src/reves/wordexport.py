"""Informe en Word (.docx): el diseño por defecto de Reves, armado con python-docx, o la
plantilla propia del pentester rellenada con docxtpl (en un entorno Jinja aislado)."""

import io
import re
import uuid
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_BREAK
from docx.image.image import Image
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from reves import db, files, report
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

SEVS = ("critica", "alta", "media", "baja", "informativa")
SEV_HEX = {
    "critica": "8F1D26",
    "alta": "C2410C",
    "media": "B7791F",
    "baja": "3F7D5A",
    "informativa": "6B7280",
}
FONT = "Arial"
MONO = "Consolas"
MAX_TEMPLATE = 20 * 1024 * 1024
# Un .docx es un ZIP: se limita lo que puede expandirse antes de que python-docx lo cargue.
MAX_UNPACKED = 200 * 1024 * 1024
MAX_PARTS = 2000


def check_docx_zip(data: bytes) -> None:
    """Rechaza ZIP con demasiadas partes o que se expanden de más (bomba de descompresión)."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_PARTS or sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise ValueError("plantilla demasiado grande al descomprimirse")
LOGO = Path(__file__).parent / "assets" / "reves-logo.png"

T = {
    "es": {
        "kicker": "INFORME DE PRUEBAS DE PENETRACIÓN",
        "kickerRetest": "INFORME DE RE-TEST",
        "conf": "CONFIDENCIAL",
        "client": "Cliente",
        "period": "Periodo de pruebas",
        "date": "Fecha del informe",
        "version": "Versión",
        "by": "Preparado por",
        "service": "Servicio",
        "author": "Autor",
        "changes": "Cambios",
        "first": "Versión inicial del informe",
        "retestV": "Resultados del re-test",
        "exclusive": "Confidencial · Para uso exclusivo de {}",
        "page": "Página",
        "control": "Control del documento",
        "notice": "Aviso de confidencialidad",
        "noticeText": "Este documento contiene información confidencial sobre la seguridad de los sistemas de {c}. Su contenido está destinado únicamente a las personas autorizadas por {c} y no debe copiarse, distribuirse ni divulgarse a terceros sin autorización por escrito. {b} no se hace responsable del uso indebido de la información aquí contenida.",
        "exec": "Resumen ejecutivo",
        "scope": "Alcance",
        "method": "Metodología",
        "fsum": "Resumen de hallazgos",
        "fdet": "Detalle de hallazgos",
        "remed": "Plan de remediación",
        "concl": "Conclusiones",
        "annex": "Anexo A · Bitácora de actividades",
        "retest": "Resultados del re-test",
        "overall": "Riesgo general",
        "sev": {
            "critica": "Crítica",
            "alta": "Alta",
            "media": "Media",
            "baja": "Baja",
            "informativa": "Informativa",
        },
        "risk": {
            "critica": "Crítico",
            "alta": "Alto",
            "media": "Medio",
            "baja": "Bajo",
            "informativa": "Informativo",
            None: "Sin hallazgos",
        },
        "status": {
            "abierto": "Abierto",
            "corregido": "Corregido",
            "verificado": "Verificado",
            "aceptado": "Riesgo aceptado",
            "falso_positivo": "Falso positivo",
        },
        "inScope": "Activos en alcance",
        "outScope": "Fuera de alcance",
        "asset": "Activo",
        "type": "Tipo",
        "env": "Entorno",
        "notes": "Notas",
        "rules": "Condiciones y restricciones",
        "ips": "IPs de origen de las pruebas",
        "id": "ID",
        "title": "Hallazgo",
        "severity": "Severidad",
        "score": "CVSS 4.0",
        "state": "Estado",
        "affected": "Activo afectado",
        "weakness": "Debilidad",
        "description": "Descripción",
        "steps": "Pasos para reproducir",
        "impact": "Impacto",
        "recommendation": "Recomendación",
        "refs": "Referencias",
        "evidence": "Evidencias",
        "figure": "Figura",
        "verified": "Verificado el",
        "result": "Resultado",
        "deadline": "Plazo sugerido",
        "action": "Acción principal",
        "deadlines": {
            "critica": "Inmediato · hasta 7 días",
            "alta": "Hasta 30 días",
            "media": "Hasta 90 días",
            "baja": "Próximo ciclo de mantenimiento",
            "informativa": "Según criterio del equipo",
        },
        "logCols": [
            "Fecha y hora",
            "IP de origen",
            "Objetivo",
            "Herramienta",
            "Actividad",
            "Resultado",
        ],
        "none": "Ninguno",
        "noFindings": "No se identificaron hallazgos durante las pruebas.",
        "pending": "Pendiente de verificar",
        "now": "Ahora",
        "findings": "hallazgos",
        "priority": "Prioridades",
        "methodIntro": "Las pruebas se realizaron de forma manual, apoyadas en herramientas automatizadas, siguiendo un enfoque por fases:",
        "phases": [
            (
                "Reconocimiento",
                "Identificación de los activos en alcance, tecnologías, servicios expuestos y superficie de ataque.",
            ),
            (
                "Análisis de vulnerabilidades",
                "Revisión manual y automatizada de configuraciones, versiones y puntos de entrada.",
            ),
            (
                "Explotación controlada",
                "Validación de cada vulnerabilidad con pruebas de concepto que no afectan la disponibilidad ni los datos del cliente.",
            ),
            ("Post-explotación", "Evaluación del impacto real dentro de lo autorizado."),
            (
                "Documentación",
                "Registro de evidencias, calificación de severidad y recomendaciones de corrección.",
            ),
        ],
        "rating": "Calificación de severidad",
        "ratingIntro": "Cada hallazgo se califica con CVSS 4.0 (FIRST). Cuando no aplica un vector, la severidad se asigna según el impacto y la probabilidad de explotación.",
        "months": [
            "enero",
            "febrero",
            "marzo",
            "abril",
            "mayo",
            "junio",
            "julio",
            "agosto",
            "septiembre",
            "octubre",
            "noviembre",
            "diciembre",
        ],
    },
    "en": {
        "kicker": "PENETRATION TEST REPORT",
        "kickerRetest": "RETEST REPORT",
        "conf": "CONFIDENTIAL",
        "client": "Client",
        "period": "Testing period",
        "date": "Report date",
        "version": "Version",
        "by": "Prepared by",
        "service": "Service",
        "author": "Author",
        "changes": "Changes",
        "first": "Initial report",
        "retestV": "Retest results",
        "exclusive": "Confidential · For the exclusive use of {}",
        "page": "Page",
        "control": "Document control",
        "notice": "Confidentiality notice",
        "noticeText": "This document contains confidential information about the security of {c}'s systems. It is intended solely for individuals authorized by {c} and must not be copied, distributed or disclosed to third parties without written permission. {b} is not responsible for any misuse of the information contained herein.",
        "exec": "Executive summary",
        "scope": "Scope",
        "method": "Methodology",
        "fsum": "Findings summary",
        "fdet": "Detailed findings",
        "remed": "Remediation plan",
        "concl": "Conclusions",
        "annex": "Appendix A · Activity log",
        "retest": "Retest results",
        "overall": "Overall risk",
        "sev": {
            "critica": "Critical",
            "alta": "High",
            "media": "Medium",
            "baja": "Low",
            "informativa": "Informational",
        },
        "risk": {
            "critica": "Critical",
            "alta": "High",
            "media": "Medium",
            "baja": "Low",
            "informativa": "Informational",
            None: "No findings",
        },
        "status": {
            "abierto": "Open",
            "corregido": "Fixed",
            "verificado": "Verified",
            "aceptado": "Risk accepted",
            "falso_positivo": "False positive",
        },
        "inScope": "In-scope assets",
        "outScope": "Out of scope",
        "asset": "Asset",
        "type": "Type",
        "env": "Environment",
        "notes": "Notes",
        "rules": "Conditions and restrictions",
        "ips": "Testing source IPs",
        "id": "ID",
        "title": "Finding",
        "severity": "Severity",
        "score": "CVSS 4.0",
        "state": "Status",
        "affected": "Affected asset",
        "weakness": "Weakness",
        "description": "Description",
        "steps": "Steps to reproduce",
        "impact": "Impact",
        "recommendation": "Recommendation",
        "refs": "References",
        "evidence": "Evidence",
        "figure": "Figure",
        "verified": "Verified on",
        "result": "Result",
        "deadline": "Suggested timeframe",
        "action": "Main action",
        "deadlines": {
            "critica": "Immediate · within 7 days",
            "alta": "Within 30 days",
            "media": "Within 90 days",
            "baja": "Next maintenance cycle",
            "informativa": "At the team's discretion",
        },
        "logCols": ["Date and time", "Source IP", "Target", "Tool", "Activity", "Result"],
        "none": "None",
        "noFindings": "No findings were identified during testing.",
        "pending": "Pending verification",
        "now": "Now",
        "findings": "findings",
        "priority": "Priorities",
        "methodIntro": "Testing was performed manually, supported by automated tools, following a phased approach:",
        "phases": [
            (
                "Reconnaissance",
                "Identification of in-scope assets, technologies, exposed services and attack surface.",
            ),
            (
                "Vulnerability analysis",
                "Manual and automated review of configurations, versions and entry points.",
            ),
            (
                "Controlled exploitation",
                "Validation of each vulnerability with proofs of concept that do not affect the client's availability or data.",
            ),
            ("Post-exploitation", "Assessment of real impact within the authorized scope."),
            ("Documentation", "Evidence collection, severity rating and remediation guidance."),
        ],
        "rating": "Severity rating",
        "ratingIntro": "Each finding is rated with CVSS 4.0 (FIRST). When a vector does not apply, severity is assigned based on impact and likelihood of exploitation.",
        "months": [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
    },
}


def _date(iso: str | None, t: dict) -> str:
    if not iso:
        return "—"
    d = date.fromisoformat(iso[:10])
    m = t["months"][d.month - 1]
    return f"{d.day} de {m} de {d.year}" if t is T["es"] else f"{m} {d.day}, {d.year}"


def _period(p: dict, t: dict) -> str:
    if not p.get("start_date"):
        return "—"
    a, b = p["start_date"], p.get("end_date") or p["start_date"]
    return _date(a, t) if a == b else f"{_date(a, t)} – {_date(b, t)}"


def _blob(vault: "Vault", file_id: str) -> bytes:
    return b"".join(files.read_stream(vault, file_id))


# --- utilidades de python-docx ---------------------------------------------------------------
def _shade(cell, hex_color: str) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def _borders(table, color: str = "E3E3E8") -> None:
    tblpr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), color)
        b.append(e)
    tblpr.append(b)


def _no_borders(table) -> None:
    tblpr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblpr.append(b)


def _fixed(table, widths_mm: list[float]) -> None:
    """Anchos exactos de columna: Word y LibreOffice respetan tblW, tblLayout y gridCol."""
    tblpr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblInd"):
        old = tblpr.find(qn(tag))
        if old is not None:
            tblpr.remove(old)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(int(sum(widths_mm) * 56.7)))
    w.set(qn("w:type"), "dxa")
    tblpr.append(w)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    ind = OxmlElement("w:tblInd")
    ind.set(qn("w:w"), "0")
    ind.set(qn("w:type"), "dxa")
    tblpr.append(ind)
    mar = OxmlElement("w:tblCellMar")
    for side, w in (("top", 70), ("bottom", 70), ("left", 110), ("right", 110)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblpr.append(mar)
    for gc, mm in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths_mm, strict=False):
        gc.set(qn("w:w"), str(int(mm * 56.7)))
    for row in table.rows:
        for cell, mm in zip(row.cells, widths_mm, strict=False):
            cell.width = Mm(mm)


def _picture(target, data: bytes, max_w: float = 150, max_h: float = 165) -> None:
    """Inserta una imagen sin pasarse de ancho ni de alto (las capturas largas se reducen)."""
    img = Image.from_blob(data)
    ratio = img.px_height / max(img.px_width, 1)
    w = min(max_w, max_h / ratio) if ratio else max_w
    run = target.add_run() if hasattr(target, "add_run") else target.add_paragraph().add_run()
    run.add_picture(io.BytesIO(data), width=Mm(w))


def _run(par, text: str, size=None, bold=False, color=None, mono=False, italic=False):
    r = par.add_run(text)
    r.font.name = MONO if mono else FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), MONO if mono else FONT)
    if size:
        r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return r


def _field(par, code: str) -> None:
    for kind, text in (
        ("begin", None),
        (None, code),
        ("separate", None),
        (None, "1"),
        ("end", None),
    ):
        r = par.add_run()
        r.font.size = Pt(7.5)
        r.font.color.rgb = RGBColor.from_string("8A8A93")
        if kind:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._element.append(fc)
        elif text == code:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {code} "
            r._element.append(it)
        else:
            r.text = text


INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*|_[^_]+_|\[[^\]]+\]\([^)]+\))")


def _inline(par, text: str, size=10) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            _run(par, part[2:-2], size, bold=True)
        elif part.startswith("`") and part.endswith("`"):
            _run(par, part[1:-1], size - 1, mono=True, color="9E2F38")
        elif part[0] in "*_" and part[-1] == part[0] and len(part) > 2:
            _run(par, part[1:-1], size, italic=True)
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            _run(par, f"{m.group(1)} ({m.group(2)})" if m else part, size, color="9E2F38")
        else:
            _run(par, part, size)


def _markdown(doc, text: str, vault: "Vault" = None) -> None:
    """Markdown sencillo a Word: títulos, listas, citas, bloques de código, tablas e imágenes."""
    lines = (text or "").replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            t = doc.add_table(rows=1, cols=1)
            _borders(t, "E4E4EA")
            _fixed(t, [174])
            c = t.cell(0, 0)
            _shade(c, "F7F7F9")
            p = c.paragraphs[0]
            _run(p, "\n".join(code), 8.5, mono=True, color="26262C")
            doc.add_paragraph()
        elif (
            re.match(r"^\s*\|.*\|\s*$", line)
            and i + 1 < len(lines)
            and re.match(r"^\s*\|?\s*:?-", lines[i + 1])
        ):
            rows = [line]
            i += 2
            while i < len(lines) and re.match(r"^\s*\|.*\|\s*$", lines[i]):
                rows.append(lines[i])
                i += 1
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            n = max(len(r) for r in cells)
            t = doc.add_table(rows=len(cells), cols=n)
            _borders(t)
            _fixed(t, [174 / n] * n)
            for ri, r in enumerate(cells):
                for ci in range(n):
                    cell = t.cell(ri, ci)
                    if ri == 0:
                        _shade(cell, "F3F3F6")
                    _inline(cell.paragraphs[0], r[ci] if ci < len(r) else "", 9)
                    if ri == 0:
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
            doc.add_paragraph()
            continue
        elif m := re.match(r"^(#{1,6})\s+(.*)", line):
            p = doc.add_paragraph()
            _run(p, m.group(2), 11 if len(m.group(1)) <= 2 else 10, bold=True, color="16161A")
        elif m := re.match(r"^\s*[-*+]\s+(\[[ xX]\]\s+)?(.*)", line):
            p = doc.add_paragraph(style="List Bullet")
            if m.group(1):
                _run(p, "☑ " if "x" in m.group(1).lower() else "☐ ", 10)
            _inline(p, m.group(2))
        elif m := re.match(r"^\s*(\d+)[.)]\s+(.*)", line):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6)
            p.paragraph_format.first_line_indent = Mm(-6)
            p.paragraph_format.space_after = Pt(2)
            _run(p, f"{m.group(1)}.\t", 10, bold=True, color="5A5A62")
            p.paragraph_format.tab_stops.add_tab_stop(Mm(6))
            _inline(p, m.group(2))
        elif line.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6)
            _inline(p, line.lstrip("> "), 10)
            for r in p.runs:
                r.font.color.rgb = RGBColor.from_string("45454D")
        elif m := re.match(r"^!\[([^\]]*)\]\(/api/files/([0-9a-f]+)\)", line.strip()):
            if vault:
                try:
                    _picture(doc.add_paragraph(), _blob(vault, m.group(2)))
                except Exception:  # noqa: BLE001, S110 - una imagen dañada no detiene el informe
                    pass
        elif line.strip():
            p = doc.add_paragraph()
            _inline(p, line)
        i += 1


def _h1(doc, num: str, text: str, accent: str, first: bool = False):
    p = doc.add_paragraph()
    if not first:
        p.paragraph_format.page_break_before = True
    p.paragraph_format.space_after = Pt(10)
    _run(p, f"{num}  ", 11, bold=True, color=accent, mono=True)
    _run(p, text, 20, bold=True, color="111114")
    return p


def _h3(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.keep_with_next = True
    _run(p, text, 11.5, bold=True, color="16161A")


def _label(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.keep_with_next = True
    _run(p, text.upper(), 7.5, bold=True, color="6C6C75", mono=True)


def _grid(doc, head: list[str], rows: list[list], widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(head))
    _borders(t)
    for ci, h in enumerate(head):
        c = t.cell(0, ci)
        _shade(c, "F3F3F6")
        _run(c.paragraphs[0], h, 8.5, bold=True, color="16161A")
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            c = t.cell(ri, ci)
            if isinstance(val, tuple):  # (texto, color, negrita)
                _run(c.paragraphs[0], "■ ", 8.5, color=val[1])
                _run(c.paragraphs[0], val[0], 8.5, bold=True)
            else:
                _run(c.paragraphs[0], str(val), 8.5)
    _fixed(t, widths or [174 / len(head)] * len(head))
    doc.add_paragraph()
    return t


def _sev(f: dict, t: dict):
    return (t["sev"][f["severity"]], SEV_HEX[f["severity"]])


# --- informe por defecto -----------------------------------------------------------------------
def build_default(vault: "Vault", pid: str) -> tuple[str, bytes]:
    d = report.data(vault, pid)
    cfg, p, b = d["cfg"], d["project"], d["brand"]
    t = T.get(cfg["lang"], T["es"])
    accent = (b["color"] or "#b3262f").lstrip("#").upper()
    brand = b["company"] or b["name"] or "Reves"
    author = " · ".join(x for x in (b["name"], b["role"]) if x) or brand
    client = p["company"] or p["contact_name"] or p["name"]
    retest = cfg["kind"] == "retest"
    on = cfg["sections"].__contains__
    fs = [f for f in d["findings"] if f["status"] != "falso_positivo"]
    counts = {s: sum(1 for f in fs if f["severity"] == s) for s in SEVS}
    worst = next((s for s in SEVS if counts[s]), None)
    in_scope = [s for s in d["scope"] if s["in_scope"]]
    out_scope = [s for s in d["scope"] if not s["in_scope"]]
    rdate = cfg["report_date"] or p.get("report_date") or date.today().isoformat()

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    # Portada: página sin márgenes con una celda oscura que la cubre entera.
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Mm(0))
    sec.header_distance = sec.footer_distance = Mm(0)
    cov = doc.add_table(rows=1, cols=1)
    _no_borders(cov)
    _fixed(cov, [216])  # algo más ancho que la hoja para que no quede un borde blanco
    cell = cov.cell(0, 0)
    _shade(cell, "0C0C0F")
    tr = cov.rows[0]._tr
    trpr = tr.get_or_add_trPr()
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(int(300 * 56.7)))
    h.set(qn("w:hRule"), "exact")
    trpr.append(h)
    tcmar = OxmlElement("w:tcMar")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(int(20 * 56.7)))
        e.set(qn("w:type"), "dxa")
        tcmar.append(e)
    cell._tc.get_or_add_tcPr().append(tcmar)
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(10)
    if b["logo"]:
        try:
            p0.add_run().add_picture(io.BytesIO(_blob(vault, b["logo"])), height=Mm(14))
        except Exception:  # noqa: BLE001
            _run(p0, brand, 15, bold=True, color="FFFFFF")
    elif b["company"] or b["name"]:
        _run(p0, brand, 15, bold=True, color="FFFFFF")
    else:
        # Sin marca configurada: el logotipo de Reves.
        p0.add_run().add_picture(str(LOGO), height=Mm(8))
    pc = cell.add_paragraph()
    _run(pc, t["conf"], 7.5, bold=True, color="A5A5AD", mono=True)
    pk = cell.add_paragraph()
    pk.paragraph_format.space_before = Pt(300)
    _run(
        pk, t["kickerRetest"] if retest else t["kicker"], 8.5, bold=True, color="9A9AA3", mono=True
    )
    ptl = cell.add_paragraph()
    _run(ptl, p["name"], 30, bold=True, color="FFFFFF")
    if p.get("service"):
        _run(cell.add_paragraph(), p["service"], 13, color="C9C9CF")
    for label, value in (
        (t["client"], client),
        (t["period"], _period(p, t)),
        (t["date"], _date(rdate, t)),
        (t["version"], cfg["version"]),
    ):
        pm = cell.add_paragraph()
        pm.paragraph_format.space_before = Pt(8)
        _run(pm, label.upper() + "\n", 7, bold=True, color="7C7C85", mono=True)
        _run(pm, value, 10.5, color="EDEDF0")
    pf = cell.add_paragraph()
    pf.paragraph_format.space_before = Pt(24)
    _run(pf, f"{t['by']} ", 8.5, color="8A8A93")
    _run(pf, brand, 8.5, bold=True, color="E4E4E8")
    if b["email"] or b["web"]:
        _run(
            pf, "   ·   " + " · ".join(x for x in (b["email"], b["web"]) if x), 8.5, color="8A8A93"
        )

    # Páginas interiores con encabezado y pie propios.
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    s2.top_margin, s2.bottom_margin = Mm(24), Mm(20)
    s2.left_margin = s2.right_margin = Mm(18)
    s2.header_distance = s2.footer_distance = Mm(10)
    s2.header.is_linked_to_previous = False
    s2.footer.is_linked_to_previous = False
    hp = s2.header.paragraphs[0]
    _run(hp, t["exclusive"].format(client), 7.5, color="8A8A93", mono=True)
    _run(hp, f"\t\t{p['name']} · v{cfg['version']}", 7.5, color="8A8A93", mono=True)
    fp = s2.footer.paragraphs[0]
    _run(fp, brand, 7.5, bold=True, color="8A8A93")
    _run(fp, f"\t\t{t['page']} ", 7.5, color="8A8A93", mono=True)
    _field(fp, "PAGE")
    _run(fp, " / ", 7.5, color="8A8A93", mono=True)
    _field(fp, "NUMPAGES")

    _label(doc, t["control"])
    kv = doc.add_table(rows=3, cols=4)
    _borders(kv)
    _fixed(kv, [30, 57, 30, 57])
    for ri, row in enumerate(
        (
            (t["client"], client, t["version"], cfg["version"]),
            (t["service"], p.get("service") or "—", t["date"], _date(rdate, t)),
            (t["author"], author, t["changes"], t["retestV"] if retest else t["first"]),
        )
    ):
        for ci, val in enumerate(row):
            c = kv.cell(ri, ci)
            if ci % 2 == 0:
                _shade(c, "F6F6F8")
            _run(
                c.paragraphs[0],
                val,
                8.5 if ci % 2 == 0 else 9,
                bold=ci % 2 == 0,
                color="6C6C75" if ci % 2 == 0 else None,
            )
    _label(doc, t["notice"])
    pn = doc.add_paragraph()
    _run(pn, t["noticeText"].format(c=client, b=brand), 9, color="4A4A52")

    order = []
    if on("resumen"):
        order.append(("exec", t["exec"]))
    if retest:
        order.append(("retest", t["retest"]))
    if on("alcance"):
        order.append(("scope", t["scope"]))
    if on("metodologia"):
        order.append(("method", t["method"]))
    if on("hallazgos"):
        order += [("fsum", t["fsum"]), ("fdet", t["fdet"])]
    if on("remediacion") and not retest and fs:
        order.append(("remed", t["remed"]))
    if on("conclusiones") and cfg["conclusions"].strip():
        order.append(("concl", t["concl"]))
    num = {k: f"{i + 1:02d}" for i, (k, _) in enumerate(order)}
    title = dict(order)

    if "exec" in num:
        _h1(doc, num["exec"], title["exec"], accent)
        pr = doc.add_paragraph()
        _run(pr, f"{t['overall']}: ", 12, bold=True)
        _run(pr, "■ ", 12, color=SEV_HEX.get(worst, "6B7280"))
        _run(pr, t["risk"][worst], 12, bold=True)
        _run(pr, f"   ·   {len(fs)} {t['findings']}", 10, color="6C6C75")
        _grid(
            doc,
            [t["severity"], "#"],
            [[(t["sev"][s], SEV_HEX[s]), counts[s]] for s in SEVS],
            widths=[60, 20],
        )
        if cfg["exec_summary"].strip():
            _markdown(doc, cfg["exec_summary"], vault)
        else:
            parts = ", ".join(f"{counts[s]} {t['sev'][s].lower()}" for s in SEVS if counts[s])
            txt = f"{_period(p, t)} · {brand} · {client.rstrip('.')}. " + (
                f"{len(fs)} {t['findings']}: {parts}." if fs else t["noFindings"]
            )
            doc.add_paragraph(txt)
        urgent = [
            f for f in fs if f["severity"] in ("critica", "alta") and f["status"] == "abierto"
        ]
        if urgent:
            _h3(doc, t["priority"])
            _grid(
                doc,
                [t["id"], t["title"], t["severity"], t["affected"]],
                [[f["code"], f["title"], _sev(f, t), f["asset"] or "—"] for f in urgent],
                widths=[14, 80, 26, 54],
            )

    if "retest" in num:
        _h1(doc, num["retest"], title["retest"], accent)
        _grid(
            doc,
            [t["id"], t["title"], t["severity"], t["now"], t["verified"], t["result"]],
            [
                [
                    f["code"],
                    f["title"],
                    _sev(f, t),
                    t["status"][f["status"]],
                    _date(f["retest_at"], t) if f["retest_at"] else "—",
                    f["retest_note"] or ("" if f["retest_at"] else t["pending"]),
                ]
                for f in fs
            ],
            widths=[14, 50, 24, 24, 26, 36],
        )

    if "scope" in num:
        _h1(doc, num["scope"], title["scope"], accent)
        doc.add_paragraph(f"{t['period']}: {_period(p, t)}")
        _h3(doc, t["inScope"])
        _grid(
            doc,
            [t["asset"], t["type"], t["env"], t["notes"]],
            [[s["value"], s["type"], s["env"] or "—", s["notes"]] for s in in_scope]
            or [[t["none"], "", "", ""]],
            widths=[50, 24, 30, 70],
        )
        if out_scope:
            _h3(doc, t["outScope"])
            for s in out_scope:
                doc.add_paragraph(s["value"], style="List Bullet")
        if d["rules"]:
            _h3(doc, t["rules"])
            for r in d["rules"]:
                doc.add_paragraph(
                    (f"{r['label']}: " if r["label"] else "") + r["value"], style="List Bullet"
                )
        if d["log"]["ips"]:
            _h3(doc, t["ips"])
            for ip in d["log"]["ips"]:
                doc.add_paragraph(
                    ip["ip"] + (f" · {ip['label']}" if ip["label"] else ""), style="List Bullet"
                )

    if "method" in num:
        _h1(doc, num["method"], title["method"], accent)
        doc.add_paragraph(t["methodIntro"])
        for i, (a, c) in enumerate(t["phases"], start=1):
            pp = doc.add_paragraph()
            _run(pp, f"{i}. {a}. ", 10, bold=True)
            _run(pp, c, 10, color="4A4A52")
        _h3(doc, t["rating"])
        doc.add_paragraph(t["ratingIntro"])
        ranges = ["9.0 – 10.0", "7.0 – 8.9", "4.0 – 6.9", "0.1 – 3.9", "0.0"]
        _grid(
            doc,
            [t["severity"], t["score"]],
            [[(t["sev"][s], SEV_HEX[s]), ranges[i]] for i, s in enumerate(SEVS)],
            widths=[60, 40],
        )

    if "fsum" in num:
        _h1(doc, num["fsum"], title["fsum"], accent)
        if fs:
            _grid(
                doc,
                [t["id"], t["title"], t["severity"], t["score"], t["state"]],
                [
                    [
                        f["code"],
                        f["title"],
                        _sev(f, t),
                        f"{f['cvss_score']:.1f}" if f["cvss_score"] is not None else "—",
                        t["status"][f["status"]],
                    ]
                    for f in fs
                ],
                widths=[14, 72, 26, 22, 40],
            )
        else:
            doc.add_paragraph(t["noFindings"])
        fig = 0
        for i, f in enumerate(fs):
            if i == 0:
                _h1(doc, num["fdet"], title["fdet"], accent)
            else:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            ph = doc.add_paragraph()
            _run(ph, f"{f['code']}  ", 11, bold=True, color="6C6C75", mono=True)
            _run(ph, f["title"], 15, bold=True, color="111114")
            kv = doc.add_table(rows=2 + (1 if f["cvss_vector"] else 0), cols=4)
            _borders(kv)
            _fixed(kv, [30, 57, 30, 57])
            rows = [
                (
                    t["severity"],
                    f"{t['sev'][f['severity']]}"
                    + (f"  ·  {f['cvss_score']:.1f}" if f["cvss_score"] is not None else ""),
                    t["state"],
                    t["status"][f["status"]],
                ),
                (t["affected"], f["asset"] or "—", t["weakness"], f["cwe"] or "—"),
            ]
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    c = kv.cell(ri, ci)
                    if ci % 2 == 0:
                        _shade(c, "F6F6F8")
                    if ri == 0 and ci == 1:
                        _run(c.paragraphs[0], "■ ", 9, color=SEV_HEX[f["severity"]])
                    _run(
                        c.paragraphs[0],
                        val,
                        8.5 if ci % 2 == 0 else 9,
                        bold=ci % 2 == 0,
                        color="6C6C75" if ci % 2 == 0 else None,
                    )
            if f["cvss_vector"]:
                c0 = kv.cell(2, 0)
                _shade(c0, "F6F6F8")
                _run(c0.paragraphs[0], "Vector", 8.5, bold=True, color="6C6C75")
                merged = kv.cell(2, 1).merge(kv.cell(2, 3))
                _run(merged.paragraphs[0], f["cvss_vector"], 7.5, mono=True, color="4A4A52")
            for key in ("description", "steps", "impact"):
                if f[key].strip():
                    _label(doc, t[key])
                    _markdown(doc, f[key], vault)
            imgs = [e for e in f["evidence"] if (e["mime"] or "").startswith("image/")]
            if imgs:
                _label(doc, t["evidence"])
                for e in imgs:
                    fig += 1
                    try:
                        _picture(doc.add_paragraph(), _blob(vault, e["file_id"]))
                    except Exception:  # noqa: BLE001, S112 - una imagen dañada no detiene el informe
                        continue
                    cap = doc.add_paragraph()
                    _run(cap, f"{t['figure']} {fig}. ", 8, bold=True, color="5A5A62")
                    _run(cap, e["caption"] or e["name"], 8, color="5A5A62")
            for key in ("recommendation", "refs"):
                if f[key].strip():
                    _label(doc, t[key])
                    _markdown(doc, f[key], vault)
            if retest or f["retest_at"] or f["retest_note"]:
                _label(doc, "Re-test")
                doc.add_paragraph(
                    t["status"][f["status"]]
                    + (f" · {t['verified']} {_date(f['retest_at'], t)}" if f["retest_at"] else "")
                    + (f". {f['retest_note']}" if f["retest_note"] else "")
                )

    if "remed" in num:
        _h1(doc, num["remed"], title["remed"], accent)
        pend = [f for f in fs if f["status"] not in ("verificado", "aceptado")]
        _grid(
            doc,
            ["#", t["id"], t["title"], t["severity"], t["deadline"], t["action"]],
            [
                [
                    i + 1,
                    f["code"],
                    f["title"],
                    _sev(f, t),
                    t["deadlines"][f["severity"]],
                    _first_line(f["recommendation"]),
                ]
                for i, f in enumerate(pend)
            ],
            widths=[8, 14, 42, 22, 30, 58],
        )

    if "concl" in num:
        _h1(doc, num["concl"], title["concl"], accent)
        _markdown(doc, cfg["conclusions"], vault)

    if on("bitacora") and d["log"]["items"]:
        _h1(doc, "A", t["annex"].split("· ")[-1], accent)
        rows = sorted(d["log"]["items"], key=lambda e: e["ts"])
        _grid(
            doc,
            t["logCols"],
            [
                [
                    datetime.fromisoformat(e["ts"]).strftime("%d/%m/%Y %H:%M"),
                    e["source_ip"] or "—",
                    e["target"] or "—",
                    e["tool"],
                    e["activity"],
                    e["result"],
                ]
                for e in rows
            ],
            widths=[26, 24, 26, 20, 44, 34],
        )

    # Las celdas sin el espacio de párrafo de Word: filas compactas y texto centrado en la fila.
    for table in doc.tables[1:]:
        for row in table.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.space_after = Pt(0)
                    par.paragraph_format.space_before = Pt(0)
    buf = io.BytesIO()
    doc.save(buf)
    return _filename(p, cfg), buf.getvalue()


def _first_line(s: str) -> str:
    return next((ln.strip("#>*_` ") for ln in (s or "").splitlines() if ln.strip()), "—")


def _filename(p: dict, cfg: dict) -> str:
    base = f"{'Re-test' if cfg['kind'] == 'retest' else 'Informe'} {p['code']} {p['name']} v{cfg['version']}"
    return re.sub(r"[^\w .-]+", "", base).strip() + ".docx"


# --- plantillas propias ------------------------------------------------------------------------
def list_templates(vault: "Vault") -> list[dict]:
    with vault.conn() as con:
        return db.rows(
            con.execute(
                "SELECT id, name, size, created_at FROM report_templates ORDER BY created_at DESC"
            )
        )


async def add_template(vault: "Vault", name: str, stream) -> dict:
    meta = await files.save_stream(vault, name, stream)
    data = _blob(vault, meta["id"])
    try:
        # Se valida por el contenido, no por el nombre: un .docx es un ZIP que Word sabe abrir.
        if meta["size"] > MAX_TEMPLATE:
            raise ValueError
        check_docx_zip(data)
        Document(io.BytesIO(data))
    except Exception:  # noqa: BLE001 - cualquier fallo al abrirlo significa que no es un .docx válido
        with vault.conn() as con:
            files.delete(vault, con, meta["id"])
        raise ProjectError(
            "La plantilla debe ser un archivo de Word (.docx) válido de hasta 20 MB."
        ) from None
    row = {
        "id": uuid.uuid4().hex,
        "name": re.sub(r"\.docx$", "", meta["name"], flags=re.I),
        "file_id": meta["id"],
        "size": meta["size"],
        "created_at": now(),
    }
    with vault.conn() as con:
        con.execute(
            "INSERT INTO report_templates(id, name, file_id, size, created_at) VALUES(:id, :name, :file_id, :size, :created_at)",
            row,
        )
    return {k: row[k] for k in ("id", "name", "size", "created_at")}


def delete_template(vault: "Vault", tid: str) -> None:
    with vault.conn() as con:
        r = db.row(con.execute("SELECT file_id FROM report_templates WHERE id = ?", (tid,)))
        if not r:
            raise ProjectError("Plantilla no encontrada.", 404)
        con.execute("UPDATE report_cfg SET template_id = NULL WHERE template_id = ?", (tid,))
        con.execute("DELETE FROM report_templates WHERE id = ?", (tid,))
        files.delete(vault, con, r["file_id"])


def _plain(md: str) -> str:
    s = re.sub(r"```\w*\n?", "", md or "")
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", s)
    s = re.sub(r"(\*\*|__|`)", "", s)
    s = re.sub(r"^#{1,6}\s+", "", s, flags=re.M)
    return s.strip()


def context(vault: "Vault", pid: str, tpl=None) -> dict:
    """Variables disponibles en una plantilla propia (también se muestran en la interfaz)."""
    from docxtpl import InlineImage

    d = report.data(vault, pid)
    cfg, p, b = d["cfg"], d["project"], d["brand"]
    t = T.get(cfg["lang"], T["es"])
    fs = [f for f in d["findings"] if f["status"] != "falso_positivo"]
    counts = {s: sum(1 for f in fs if f["severity"] == s) for s in SEVS}
    worst = next((s for s in SEVS if counts[s]), None)

    def img(fid):
        if tpl is None:
            return ""
        try:
            data = _blob(vault, fid)
            im = Image.from_blob(data)  # python-docx la rechazaría al guardar; mejor omitirla aquí
            ratio = im.px_height / max(im.px_width, 1)
            return InlineImage(
                tpl, io.BytesIO(data), width=Mm(min(150, 165 / ratio) if ratio else 150)
            )
        except Exception:  # noqa: BLE001
            return ""

    return {
        "proyecto": p["name"],
        "codigo": p["code"],
        "servicio": p.get("service") or "",
        "cliente": p["company"] or p["contact_name"] or p["name"],
        "contacto": p.get("contact_name") or "",
        "periodo": _period(p, t),
        "fecha_inicio": _date(p.get("start_date"), t),
        "fecha_fin": _date(p.get("end_date"), t),
        "fecha_informe": _date(
            cfg["report_date"] or p.get("report_date") or date.today().isoformat(), t
        ),
        "version": cfg["version"],
        "tipo": "retest" if cfg["kind"] == "retest" else "inicial",
        "autor": b["name"],
        "cargo": b["role"],
        "empresa": b["company"],
        "correo": b["email"],
        "web": b["web"],
        "logo": img(b["logo"]) if b["logo"] else "",
        "riesgo_general": t["risk"][worst],
        "total_hallazgos": len(fs),
        "conteo": {t["sev"][s]: counts[s] for s in SEVS},
        "criticos": counts["critica"],
        "altos": counts["alta"],
        "medios": counts["media"],
        "bajos": counts["baja"],
        "informativos": counts["informativa"],
        "resumen_ejecutivo": _plain(cfg["exec_summary"]),
        "conclusiones": _plain(cfg["conclusions"]),
        "alcance": [
            {"activo": s["value"], "tipo": s["type"], "entorno": s["env"], "notas": s["notes"]}
            for s in d["scope"]
            if s["in_scope"]
        ],
        "fuera_de_alcance": [s["value"] for s in d["scope"] if not s["in_scope"]],
        "hallazgos": [
            {
                "id": f["code"],
                "titulo": f["title"],
                "severidad": t["sev"][f["severity"]],
                "cvss": f"{f['cvss_score']:.1f}" if f["cvss_score"] is not None else "",
                "vector": f["cvss_vector"],
                "activo": f["asset"],
                "cwe": f["cwe"],
                "estado": t["status"][f["status"]],
                "descripcion": _plain(f["description"]),
                "pasos": _plain(f["steps"]),
                "impacto": _plain(f["impact"]),
                "recomendacion": _plain(f["recommendation"]),
                "referencias": _plain(f["refs"]),
                "plazo": t["deadlines"][f["severity"]],
                "retest": f["retest_note"],
                "retest_fecha": _date(f["retest_at"], t) if f["retest_at"] else "",
                "evidencias": [
                    {"imagen": img(e["file_id"]), "descripcion": e["caption"] or e["name"]}
                    for e in f["evidence"]
                    if (e["mime"] or "").startswith("image/")
                ],
            }
            for f in fs
        ],
        "bitacora": [
            {
                "fecha": datetime.fromisoformat(e["ts"]).strftime("%d/%m/%Y %H:%M"),
                "ip": e["source_ip"],
                "objetivo": e["target"],
                "herramienta": e["tool"],
                "actividad": e["activity"],
                "resultado": e["result"],
            }
            for e in sorted(d["log"]["items"], key=lambda e: e["ts"])
        ],
    }


def build_custom(vault: "Vault", pid: str, tid: str) -> tuple[str, bytes]:
    from docxtpl import DocxTemplate
    from jinja2.sandbox import SandboxedEnvironment

    with vault.conn() as con:
        r = db.row(con.execute("SELECT file_id FROM report_templates WHERE id = ?", (tid,)))
    if not r:
        raise ProjectError("Plantilla no encontrada.", 404)
    tpl = DocxTemplate(io.BytesIO(_blob(vault, r["file_id"])))
    try:
        # Entorno aislado: una plantilla compartida por otra persona no puede ejecutar código.
        tpl.render(context(vault, pid, tpl), jinja_env=SandboxedEnvironment(autoescape=True))
    except Exception as e:  # noqa: BLE001
        raise ProjectError(f"La plantilla tiene un error: {str(e)[:200]}") from None
    buf = io.BytesIO()
    tpl.save(buf)
    p = report.data(vault, pid)
    return _filename(p["project"], p["cfg"]), buf.getvalue()


def sample_template() -> bytes:
    """Plantilla de ejemplo con los marcadores principales, para usarla de punto de partida."""
    doc = Document()
    doc.styles["Normal"].font.name = FONT
    for text, size, bold in (
        ("{{ logo }}", 10, False),
        ("{{ proyecto }}", 26, True),
        ("Informe para {{ cliente }} · {{ periodo }}", 12, False),
        ("Versión {{ version }} · {{ fecha_informe }} · {{ autor }} ({{ empresa }})", 10, False),
        ("Resumen ejecutivo", 16, True),
        (
            "Riesgo general: {{ riesgo_general }} · {{ total_hallazgos }} hallazgos ({{ criticos }} críticos, {{ altos }} altos, {{ medios }} medios, {{ bajos }} bajos)",
            10,
            False,
        ),
        ("{{ resumen_ejecutivo }}", 10, False),
        ("Alcance", 16, True),
        ("{%p for a in alcance %}", 10, False),
        ("• {{ a.activo }} ({{ a.tipo }})", 10, False),
        ("{%p endfor %}", 10, False),
        ("Hallazgos", 16, True),
        ("{%p for h in hallazgos %}", 10, False),
        ("{{ h.id }} · {{ h.titulo }}", 14, True),
        (
            "Severidad: {{ h.severidad }} {{ h.cvss }} · Estado: {{ h.estado }} · Activo: {{ h.activo }}",
            10,
            False,
        ),
        ("Descripción", 11, True),
        ("{{ h.descripcion }}", 10, False),
        ("Pasos para reproducir", 11, True),
        ("{{ h.pasos }}", 10, False),
        ("Impacto", 11, True),
        ("{{ h.impacto }}", 10, False),
        ("{%p for e in h.evidencias %}", 10, False),
        ("{{ e.imagen }}", 10, False),
        ("{{ e.descripcion }}", 9, False),
        ("{%p endfor %}", 10, False),
        ("Recomendación", 11, True),
        ("{{ h.recomendacion }}", 10, False),
        ("{%p endfor %}", 10, False),
    ):
        par = doc.add_paragraph()
        r = par.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
