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

Reves es una aplicación web open source que corre en tu equipo y guarda todo lo de un pentest en un solo lugar: desde el primer contacto con el cliente hasta el cierre del caso. Sirve para proyectos de clientes, laboratorios, CTF o tu propio sitio.

> Reves está en desarrollo. Esta es la base del proyecto; las funciones se irán agregando por etapas.

## Qué resuelve

Un pentest suele quedar repartido en carpetas sin estructura, notas en varias aplicaciones y documentos perdidos en el correo. Reves lo reúne todo en un expediente por proyecto:

| Módulo | Qué guarda |
|---|---|
| Proyectos | Clientes, laboratorios, CTF o sitio propio, con su etapa actual |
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
- Contraseña maestra (Argon2id) y datos cifrados en disco.
- Bloqueo automático por inactividad.
- Sin telemetría ni conexiones externas.

¿Encontraste una vulnerabilidad? Lee [SECURITY.md](SECURITY.md).

## Instalación (desarrollo)

Requiere Python 3.11 o superior.

```bash
git clone https://github.com/montoy4d/reves.git
cd reves
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
reves
```

Reves abre tu navegador en `http://127.0.0.1:7340`.

Opciones: `reves --port 7341` cambia el puerto y `reves --no-browser` no abre el navegador.

## Hoja de ruta

- [x] Base del proyecto
- [ ] Contraseña maestra, cifrado y desbloqueo
- [ ] Proyectos, alcance y documentos
- [ ] Bitácora y notas
- [ ] Hallazgos y evidencias
- [ ] Herramientas, informes y portal del cliente

## Licencia y marca

Código bajo [licencia MIT](LICENSE). El nombre "Reves" y su logotipo son marca de Montoy4d: lee [TRADEMARK.md](TRADEMARK.md).

---

<div align="center">
<sub>Creado por <b>Adrián Montoya</b> · <a href="https://montoy4d.com">Montoy4d</a></sub>
</div>
