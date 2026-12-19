"""Biblioteca de hallazgos reutilizables y de comandos para la pestaña Herramientas."""

import re
import uuid
from typing import TYPE_CHECKING

from reves import db, findings
from reves.projects import ProjectError, now

if TYPE_CHECKING:
    from reves.vault import Vault

TEXT = (
    ("title", 200, "El título"),
    ("cwe", 120, "El CWE"),
    ("description", 50000, "La descripción"),
    ("impact", 20000, "El impacto"),
    ("steps", 50000, "Los pasos"),
    ("recommendation", 20000, "La recomendación"),
    ("refs", 5000, "Las referencias"),
)

# Hallazgos frecuentes, redactados de forma genérica para adaptarlos a cada proyecto.
SEED = [
    {
        "title": "Referencia directa insegura a objetos (IDOR)",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-639 · IDOR (clave controlada por el usuario)",
        "description": "La aplicación devuelve recursos a partir de un identificador enviado por el usuario sin verificar que el recurso le pertenece o que tiene permiso para verlo.",
        "impact": "Un usuario autenticado puede acceder a información de otros usuarios cambiando el identificador en la petición, lo que expone datos personales o confidenciales.",
        "steps": "1. Inicia sesión como el usuario A y abre un recurso propio.\n2. Intercepta la petición y anota el identificador.\n3. Cambia el identificador por el de un recurso del usuario B.\n4. Observa que el servidor responde con los datos del usuario B.",
        "recommendation": "Validar en el servidor, en cada petición, que el recurso solicitado pertenece al usuario de la sesión o que este tiene permiso explícito. Usar identificadores no predecibles solo como defensa adicional.",
        "refs": "- OWASP Top 10:2021 · A01 Broken Access Control\n- OWASP WSTG · ATHZ-04",
    },
    {
        "title": "Inyección SQL",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        "cwe": "CWE-89 · Inyección SQL",
        "description": "Un parámetro de la aplicación se incorpora sin validar en una consulta SQL, lo que permite alterar su lógica.",
        "impact": "Un atacante puede leer, modificar o eliminar información de la base de datos y, según la configuración, ejecutar comandos en el servidor.",
        "steps": "1. Envía una comilla simple en el parámetro afectado.\n2. Observa el error de sintaxis o el cambio de comportamiento.\n3. Confirma la inyección con una condición booleana o de tiempo.",
        "recommendation": "Usar consultas parametrizadas o un ORM en todo el acceso a datos. Aplicar el mínimo privilegio a la cuenta de la base de datos y no mostrar errores detallados al usuario.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · SQL Injection Prevention",
    },
    {
        "title": "Cross-site scripting (XSS) reflejado",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N",
        "cwe": "CWE-79 · Cross-site scripting (XSS)",
        "description": "Un parámetro de la petición se refleja en la respuesta HTML sin codificar, lo que permite inyectar código JavaScript.",
        "impact": "Un atacante puede ejecutar código en el navegador de la víctima mediante un enlace manipulado: robar la sesión, cambiar el contenido o realizar acciones en su nombre.",
        "steps": "1. Envía una cadena de prueba en el parámetro afectado.\n2. Verifica que se refleja sin codificar en la respuesta.\n3. Confirma la ejecución con una carga inocua, por ejemplo `alert(document.domain)`.",
        "recommendation": "Codificar la salida según el contexto (HTML, atributo, JavaScript, URL). Aplicar una Content-Security-Policy restrictiva y marcar las cookies de sesión como HttpOnly.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · XSS Prevention",
    },
    {
        "title": "Cross-site scripting (XSS) almacenado",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:N/VI:N/VA:N/SC:H/SI:H/SA:N",
        "cwe": "CWE-79 · Cross-site scripting (XSS)",
        "description": "La aplicación guarda contenido enviado por un usuario y lo muestra a otros usuarios sin codificarlo, lo que permite inyectar JavaScript persistente.",
        "impact": "Cualquier usuario que vea el contenido ejecuta el código del atacante, lo que permite robar sesiones, incluidas las de administradores, o realizar acciones en su nombre.",
        "steps": "1. Guarda una carga de prueba en el campo afectado.\n2. Abre la página donde se muestra el contenido con otro usuario.\n3. Observa que el código se ejecuta.",
        "recommendation": "Codificar la salida según el contexto, sanear el HTML permitido con una librería probada y aplicar una Content-Security-Policy restrictiva.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · XSS Prevention",
    },
    {
        "title": "Credenciales por defecto",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        "cwe": "CWE-1392 · Credenciales por defecto",
        "description": "Un servicio o panel de administración acepta las credenciales que trae de fábrica.",
        "impact": "Cualquier persona con acceso a la red puede tomar el control del servicio afectado.",
        "steps": "1. Identifica el producto y su versión.\n2. Prueba las credenciales documentadas por el fabricante.\n3. Confirma el acceso administrativo.",
        "recommendation": "Cambiar todas las credenciales por defecto antes de poner un sistema en producción, restringir el acceso a los paneles administrativos y revisar periódicamente el inventario.",
        "refs": "- OWASP Top 10:2021 · A07 Identification and Authentication Failures",
    },
    {
        "title": "Ausencia de límite de intentos de inicio de sesión",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-307 · Sin límite de intentos",
        "description": "El formulario de inicio de sesión no limita ni retrasa los intentos fallidos.",
        "impact": "Facilita ataques de fuerza bruta y de relleno de credenciales contra las cuentas de los usuarios.",
        "steps": "1. Envía varios intentos fallidos seguidos para una misma cuenta.\n2. Observa que el servidor no bloquea, no retrasa ni pide un desafío adicional.",
        "recommendation": "Limitar los intentos por cuenta y por origen, añadir retrasos progresivos, ofrecer autenticación multifactor y alertar sobre patrones anómalos.",
        "refs": "- OWASP WSTG · ATHN-03\n- NIST SP 800-63B",
    },
    {
        "title": "Enumeración de usuarios",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-204 · Respuestas distintas que revelan información",
        "description": "La aplicación responde de forma distinta cuando un usuario existe y cuando no, en el inicio de sesión, el registro o la recuperación de contraseña.",
        "impact": "Un atacante puede obtener una lista de usuarios válidos y usarla en ataques de fuerza bruta o de ingeniería social.",
        "steps": "1. Envía la petición con un usuario existente y con uno inexistente.\n2. Compara los mensajes, los códigos de estado o los tiempos de respuesta.",
        "recommendation": "Devolver el mismo mensaje y el mismo tiempo de respuesta en todos los casos, por ejemplo: «Si la cuenta existe, recibirás un correo».",
        "refs": "- OWASP WSTG · IDNT-04",
    },
    {
        "title": "Cabeceras de seguridad ausentes",
        "severity": "baja",
        "cwe": "CWE-16 · Configuración insegura",
        "description": "Las respuestas del servidor no incluyen cabeceras de seguridad recomendadas, como Content-Security-Policy, Strict-Transport-Security o X-Content-Type-Options.",
        "impact": "Reduce las defensas del navegador frente a XSS, clickjacking y ataques de degradación a HTTP.",
        "steps": "1. Revisa las cabeceras de respuesta de las páginas principales.\n2. Anota las cabeceras ausentes o mal configuradas.",
        "recommendation": "Configurar en el servidor web o en la aplicación las cabeceras Content-Security-Policy, Strict-Transport-Security, X-Content-Type-Options, Referrer-Policy y frame-ancestors.",
        "refs": "- OWASP Secure Headers Project",
    },
    {
        "title": "Componentes con vulnerabilidades conocidas",
        "severity": "media",
        "cwe": "CWE-1104 · Componentes desactualizados",
        "description": "Se identificaron versiones de software o librerías con vulnerabilidades públicas.",
        "impact": "Un atacante puede aprovechar vulnerabilidades documentadas, a veces con exploits públicos, contra el componente afectado.",
        "steps": "1. Identifica el componente y su versión.\n2. Cruza la versión con las bases de datos de vulnerabilidades (CVE).",
        "recommendation": "Actualizar el componente a una versión soportada, mantener un inventario de dependencias y suscribirse a los avisos de seguridad del fabricante.",
        "refs": "- OWASP Top 10:2021 · A06 Vulnerable and Outdated Components",
    },
    {
        "title": "Configuración TLS débil",
        "severity": "baja",
        "cwe": "CWE-326 · Cifrado débil",
        "description": "El servidor acepta versiones de protocolo o suites de cifrado obsoletas.",
        "impact": "Debilita la confidencialidad de las comunicaciones frente a atacantes con posición privilegiada en la red.",
        "steps": "1. Analiza la configuración TLS del servicio con testssl.sh u otra herramienta similar.\n2. Anota los protocolos y suites débiles aceptados.",
        "recommendation": "Desactivar TLS 1.0 y 1.1 y las suites débiles; usar TLS 1.2 o superior con suites modernas y HSTS.",
        "refs": "- Mozilla SSL Configuration Generator",
    },
]

