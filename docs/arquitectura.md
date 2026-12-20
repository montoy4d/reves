# Arquitectura

Documento vivo. Resume cómo se organiza Reves; el detalle de cifrado, estados y modelo de datos está en [diseno-tecnico.md](diseno-tecnico.md) y el despliegue en contenedor en [despliegue-docker.md](despliegue-docker.md).

> Los diagramas usan [Mermaid](https://mermaid.js.org) y GitHub los muestra directamente. En VS Code puedes verlos con la extensión *Markdown Preview Mermaid Support*.

| Parte | Tecnología |
|---|---|
| Servidor local | Python 3.11+ con FastAPI y Uvicorn |
| Interfaz | Svelte 5 + Vite, compilada a archivos estáticos que sirve el mismo servidor |
| Datos | SQLite cifrado con SQLCipher (`sqlcipher3`) |
| Contraseña maestra | Argon2id (`argon2-cffi`) |
| Archivos adjuntos | AES-256-GCM por bloques, con huella sha256 (`cryptography`) |
| Informes | PDF desde el navegador; Word con `python-docx` y `docxtpl` (plantillas del usuario) |
| Instalación | `pipx install …` o Docker (`docker compose up -d`) |

## Vista general

```mermaid
flowchart LR
    user(["Pentester"])
    subgraph equipo["Equipo del usuario"]
        browser["Navegador"]
        subgraph proc["Proceso reves (un solo proceso)"]
            uvicorn["Uvicorn<br/>127.0.0.1:7340"]
            api["FastAPI<br/>/api/*"]
            spa["Interfaz Svelte<br/>/ y /assets"]
            vault["Vault<br/>DEK en memoria"]
        end
        disk[("~/.reves o /data<br/>bóveda cifrada")]
    end
    internet(("Internet"))

    user --> browser
    browser -- "HTTP local + cookie de sesión + CSRF" --> uvicorn
    uvicorn --> api & spa
    api --> vault
    vault -- "SQLCipher + AES-256-GCM" --> disk
    proc -. "sin telemetría ni conexiones salientes" .-x internet
```

- Un solo proceso sirve la API y la interfaz: no hay base de datos externa ni servicios adicionales.
- La interfaz viaja compilada dentro del paquete Python (`src/reves/static`), así que el usuario no necesita Node.
- Ninguna conexión externa: fuentes, iconos y scripts se incluyen en el paquete.

## Módulos del servidor

```mermaid
flowchart TB
    cli["cli.py<br/>comando reves"] --> app
    config["config.py<br/>host, puerto, datos"] -.-> cli & app

    subgraph http["Capa HTTP"]
        app["app.py<br/>FastAPI · middlewares · rutas de bóveda, seguridad, ajustes y respaldos"]
        routers["api_projects.py<br/>routers por dominio"]
    end

    subgraph dominio["Dominio"]
        projects["projects.py<br/>proyectos, etapas, alcance, documentos"]
        logbook["logbook.py<br/>bitácora"]
        notes["notes.py<br/>notas"]
        findings["findings.py + cvss4.py<br/>hallazgos y evidencias"]
        bounty["bounty.py<br/>reportes de bug bounty"]
        practice["practice.py<br/>CTF y laboratorios"]
        catalog["catalog.py<br/>catálogos"]
        library["library.py<br/>biblioteca y comandos"]
        report["report.py + wordexport.py<br/>informes"]
    end

    subgraph nucleo["Núcleo de seguridad y persistencia"]
        vault["vault.py<br/>estados, sesiones, PIN, bloqueo"]
        crypto["crypto.py<br/>Argon2id, HKDF, AES-GCM"]
        db["db.py<br/>SQLCipher + migraciones"]
        files["files.py<br/>blobs cifrados"]
        backups["backups.py<br/>.reves"]
        storage["storage.py<br/>permisos, lock"]
    end

    app --> routers --> projects & logbook & notes & findings & bounty & practice & catalog & library & report
    app --> vault & backups
    projects & logbook & notes & findings & bounty & practice & catalog & library & report --> db
    findings & projects & notes & practice & report --> files
    vault --> crypto & db & storage
    files --> crypto & storage
    backups --> db & storage
```

## Recorrido de una petición

Toda petición pasa por las mismas defensas antes de llegar a los datos.

```mermaid
sequenceDiagram
    autonumber
    participant B as Navegador
    participant TH as TrustedHostMiddleware
    participant G as guard (middleware)
    participant R as Router FastAPI
    participant V as Vault
    participant D as SQLCipher / blobs

    B->>TH: POST /api/projects (Host, Origin, Cookie, X-Reves, X-Reves-CSRF)
    alt Host no es 127.0.0.1 / localhost
        TH-->>B: 400 Invalid host header
    end
    TH->>G: petición
    alt Origin ajeno
        G-->>B: 403 Origen no permitido
    else falta X-Reves: 1 (método que modifica)
        G-->>B: 403 Petición rechazada
    else CSRF no coincide con la sesión
        G-->>B: 403 Sesión no válida
    end
    G->>R: petición válida
    R->>V: require_open()
    alt bóveda bloqueada o cerrada
        V-->>B: 423 La bóveda está bloqueada
    end
    V->>D: consulta con la DEK en memoria
    D-->>R: datos descifrados
    R-->>G: respuesta JSON
    G-->>B: respuesta + cabeceras de seguridad (CSP, no-store, DENY)
```

## Formas de ejecutarlo

```mermaid
flowchart LR
    subgraph pipx["pipx (nativo)"]
        p1["reves"] --> p2["Uvicorn en 127.0.0.1:7340"] --> p3[("~/.reves")]
    end
    subgraph docker["Docker Compose"]
        d1["docker compose up -d"] --> d2["Contenedor sin privilegios<br/>0.0.0.0:7340 interno"]
        d2 --> d3[("Volumen reves-data → /data")]
        d4(["Anfitrión: 127.0.0.1:7340"]) --> d2
    end
```

En ambos casos el resultado es el mismo: Reves solo es accesible desde el propio equipo. Detalles en [despliegue-docker.md](despliegue-docker.md).

## Reglas de seguridad de la base

- El servidor solo es accesible desde `127.0.0.1` (en Docker, el puerto se publica únicamente en el loopback del anfitrión).
- `--host` / `REVES_HOST` solo aceptan direcciones IP literales; cualquier valor distinto de loopback muestra un aviso.
- La cabecera `Host` se valida (protección contra DNS rebinding) y el `Origin` también.
- Peticiones que modifican datos exigen la cabecera `X-Reves` y el token CSRF de la sesión.
- Cabeceras de seguridad estrictas en todas las respuestas (CSP, sin caché, sin marcos).
- Sin documentación de la API expuesta (`/docs`, `/redoc` y `/openapi.json` desactivados).
