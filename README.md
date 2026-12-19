<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img src="assets/logo-light.png" alt="Reves" width="340">
</picture>

**El expediente completo de cada pentest, local y cifrado.**

![Licencia](https://img.shields.io/badge/licencia-MIT-1a1a1e?style=flat-square)
![Python](https://img.shields.io/badge/python-3.11%2B-1a1a1e?style=flat-square)
![Idiomas](https://img.shields.io/badge/idiomas-ES%20%7C%20EN-1a1a1e?style=flat-square)

</div>

---

Reves es una aplicación open source para gestionar pentests. Corre en tu propio equipo y reúne en un solo lugar todo lo de cada proyecto: alcance, documentos firmados, bitácora, hallazgos, evidencias, notas e informe final. Nada sale de tu equipo y todo se guarda cifrado.

Sirve para servicios a clientes, programas de bug bounty y práctica (laboratorios, CTF o tu propio entorno). Cada tipo de proyecto tiene sus propias etapas y pestañas.

<p align="center"><img src="assets/screenshot.png" alt="Hallazgos de un proyecto en Reves" width="860"></p>

## Qué incluye

- **Proyectos por etapas**: de contacto a cierre en clientes, con re-test opcional. Reves no deja pasar a Ejecución sin los documentos obligatorios firmados.
- **Alcance y documentos**: activos dentro y fuera del alcance, condiciones de la prueba, NDA, autorización y anexos con su vigencia.
- **Bitácora**: fecha, hora, IP de origen, objetivo y actividad de cada prueba, con sesiones y aviso cuando un objetivo está fuera del alcance.
- **Hallazgos con CVSS 4.0**: calculadora integrada, CWE, pasos, impacto, recomendación y estado de re-test.
- **Evidencias**: capturas y archivos cifrados, vinculados a cada hallazgo y a la entrada de la bitácora donde se obtuvieron.
- **Informe para el cliente**: en PDF o Word, en español o inglés, con tu logo y tus colores. También puedes usar tu propia plantilla de Word.
- **Bug bounty**: reportes enviados, su estado en la plataforma y tus recompensas.
- **CTF y laboratorios**: retos, flags, archivos y write-ups exportables a Markdown o PDF.
- **Plantillas**: una biblioteca de hallazgos reutilizables y tus comandos con variables, que cada proyecto rellena con su objetivo.
- **Notas en Markdown** con capturas y GIFs, por proyecto o generales.
- **Tema oscuro y claro**, interfaz en español e inglés.

## Instalación

Necesitas Python 3.11 o superior y [pipx](https://pipx.pypa.io).

```bash
pipx install git+https://github.com/montoy4d/reves.git
reves
```

Reves abre tu navegador en `http://127.0.0.1:7340`. La primera vez te guía para crear tu bóveda: contraseña maestra, PIN y clave de recuperación. Guarda esa clave fuera de tu equipo: es la única forma de recuperar tus datos si olvidas la contraseña.

Para actualizar, repite la instalación con `--force`:

```bash
pipx install --force git+https://github.com/montoy4d/reves.git
```

Opciones útiles:

- `reves --port 7341` usa otro puerto.
- `reves --data-dir RUTA` usa otra carpeta de datos (por defecto `~/.reves`).
- `reves --no-browser` no abre el navegador.

## Seguridad

- Solo escucha en `127.0.0.1`: no es accesible desde la red local ni desde internet.
- Base de datos cifrada con SQLCipher y archivos cifrados con AES-256-GCM. La llave se deriva de tu contraseña maestra con Argon2id y solo vive en memoria mientras Reves está abierto.
- PIN para volver rápido tras un bloqueo por inactividad; la contraseña maestra se pide al iniciar y cada 12 horas.
- Copia de seguridad automática diaria y exportación de toda la bóveda en un archivo `.reves`, que sigue cifrado.
- Sin telemetría, sin cuentas y sin conexiones externas.

Si encuentras una vulnerabilidad, repórtala de forma privada siguiendo [SECURITY.md](SECURITY.md).

## Uso responsable

Reves es una herramienta de organización para pruebas de seguridad autorizadas. Prueba solo sistemas para los que tengas permiso por escrito.

## Desarrollo

```bash
git clone https://github.com/montoy4d/reves.git && cd reves
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

El backend usa FastAPI y la interfaz está hecha en Svelte, dentro de `frontend/`. Para recompilarla:

```bash
cd frontend && npm install && npm run build
```

Las ideas y correcciones son bienvenidas: lee [CONTRIBUTING.md](CONTRIBUTING.md) antes de abrir un pull request.

## Licencia y marca

El código está bajo [licencia MIT](LICENSE). El nombre «Reves» y su logotipo son marca de Montoy4d: lee [TRADEMARK.md](TRADEMARK.md). Los componentes de terceros se detallan en [THIRD_PARTY.md](THIRD_PARTY.md).

---

<div align="center">
<sub>Creado por <b>Adrián Montoya</b> · <a href="https://montoy4d.com">montoy4d.com</a></sub>
</div>