# La misma biblioteca en inglés: se usa si la interfaz está en inglés la primera vez que se abre.
SEED_EN = [
    {
        "title": "Insecure direct object reference (IDOR)",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-639 · Authorization bypass through user-controlled key",
        "description": "The application returns resources based on an identifier sent by the user without verifying that the resource belongs to them or that they are allowed to see it.",
        "impact": "An authenticated user can access other users' information by changing the identifier in the request, exposing personal or confidential data.",
        "steps": "1. Log in as user A and open one of your own resources.\n2. Intercept the request and note the identifier.\n3. Replace it with the identifier of a resource owned by user B.\n4. Observe that the server responds with user B's data.",
        "recommendation": "Validate on the server, on every request, that the requested resource belongs to the session user or that they have explicit permission. Use unpredictable identifiers only as an additional defense.",
        "refs": "- OWASP Top 10:2021 · A01 Broken Access Control\n- OWASP WSTG · ATHZ-04",
    },
    {
        "title": "SQL injection",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        "cwe": "CWE-89 · SQL injection",
        "description": "An application parameter is included in an SQL query without validation, which allows its logic to be altered.",
        "impact": "An attacker can read, modify or delete database information and, depending on the configuration, execute commands on the server.",
        "steps": "1. Send a single quote in the affected parameter.\n2. Observe the syntax error or the change in behavior.\n3. Confirm the injection with a boolean or time-based condition.",
        "recommendation": "Use parameterized queries or an ORM for all data access. Apply least privilege to the database account and don't show detailed errors to users.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · SQL Injection Prevention",
    },
    {
        "title": "Reflected cross-site scripting (XSS)",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N",
        "cwe": "CWE-79 · Cross-site scripting (XSS)",
        "description": "A request parameter is reflected in the HTML response without encoding, which allows JavaScript to be injected.",
        "impact": "An attacker can run code in the victim's browser through a crafted link: steal the session, change the content or perform actions on their behalf.",
        "steps": "1. Send a test string in the affected parameter.\n2. Check that it is reflected unencoded in the response.\n3. Confirm execution with a harmless payload, for example `alert(document.domain)`.",
        "recommendation": "Encode output for its context (HTML, attribute, JavaScript, URL). Apply a restrictive Content-Security-Policy and mark session cookies as HttpOnly.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · XSS Prevention",
    },
    {
        "title": "Stored cross-site scripting (XSS)",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:N/VI:N/VA:N/SC:H/SI:H/SA:N",
        "cwe": "CWE-79 · Cross-site scripting (XSS)",
        "description": "The application stores content submitted by a user and shows it to other users without encoding, which allows persistent JavaScript to be injected.",
        "impact": "Any user who views the content runs the attacker's code, allowing sessions to be stolen, including administrators', or actions to be performed on their behalf.",
        "steps": "1. Save a test payload in the affected field.\n2. Open the page that shows the content with another user.\n3. Observe that the code runs.",
        "recommendation": "Encode output for its context, sanitize allowed HTML with a proven library and apply a restrictive Content-Security-Policy.",
        "refs": "- OWASP Top 10:2021 · A03 Injection\n- OWASP Cheat Sheet · XSS Prevention",
    },
    {
        "title": "Default credentials",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        "cwe": "CWE-1392 · Use of default credentials",
        "description": "A service or administration panel accepts its factory credentials.",
        "impact": "Anyone with network access can take control of the affected service.",
        "steps": "1. Identify the product and its version.\n2. Try the credentials documented by the vendor.\n3. Confirm administrative access.",
        "recommendation": "Change all default credentials before putting a system into production, restrict access to administration panels and review the inventory regularly.",
        "refs": "- OWASP Top 10:2021 · A07 Identification and Authentication Failures",
    },
    {
        "title": "No limit on login attempts",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-307 · Improper restriction of excessive authentication attempts",
        "description": "The login form doesn't limit or delay failed attempts.",
        "impact": "It makes brute-force and credential-stuffing attacks against user accounts easier.",
        "steps": "1. Send several failed attempts in a row for the same account.\n2. Observe that the server doesn't block, delay or ask for an additional challenge.",
        "recommendation": "Limit attempts per account and per source, add progressive delays, offer multi-factor authentication and alert on anomalous patterns.",
        "refs": "- OWASP WSTG · ATHN-03\n- NIST SP 800-63B",
    },
    {
        "title": "User enumeration",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N",
        "cwe": "CWE-204 · Observable response discrepancy",
        "description": "The application responds differently when a user exists and when it doesn't, in login, registration or password recovery.",
        "impact": "An attacker can obtain a list of valid users and use it in brute-force or social engineering attacks.",
        "steps": "1. Send the request with an existing user and with a non-existent one.\n2. Compare the messages, status codes or response times.",
        "recommendation": "Return the same message and the same response time in every case, for example: «If the account exists, you will receive an email».",
        "refs": "- OWASP WSTG · IDNT-04",
    },
    {
        "title": "Missing security headers",
        "severity": "baja",
        "cwe": "CWE-16 · Configuration",
        "description": "Server responses don't include recommended security headers, such as Content-Security-Policy, Strict-Transport-Security or X-Content-Type-Options.",
        "impact": "It weakens browser defenses against XSS, clickjacking and HTTP downgrade attacks.",
        "steps": "1. Review the response headers of the main pages.\n2. Note the missing or misconfigured headers.",
        "recommendation": "Configure the Content-Security-Policy, Strict-Transport-Security, X-Content-Type-Options, Referrer-Policy and frame-ancestors headers in the web server or the application.",
        "refs": "- OWASP Secure Headers Project",
    },
    {
        "title": "Components with known vulnerabilities",
        "severity": "media",
        "cwe": "CWE-1104 · Use of unmaintained third-party components",
        "description": "Software versions or libraries with public vulnerabilities were identified.",
        "impact": "An attacker can exploit documented vulnerabilities, sometimes with public exploits, against the affected component.",
        "steps": "1. Identify the component and its version.\n2. Check the version against vulnerability databases (CVE).",
        "recommendation": "Update the component to a supported version, keep an inventory of dependencies and subscribe to the vendor's security advisories.",
        "refs": "- OWASP Top 10:2021 · A06 Vulnerable and Outdated Components",
    },
    {
        "title": "Weak TLS configuration",
        "severity": "baja",
        "cwe": "CWE-326 · Inadequate encryption strength",
        "description": "The server accepts obsolete protocol versions or cipher suites.",
        "impact": "It weakens the confidentiality of communications against attackers with a privileged position on the network.",
        "steps": "1. Analyze the service's TLS configuration with testssl.sh or a similar tool.\n2. Note the weak protocols and suites accepted.",
        "recommendation": "Disable TLS 1.0 and 1.1 and weak suites; use TLS 1.2 or later with modern suites and HSTS.",
        "refs": "- Mozilla SSL Configuration Generator",
    },
]
COMMAND_NAMES_EN = [
    "Full TCP port scan",
    "Versions and default scripts",
    "UDP scan (top 100)",
    "Passive subdomains",
    "Live web hosts",
    "Directory fuzzing",
    "Template scan",
    "SQL injection in a parameter",
    "TLS configuration",
    "HTTP headers",
    "SMB shares",
    "BloodHound collection",
    "Reverse shell listener",
]

