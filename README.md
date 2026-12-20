<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img src="assets/logo-light.png" alt="Reves" width="340">
</picture>

### El expediente completo de cada pentest, local y cifrado.

![Licencia](https://img.shields.io/badge/licencia-MIT-1a1a1e?style=flat-square)
![Docker Compose](https://img.shields.io/badge/docker-compose-1a1a1e?style=flat-square)
![Python](https://img.shields.io/badge/python-3.11%2B-1a1a1e?style=flat-square)
![Plataformas](https://img.shields.io/badge/Windows%20%C2%B7%20Linux-1a1a1e?style=flat-square)
![Idiomas](https://img.shields.io/badge/ES%20%C2%B7%20EN-1a1a1e?style=flat-square)

[Instalación](#instalación) · [Docker](docs/despliegue-docker.md) · [Primeros pasos](#primeros-pasos) · [Seguridad](#seguridad) · [Desarrollo](#desarrollo)

</div>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/hero-dark.png">
  <img src="assets/screens/hero-light.png" alt="Reves: proyecto de pentest e informe para el cliente" width="100%">
</picture>

Reves es una aplicación open source que corre en tu equipo y reúne todo lo de cada pentest en un solo lugar: alcance, documentos firmados, bitácora, hallazgos, evidencias, notas e informe final.

- **Todo en un expediente.** Se acabaron las carpetas sueltas, las notas en cinco aplicaciones y los documentos perdidos en el correo.
- **Local y cifrado.** Nada sale de tu equipo. Sin cuentas, sin nube y sin telemetría.
- **Para cualquier pentester.** Servicios a clientes, bug bounty, laboratorios, CTF o tu propio entorno, cada uno con sus propias etapas.

<br>

## Qué incluye

- **Etapas por proyecto.** De contacto a cierre en clientes, con re-test opcional. Reves no te deja pasar a Ejecución sin el NDA, el alcance y la autorización firmados.
- **Bitácora.** Fecha, hora, IP de origen y actividad de cada prueba, con aviso cuando un objetivo está fuera del alcance.
- **Herramientas.** Tus comandos con variables, rellenados con el objetivo y tu IP de cada proyecto, listos para copiar.
- **Bug bounty.** Cada reporte enviado, su estado en la plataforma y tus recompensas.
- **CTF y laboratorios.** Retos, flags, archivos y write-ups exportables a Markdown o PDF.
- **Notas en Markdown** con código, capturas y GIFs, por proyecto o generales.

## Hallazgos con CVSS 4.0

Calcula el puntaje con la calculadora de CVSS 4.0, basada en la oficial de FIRST, documenta pasos, impacto y recomendación, y adjunta las evidencias. Cada captura queda cifrada y vinculada al hallazgo y a la entrada de la bitácora donde la obtuviste. ¿Lo encuentras en cada pentest? Guárdalo en tu biblioteca y reúsalo en un clic.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/findings-dark.png">
  <img src="assets/screens/findings-light.png" alt="Hallazgo con su calculadora CVSS 4.0" width="100%">
</picture>

## Un informe listo para el cliente

Exporta en PDF o Word, en español o inglés, con tu logo y tus colores: portada, resumen ejecutivo, alcance, metodología, detalle de hallazgos, plan de remediación y anexo de bitácora. Si tu empresa tiene su propio formato, sube tu plantilla de Word y Reves la rellena.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/report-dark.png">
  <img src="assets/screens/report-light.png" alt="Informe de pentest generado por Reves" width="100%">
</picture>

## Oscuro, gris o claro, en español o inglés

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/themes-dark.png">
  <img src="assets/screens/themes-light.png" alt="Reves en tema oscuro, gris y claro, en español y en inglés" width="100%">
</picture>

<br>

## Instalación

Puedes instalar Reves con **Docker** (sin instalar Python ni Node) o con **pipx**.

### Con Docker (recomendado)

Necesitas **Docker** con **Compose v2** (o Docker Desktop en Windows y macOS).

```bash
git clone https://github.com/montoy4d/reves.git && cd reves
docker compose up -d --build
```

Abre `http://127.0.0.1:7340`. Tu bóveda queda en el volumen `reves-data`, cifrada igual que en la instalación nativa. Para actualizar: `git pull && docker compose up -d --build`.

El contenedor corre sin privilegios, con el sistema de archivos de solo lectura y el puerto publicado **solo en `127.0.0.1`**. Configuración, respaldos, migración desde pipx y solución de problemas en [docs/despliegue-docker.md](docs/despliegue-docker.md).

### Con pipx

Necesitas **Python 3.11 o superior** y **[pipx](https://pipx.pypa.io)**.

```bash
pipx install git+https://github.com/montoy4d/reves.git
reves
```

Reves abre tu navegador en `http://127.0.0.1:7340`. Para actualizar a la última versión:

```bash
pipx install --force git+https://github.com/montoy4d/reves.git
```

Opciones útiles: `--port 7341` cambia el puerto, `--data-dir RUTA` usa otra carpeta de datos (por defecto `~/.reves`) y `--no-browser` no abre el navegador.

## Primeros pasos

La primera vez que entras, Reves te ofrece un recorrido guiado: completo, solo lo básico o enfocado en clientes, bug bounty o práctica. Puedes repetirlo cuando quieras con el botón de ayuda del panel.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/tour-dark.png">
  <img src="assets/screens/tour-light.png" alt="Recorrido guiado de Reves" width="100%">
</picture>

1. **Crea tu bóveda.** Elige una contraseña maestra y un PIN. Guarda la clave de recuperación fuera de tu equipo: es la única forma de recuperar tus datos si olvidas la contraseña.
2. **Configura tu marca** en *Ajustes → Tu marca*: nombre, empresa, logo y color para tus informes.
3. **Crea un proyecto** y elige su tipo: cliente, bug bounty o práctica.
4. **Define el alcance** y registra los documentos firmados.
5. **Prueba y registra** cada actividad en la bitácora, y documenta los hallazgos con sus evidencias.
6. **Exporta el informe** en PDF o Word desde la pestaña *Informe*.

## Seguridad

- Solo escucha en `127.0.0.1`: no es accesible desde tu red ni desde internet. En Docker, el puerto se publica únicamente en el `127.0.0.1` del anfitrión.
- Base de datos cifrada con SQLCipher y archivos cifrados con AES-256-GCM. La llave se deriva de tu contraseña maestra con Argon2id y solo vive en memoria mientras Reves está abierto.
- Bloqueo automático por inactividad con PIN, y contraseña maestra al iniciar y cada 12 horas.
- Copia de seguridad diaria y exportación de toda la bóveda en un archivo `.reves`, que sigue cifrado.

¿Encontraste una vulnerabilidad? Repórtala de forma privada siguiendo [SECURITY.md](SECURITY.md).

## Uso responsable

Reves organiza pruebas de seguridad **autorizadas**. Prueba solo sistemas para los que tengas permiso por escrito.

## Desarrollo

```bash
git clone https://github.com/montoy4d/reves.git && cd reves
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

El backend usa FastAPI y la interfaz está hecha en Svelte, dentro de `frontend/` (`npm install && npm run build` para recompilarla). La arquitectura y el diseño técnico, con diagramas, están en [docs/arquitectura.md](docs/arquitectura.md) y [docs/diseno-tecnico.md](docs/diseno-tecnico.md). Antes de abrir un pull request, lee [CONTRIBUTING.md](CONTRIBUTING.md).

## Licencia

Código bajo [licencia MIT](LICENSE). El nombre «Reves» y su logotipo son marca de Montoy4d ([TRADEMARK.md](TRADEMARK.md)). Componentes de terceros en [THIRD_PARTY.md](THIRD_PARTY.md).

---

<div align="center">
<sub>Creado por <b>Adrián Montoya</b> · <a href="https://montoy4d.com">montoy4d.com</a></sub>
</div>
