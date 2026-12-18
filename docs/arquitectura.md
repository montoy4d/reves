# Arquitectura

Documento vivo; se completa en la fase de diseño técnico.

| Parte | Tecnología |
|---|---|
| Servidor local | Python 3.11+ con FastAPI y Uvicorn |
| Interfaz | Svelte, compilada a archivos estáticos que sirve el mismo servidor |
| Datos | SQLite cifrado con SQLCipher |
| Contraseña maestra | Argon2id |
| Archivos adjuntos | AES-256-GCM, con huella sha256 |
| Informes | docxtpl con las plantillas de Word del usuario |
| Instalación | `pipx install reves` |

## Reglas de seguridad de la base

- El servidor solo escucha en `127.0.0.1`.
- La cabecera `Host` se valida (protección contra DNS rebinding).
- Cabeceras de seguridad estrictas en todas las respuestas (CSP, sin caché, sin marcos).
- Sin documentación de la API expuesta.