# Comandos frecuentes. Variables: {objetivo}, {url}, {dominio}, {puerto}, {lhost}, {wordlist}, {usuario}.
COMMANDS = [
    (
        "Escaneo completo de puertos TCP",
        "nmap",
        "nmap -p- --min-rate 2000 -Pn -oA nmap/full {objetivo}",
        "reconocimiento",
    ),
    (
        "Versiones y scripts por defecto",
        "nmap",
        "nmap -sC -sV -p {puerto} -Pn -oA nmap/servicios {objetivo}",
        "reconocimiento",
    ),
    (
        "Escaneo UDP (top 100)",
        "nmap",
        "nmap -sU --top-ports 100 -Pn -oA nmap/udp {objetivo}",
        "reconocimiento",
    ),
    (
        "Subdominios pasivos",
        "subfinder",
        "subfinder -d {dominio} -silent -o subdominios.txt",
        "reconocimiento",
    ),
    (
        "Hosts web activos",
        "httpx",
        "httpx -l subdominios.txt -title -tech-detect -status-code -o vivos.txt",
        "reconocimiento",
    ),
    (
        "Fuzzing de directorios",
        "ffuf",
        "ffuf -u {url}/FUZZ -w {wordlist} -mc 200,204,301,302,307,401,403 -o ffuf.json",
        "web",
    ),
    (
        "Escaneo de plantillas",
        "nuclei",
        "nuclei -u {url} -severity low,medium,high,critical -o nuclei.txt",
        "web",
    ),
    (
        "Inyección SQL en un parámetro",
        "sqlmap",
        'sqlmap -u "{url}" --batch --risk 1 --level 1',
        "web",
    ),
    ("Configuración TLS", "testssl.sh", "testssl.sh --quiet {dominio}", "web"),
    ("Cabeceras HTTP", "curl", "curl -sS -I {url}", "web"),
    (
        "Recursos SMB",
        "NetExec",
        "nxc smb {objetivo} -u '{usuario}' -p '' --shares",
        "infraestructura",
    ),
    (
        "Recolección para BloodHound",
        "bloodhound-python",
        "bloodhound-python -d {dominio} -u '{usuario}' -c All -ns {objetivo}",
        "active_directory",
    ),
    ("Listener para conexiones inversas", "netcat", "rlwrap nc -lvnp 4444", "explotacion"),
]


