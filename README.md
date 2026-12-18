<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img src="assets/logo-light.png" alt="revǝs" width="360">
</picture>

**El expediente completo de cada pentest, local y cifrado.**

![Estado](https://img.shields.io/badge/estado-en%20desarrollo-e0343f?style=flat-square)
![Licencia](https://img.shields.io/badge/licencia-MIT-1a1a1e?style=flat-square)
![Python](https://img.shields.io/badge/python-3.11%2B-1a1a1e?style=flat-square)

</div>

---

Reves es una aplicación web open source que corre en tu equipo y guarda todo lo de un pentest en un solo lugar: desde el primer contacto con el cliente hasta el cierre del caso. Sirve para proyectos de clientes, programas de bug bounty, laboratorios, CTF o tu propio entorno.

> Reves está en desarrollo. Esta es la base del proyecto; las funciones se irán agregando por etapas.

## Qué resuelve

Un pentest suele quedar repartido en carpetas sin estructura, notas en varias aplicaciones y documentos perdidos en el correo. Reves lo reúne todo en un expediente por proyecto:

| Módulo | Qué guarda |
|---|---|
| Proyectos | Clientes, bug bounty y práctica (laboratorios, CTF o entorno propio), cada uno con sus propias etapas |
| Reportes | En bug bounty: cada reporte enviado, su estado en la plataforma y su recompensa |
| Alcance | Activos dentro y fuera del alcance, y las condiciones de la prueba |
| Documentos | NDA, propuesta, alcance, carta de autorización y cualquier anexo, con su vigencia |
| Bitácora | Fecha, hora, IP de origen y actividad, como respaldo ante el cliente |
| Notas | Notas en markdown con código y capturas |
| Herramientas | Los resultados de cada herramienta, organizados como tú decidas |
| Hallazgos | Severidad con CVSS, evidencias y recomendación |
| Evidencias | Archivos cifrados con su huella sha256 |
| Informe | Exportación con tu propia plantilla de Word o en formato simple |

## Seguridad

- Solo escucha en `127.0.0.1`; nunca en la red local ni en internet.
- Contraseña maestra (Argon2id) y base de datos cifrada con SQLCipher.
- PIN para desbloquear rápido y clave de recuperación que se muestra una sola vez.
- Bloqueo automático por inactividad y contraseña maestra cada 12 horas.
- Copia de seguridad automática diaria.
- Sin telemetría ni conexiones externas.

¿Encontraste una vulnerabilidad? Lee [SECURITY.md](SECURITY.md).

## Instalación

Requiere Python 3.11 o superior y [pipx](https://pipx.pypa.io).

```bash
pipx install git+https://github.com/montoy4d/reves.git
reves
```

Reves abre tu navegador en `http://127.0.0.1:7340`. La primera vez te guía para crear tu bóveda: contraseña maestra, PIN y clave de recuperación.

| Opción | Uso |
|---|---|
| `reves --port 7341` | Cambia el puerto |
| `reves --data-dir RUTA` | Usa otra carpeta de datos (por defecto `~/.reves`) |
| `reves --no-browser` | No abre el navegador |

### Para desarrollo

```bash
git clone https://github.com/montoy4d/reves.git && cd reves
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

La interfaz vive en `frontend/` (Svelte). Para recompilarla: `cd frontend && npm install && npm run build`.

## Hoja de ruta

- [x] Base del proyecto
- [x] Contraseña maestra, PIN, clave de recuperación, cifrado y respaldos
- [x] Proyectos, alcance y documentos (con archivos cifrados)
- [ ] Bitácora y notas
- [ ] Hallazgos y evidencias
- [ ] Herramientas, informes y portal del cliente

## Licencia y marca

Código bajo [licencia MIT](LICENSE). El nombre "Reves" y su logotipo son marca de Montoy4d: lee [TRADEMARK.md](TRADEMARK.md).

---

<div align="center">
<sub>Creado por <b>Adrián Montoya</b></sub>
</div>