def _clean(data: dict) -> dict:
    out = {}
    for key, limit, label in TEXT:
        if key in data:
            v = str(data[key] or "").strip()
            if len(v) > limit:
                raise ProjectError(f"{label} es demasiado largo.")
            out[key] = v
    if "title" in out and not out["title"]:
        raise ProjectError("La plantilla necesita un título.")
    if "severity" in data:
        if data["severity"] not in findings.SEVERITIES:
            raise ProjectError("Severidad no válida.")
        out["severity"] = data["severity"]
    if "cvss_vector" in data:
        vec = str(data["cvss_vector"] or "").strip()
        out["cvss_vector"] = vec
        out["cvss_score"] = findings.cvss40(vec) if vec else None
        if vec:
            out["severity"] = findings.severity_of(out["cvss_score"])
    return out


def _seed(con, lang: str = "es") -> None:
    if db.get_setting(con, "library_seeded") == "1":
        return
    en = lang == "en"
    for item in SEED_EN if en else SEED:
        f = _clean({"severity": "media", **item})
        row = {"id": uuid.uuid4().hex, "created_at": now(), "updated_at": now(), **f}
        cols = ", ".join(row)
        con.execute(
            f"INSERT INTO finding_templates({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
            row,
        )
    for i, (name, tool, cmd, cat) in enumerate(COMMANDS):
        name = COMMAND_NAMES_EN[i] if en else name
        con.execute(
            "INSERT INTO commands(id, name, tool, command, category, position, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, name, tool, cmd, cat, i, now()),
        )
    db.set_setting(con, "library_seeded", "1")


# --- hallazgos ------------------------------------------------------------------------
def list_templates(vault: "Vault", lang: str = "es") -> list[dict]:
    with vault.conn() as con:
        _seed(con, lang)
        return db.rows(
            con.execute(
                "SELECT * FROM finding_templates ORDER BY "  # noqa: S608 - ORDER es una constante
                f"{findings.ORDER} END, title COLLATE NOCASE"
            )
        )


def _tpl(con, tid: str) -> dict:
    t = db.row(con.execute("SELECT * FROM finding_templates WHERE id = ?", (tid,)))
    if not t:
        raise ProjectError("Plantilla no encontrada.", 404)
    return t


def save_template(vault: "Vault", data: dict, tid: str | None = None) -> dict:
    fields = _clean(data)
    with vault.conn() as con:
        if tid:
            _tpl(con, tid)
            if fields:
                fields["updated_at"] = now()
                sets = ", ".join(f"{k} = :{k}" for k in fields)
                q = f"UPDATE finding_templates SET {sets} WHERE id = :id"  # noqa: S608
                con.execute(q, {**fields, "id": tid})
        else:
            if not fields.get("title"):
                raise ProjectError("La plantilla necesita un título.")
            tid = uuid.uuid4().hex
            row = {
                "id": tid,
                "severity": "media",
                "created_at": now(),
                "updated_at": now(),
                **fields,
            }
            cols = ", ".join(row)
            con.execute(
                f"INSERT INTO finding_templates({cols}) VALUES({', '.join(':' + c for c in row)})",  # noqa: S608
                row,
            )
        return _tpl(con, tid)


def delete_template(vault: "Vault", tid: str) -> None:
    with vault.conn() as con:
        _tpl(con, tid)
        con.execute("DELETE FROM finding_templates WHERE id = ?", (tid,))


def from_finding(vault: "Vault", pid: str, fid: str) -> dict:
    """Guarda un hallazgo de un proyecto en la biblioteca, sin el activo ni el estado."""
    with vault.conn() as con:
        f = db.row(
            con.execute("SELECT * FROM findings WHERE id = ? AND project_id = ?", (fid, pid))
        )
    if not f:
        raise ProjectError("Hallazgo no encontrado.", 404)
    keys = (
        "title",
        "severity",
        "cvss_vector",
        "cwe",
        "description",
        "impact",
        "steps",
        "recommendation",
        "refs",
    )
    with vault.conn() as con:
        same = db.row(
            con.execute(
                "SELECT id FROM finding_templates WHERE lower(title) = lower(?)", (f["title"],)
            )
        )
    # Si ya existe una plantilla con ese título, se actualiza en lugar de duplicarla.
    tpl = save_template(vault, {k: f[k] for k in keys}, same["id"] if same else None)
    return {**tpl, "updated": bool(same)}


def apply(vault: "Vault", pid: str, tid: str, asset: str = "") -> dict:
    """Crea un hallazgo en el proyecto a partir de una plantilla."""
    with vault.conn() as con:
        t = _tpl(con, tid)
        con.execute("UPDATE finding_templates SET uses = uses + 1 WHERE id = ?", (tid,))
    keys = (
        "title",
        "severity",
        "cvss_vector",
        "cwe",
        "description",
        "impact",
        "steps",
        "recommendation",
        "refs",
    )
    return findings.save_finding(vault, pid, {**{k: t[k] for k in keys}, "asset": asset})


# --- comandos -------------------------------------------------------------------------
CATEGORIES = (
    "reconocimiento",
    "web",
    "infraestructura",
    "active_directory",
    "explotacion",
    "general",
)
VARS = ("objetivo", "url", "dominio", "puerto", "lhost", "wordlist", "usuario")


def list_commands(vault: "Vault", lang: str = "es") -> list[dict]:
    with vault.conn() as con:
        _seed(con, lang)
        return db.rows(con.execute("SELECT * FROM commands ORDER BY position, created_at"))


def save_command(vault: "Vault", data: dict, cid: str | None = None) -> dict:
    out = {}
    for key, limit, label, required in (
        ("name", 120, "El nombre", True),
        ("tool", 60, "La herramienta", False),
        ("command", 2000, "El comando", True),
        ("notes", 2000, "La nota", False),
    ):
        if key in data:
            v = str(data[key] or "").strip()
            if required and not v:
                raise ProjectError(f"{label} es obligatorio.")
            if len(v) > limit:
                raise ProjectError(f"{label} es demasiado largo.")
            out[key] = v
    if "category" in data:
        if data["category"] not in CATEGORIES:
            raise ProjectError("Categoría no válida.")
        out["category"] = data["category"]
    unknown = set(re.findall(r"\{(\w+)\}", out.get("command", ""))) - set(VARS)
    if unknown:
        raise ProjectError(
            f"Variable desconocida: {{{sorted(unknown)[0]}}}. Usa: "
            + ", ".join("{" + v + "}" for v in VARS)
        )
    with vault.conn() as con:
        if cid:
            if not con.execute("SELECT 1 FROM commands WHERE id = ?", (cid,)).fetchone():
                raise ProjectError("Comando no encontrado.", 404)
            if out:
                sets = ", ".join(f"{k} = :{k}" for k in out)
                con.execute(f"UPDATE commands SET {sets} WHERE id = :id", {**out, "id": cid})  # noqa: S608
        else:
            if not out.get("name") or not out.get("command"):
                raise ProjectError("El comando necesita un nombre y el comando.")
            cid = uuid.uuid4().hex
            (pos,) = con.execute("SELECT coalesce(max(position), 0) + 1 FROM commands").fetchone()
            con.execute(
                "INSERT INTO commands(id, name, tool, command, category, notes, position, "
                "created_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    cid,
                    out["name"],
                    out.get("tool", ""),
                    out["command"],
                    out.get("category", "general"),
                    out.get("notes", ""),
                    pos,
                    now(),
                ),
            )
        return db.row(con.execute("SELECT * FROM commands WHERE id = ?", (cid,)))


def delete_command(vault: "Vault", cid: str) -> None:
    with vault.conn() as con:
        con.execute("DELETE FROM commands WHERE id = ?", (cid,))
