# Diseño técnico de Reves

Versión 1 · diciembre 2026 · Adrián Montoya (Montoy4d)

Este documento define cómo funciona Reves por dentro antes de programar el MVP: dónde viven los datos, cómo se cifran, cómo se desbloquean, qué guarda cada módulo y de qué amenazas protege.

---

## 1. Arquitectura

```
reves (comando)
  └─ Uvicorn en 127.0.0.1:7340
       └─ FastAPI
            ├─ /api/*        API JSON (solo con sesión desbloqueada)
            └─ /             interfaz Svelte compilada (archivos estáticos)
                  │
                  ▼
        ~/.reves/            bóveda cifrada en disco
```

- Un solo proceso: el servidor y la interfaz se instalan juntos con `pipx install reves`.
- La interfaz es una SPA en Svelte que se compila durante el empaquetado y viaja dentro del paquete Python, así que el usuario no necesita Node.
- Sin conexiones externas: no hay telemetría, ni comprobación de actualizaciones automática, ni fuentes o scripts de internet. Las fuentes (Inter y JetBrains Mono) se incluyen en el paquete.

## 2. Carpeta de datos

Por defecto `~/.reves/`. Se puede cambiar con `reves --data-dir RUTA` o con la variable `REVES_DATA_DIR`.

```
~/.reves/
├─ vault.json        cabecera de la bóveda (sin datos sensibles en claro)
├─ reves.db          base de datos SQLite cifrada con SQLCipher
├─ blobs/            archivos adjuntos cifrados, con nombre aleatorio
│   └─ 3f/3f9a…c1.bin
├─ backups/          copias automáticas diarias (.reves)
└─ reves.lock        evita abrir dos instancias sobre la misma bóveda
```

- Permisos `0700` en la carpeta y `0600` en los archivos (en Windows, solo el usuario actual).
- Los nombres de archivo en `blobs/` no revelan nada: son un identificador aleatorio. El nombre original vive cifrado en la base de datos.

## 3. Jerarquía de llaves

Toda la bóveda depende de una sola **llave de datos (DEK)**: 256 bits aleatorios generados al crear la bóveda. La DEK nunca se guarda en claro; se guarda **envuelta** (cifrada) por otras llaves.

```
Contraseña maestra ──Argon2id──► KEK_pass ──┐
                                            ├──► envuelven la DEK (AES-256-GCM)
Clave de recuperación ──HKDF───► KEK_rec  ──┘
                                                   │
                                   DEK ────────────┼──► SQLCipher (reves.db)
                                                   └──► HKDF por archivo ──► blobs/
```

| Elemento | Detalle |
|---|---|
| DEK | 256 bits de `os.urandom`. Cifra la base de datos y deriva las llaves de los archivos |
| Contraseña maestra | Mínimo 12 caracteres, con medidor de fortaleza. Argon2id: 64 MiB, 3 iteraciones, 4 hilos, sal de 16 bytes. Parámetros guardados en `vault.json` para poder subirlos en el futuro |
| Clave de recuperación | 160 bits aleatorios mostrados como `XXXX-XXXX-…` (8 grupos en base32). Se muestra **una sola vez**. Como ya es aleatoria y larga, basta HKDF-SHA256 |
| Envoltura | AES-256-GCM con nonce aleatorio de 12 bytes y la versión de la bóveda como dato autenticado |

Consecuencias:

- **Cambiar la contraseña maestra** solo vuelve a envolver la DEK: no hay que recifrar nada.
- **Usar la clave de recuperación** desbloquea la DEK y obliga a crear una contraseña maestra nueva. Después se puede generar una clave de recuperación nueva, que invalida la anterior.
- Si se pierden la contraseña **y** la clave de recuperación, los datos no se pueden recuperar. Reves lo explica con claridad al crear la bóveda.

### vault.json

```json
{
  "format": "reves-vault",
  "version": 1,
  "created_at": "2026-12-18T05:00:00Z",
  "kdf": { "alg": "argon2id", "m_kib": 65536, "t": 3, "p": 4, "salt": "…" },
  "wrapped_dek_pass": { "nonce": "…", "ct": "…" },
  "wrapped_dek_recovery": { "nonce": "…", "ct": "…" }
}
```

Este archivo no contiene nada útil sin la contraseña o la clave de recuperación.

## 4. Desbloqueo, PIN y bloqueo

### Estados

```
           crear bóveda
 [Sin bóveda] ─────────► [Desbloqueada] ◄──── PIN correcto ──── [Bloqueada con PIN]
                              │   ▲                                   │
       contraseña maestra     │   │            30 min sin actividad    │ 5 PIN fallidos
       o clave recuperación   │   └──────── o botón "Bloquear" ────────┤ o 12 h desde la contraseña
                              ▼                                       ▼
                         [Cerrada] ◄──────── reiniciar Reves ──── [Cerrada]
```

| Situación | Qué pide Reves |
|---|---|
| Reves se inicia (apagado, reinicio del equipo) | Contraseña maestra |
| 30 minutos sin actividad o botón "Bloquear" | PIN de 6 dígitos |
| 5 intentos fallidos de PIN | Contraseña maestra |
| 12 horas desde la última contraseña maestra | Contraseña maestra |
| Contraseña olvidada | Clave de recuperación y luego una contraseña nueva |

Los 30 minutos y las 12 horas se pueden ajustar en **Ajustes → Seguridad**.

### Cómo funciona el PIN sin debilitar la bóveda

1. El PIN se elige al crear la bóveda y se guarda **dentro de la base cifrada**, nunca en un archivo aparte.
2. Al desbloquear con la contraseña maestra, Reves lee el PIN, deriva `KEK_pin = Argon2id(PIN, sal aleatoria)` y envuelve la DEK con ella **solo en memoria**.
3. Al bloquearse, Reves borra la DEK de memoria y cierra la base de datos. Solo queda la DEK envuelta con el PIN.
4. Con el PIN correcto se recupera la DEK y se reabre la base de datos.
5. Con 5 fallos, o al cumplirse las 12 horas, se borra también la DEK envuelta: hace falta la contraseña maestra.

El PIN nunca toca el disco por sí solo. Si alguien copia `~/.reves`, el PIN no le sirve: necesita la contraseña maestra o la clave de recuperación. El PIN protege la sesión abierta, no los datos en reposo.

> Limitación honesta: Python no garantiza borrar por completo una llave de la memoria. Reves la guarda en un `bytearray` y la sobrescribe con ceros al bloquearse, que es lo mejor que permite el lenguaje. Un atacante con control total del equipo mientras Reves está abierto queda fuera del alcance (ver sección 8).

### Sesión en el navegador

- Al desbloquear, el servidor entrega una cookie de sesión aleatoria de 256 bits: `HttpOnly`, `SameSite=Strict`, `Path=/`, sin fecha de expiración (muere al cerrar el navegador).
- Toda petición que cambia datos exige además la cabecera `X-Reves-CSRF` con un token que la interfaz obtiene al desbloquear. Otra web no puede leerlo ni enviarlo.
- Se valida `Host` (contra DNS rebinding) y `Origin` (contra peticiones de otros sitios).
- Un solo usuario: las pestañas del mismo navegador comparten la sesión. Un navegador nuevo, sin la cookie, siempre debe ingresar la contraseña maestra aunque la bóveda esté abierta.
- Los intentos de contraseña maestra tienen una espera creciente (1 s, 2 s, 4 s…) para frenar fuerza bruta contra el servidor local.

## 5. Archivos adjuntos

Aplica a documentos, evidencias, plantillas y resultados de herramientas.

- Cada archivo recibe un identificador aleatorio y una llave propia: `HKDF(DEK, info = id del archivo)`.
- Se cifra en bloques de 1 MiB con AES-256-GCM, para soportar archivos grandes sin cargarlos completos en memoria. Cada bloque autentica su número de orden y si es el último, así nadie puede reordenar, cortar ni mezclar bloques.
- Antes de cifrar se calcula el **sha256 del archivo original**, que se muestra en Evidencias y en el informe como prueba de integridad.
- Al exportar o ver un archivo, se descifra al vuelo. Nunca se escribe una copia en claro en disco, salvo que el usuario la descargue.
- Límite por archivo configurable (por defecto 500 MB).

## 6. Modelo de datos

Todas las tablas viven en `reves.db` (cifrada completa con SQLCipher). Los identificadores son UUID. Todas tienen `created_at` y `updated_at`.

```
projects ─┬─ scope_items
          ├─ documents ─────────── files
          ├─ log_entries
          ├─ notes ─────────────── files (imágenes pegadas)
          ├─ tool_sections ─ tool_results ─ files
          ├─ findings ─ finding_evidence ─ evidence ─ files
          └─ reports ───────────── templates ─ files
settings · audit_events · portal_links (fase posterior)
```

| Tabla | Campos principales |
|---|---|
| `projects` | nombre, código, tipo (cliente · bug bounty · práctica, y la práctica en laboratorio · CTF · entorno propio), plataforma, datos del programa (BBP/VDP, público/privado, enlace), datos de práctica (dificultad, sistema, flags, equipo, posición), servicio, etapa, empresa y contacto, contacto de emergencia, fechas de inicio, fin y entrega del informe, re-test opcional con sus días de gracia, notas, archivado |
| `stage_events` | proyecto, etapa y fecha en que se entró a ella |
| `bb_reports` | reportes de bug bounty: título, activo, debilidad, severidad, CVSS, ID y enlace en la plataforma, estado, duplicado de, fecha de envío, recompensa, moneda, pago |
| `scope_rules` | proyecto, condiciones de la prueba y lo que no está permitido |
| `scope_items` | proyecto, tipo (dominio · URL · IP · rango · API · otro), valor, dentro o fuera del alcance, notas |
| `documents` | proyecto, tipo (NDA · propuesta · alcance · carta de autorización · anexo · otro), título, archivo opcional, estado (borrador · enviado · firmado · aceptado · adjunto), fecha, vigencia |
| `log_entries` | proyecto, fecha y hora, IP de origen, objetivo, actividad, herramienta, resultado |
| `notes` | proyecto, título, contenido markdown, etiquetas, fijada |
| `tool_sections` | proyecto, nombre de la herramienta, color, orden |
| `tool_results` | sección, título, contenido de texto o archivo, comando usado, fecha |
| `findings` | proyecto, código (MTY-01…), título, severidad, vector y puntaje CVSS 3.1, estado (abierto · corregido · aceptado · re-test), activo afectado, descripción, impacto, pasos, recomendación, referencias |
| `evidence` | proyecto, archivo, descripción, sha256, fecha de captura |
| `finding_evidence` | relación entre hallazgos y evidencias |
| `templates` | nombre, tipo (informe · propuesta · otro), archivo .docx del usuario, variables detectadas |
| `reports` | proyecto, plantilla o exportación simple, archivo generado, fecha |
| `files` | id, nombre original, tipo MIME, tamaño y sha256 (el blob vive en `blobs/` con el id como nombre) |
| `catalog` | catálogos de cada usuario: servicios, tipos de documento (grupo, obligatorio para ejecutar, con vencimiento), tipos de activo (con color) y entornos |
| `settings` | PIN, tiempos de bloqueo, idioma, respaldos, re-test por defecto, preferencias |
| `audit_events` | eventos de la aplicación: desbloqueos, intentos fallidos, exportaciones, respaldos |

### Migraciones

El esquema lleva un número de versión. Cada versión nueva de Reves aplica sus migraciones al abrir la bóveda, después de hacer una copia de seguridad automática.

## 7. Respaldos

- **Manual:** Ajustes → Respaldos → "Exportar bóveda" genera un archivo `.reves`.
- **Automático:** al desbloquear por primera vez cada día, Reves guarda una copia en `~/.reves/backups/`. Conserva las últimas 7 (configurable).
- **Formato `.reves`:** un archivo que agrupa `vault.json`, `reves.db` y `blobs/`. Todo ya está cifrado, así que el respaldo hereda la misma protección. Incluye un manifiesto con el sha256 de cada parte para detectar daños.
- **Restaurar:** "Importar bóveda" pide la contraseña maestra o la clave de recuperación de **ese** respaldo, comprueba su integridad y lo abre sin sobrescribir la bóveda actual hasta que el usuario lo confirme.

## 8. Modelo de amenazas

### Dentro del alcance

| Amenaza | Defensa |
|---|---|
| Robo del equipo o copia de `~/.reves` | Todo cifrado con AES-256 y llave derivada con Argon2id. Sin contraseña ni clave de recuperación no hay datos |
| Alguien usa el equipo con Reves abierto | Bloqueo a los 30 minutos y botón "Bloquear". PIN con 5 intentos. Contraseña cada 12 horas |
| Otra persona en la misma red | El servidor solo escucha en `127.0.0.1` |
| Una web maliciosa abierta en el mismo navegador | Validación de `Host` y `Origin`, cookie `SameSite=Strict`, token CSRF, sin CORS |
| Salida de herramientas o archivos con código malicioso (XSS) | Los resultados se muestran como texto. El markdown se limpia. CSP estricta sin scripts en línea |
| Archivos importados dañinos | Límite de tamaño, XML con `defusedxml`, protección contra rutas `../` y bombas zip, nunca se ejecuta nada importado |
| Plantillas Word maliciosas | Se procesan en modo seguro (sin macros, sin código en las variables) |
| Otros usuarios del mismo equipo | Permisos `0700`/`0600` en la carpeta de datos |
| Dependencias comprometidas | Versiones fijadas, `pip-audit` en la CI y Dependabot |
| Fuerza bruta contra el servidor local | Espera creciente en la contraseña y límite de intentos de PIN |

### Fuera del alcance

- Malware o un atacante con privilegios de administrador en el equipo mientras Reves está desbloqueado (puede leer la memoria o registrar el teclado).
- Análisis forense de la memoria RAM o del archivo de intercambio del sistema.
- Una contraseña maestra débil elegida a pesar del medidor de fortaleza.

## 9. API (resumen)

| Grupo | Rutas |
|---|---|
| Bóveda | `GET /api/vault/status` · `POST /api/vault/create` · `POST /api/vault/unlock` · `POST /api/vault/unlock-pin` · `POST /api/vault/recover` · `POST /api/vault/lock` |
| Seguridad | `POST /api/security/password` · `POST /api/security/pin` · `POST /api/security/recovery-key` |
| Proyectos | `/api/projects` y, dentro de cada proyecto, `/scope`, `/documents`, `/log`, `/notes`, `/tools`, `/findings`, `/evidence`, `/reports` |
| Archivos | `POST /api/files` (subida) · `GET /api/files/{id}` (descarga descifrada) |
| Plantillas | `/api/templates` |
| Respaldos | `POST /api/backups/export` · `POST /api/backups/import` · `GET /api/backups` |
| Ajustes | `/api/settings` |

Todo, excepto `status`, `create`, `unlock`, `unlock-pin` y `recover`, exige la bóveda desbloqueada.

## 10. Librerías

| Uso | Librería |
|---|---|
| Servidor | `fastapi`, `uvicorn` |
| Base de datos cifrada | `sqlcipher3` (con ruedas precompiladas para Windows, macOS y Linux) |
| Argon2id | `argon2-cffi` |
| AES-256-GCM y HKDF | `cryptography` |
| Plantillas Word | `docxtpl` |
| XML seguro | `defusedxml` |
| Interfaz | Svelte con Vite; markdown con `marked` y `DOMPurify` |

> Riesgo identificado: SQLCipher necesita ruedas compiladas para cada sistema. En la parte 1 se verifica la instalación en Windows, Linux y macOS. Si un sistema falla, el plan B es cifrar los campos sensibles con AES-256-GCM sobre SQLite normal, con la misma DEK y sin cambiar la jerarquía de llaves.

## 11. Guía visual de la interfaz

La interfaz sigue las pantallas aprobadas en el lienzo "Reves — Pantallas".

- **Paleta:** fondo `#0d0d10`, tarjetas `#141418` con borde `#222228` y radio de 14 px, rojo `#e0343f` / `#ff5a64`, grises para el texto secundario.
- **Severidades:** Crítica `#b31b26`, Alta `#e0343f`, Media `#d9731f`, Baja `#c49a2c` (con texto oscuro).
- **Tipografía:** Inter para la interfaz y JetBrains Mono para datos técnicos, código, IP y la marca.
- **Fondo con vida, sin ruido, propio de Reves:** una matriz de puntos que se desvanece desde una esquina, un brillo granate que respira lento en la esquina opuesta y una franja diagonal casi invisible. Comparte la vibra de montoy4d.com sin copiar su cuadrícula. Nunca un fondo plano, nunca algo que distraiga.
- **Alineación:** las tarjetas vecinas comparten altura; sin huecos ni cajas desfasadas.
- **Sin barra lateral roja genérica** como indicador de elemento activo.
- **Movimiento sutil:** transiciones cortas, animaciones en bucle sin cortes visibles, nada llamativo.
- **Firma:** "by [gorra] montoy4d" en minúscula junto a la gorra; "Montoy4d" con mayúscula en los textos.

## 12. Plan del MVP

| Parte | Alcance |
|---|---|
| 1 | Crear bóveda, contraseña maestra, PIN, clave de recuperación, desbloqueo, bloqueo y respaldos automáticos |
| 2 | Proyectos, alcance y documentos con vigencia |
| 3 | Bitácora y notas |
| 4 | Hallazgos con CVSS y evidencias |
| 5 | Herramientas, plantillas e informes |
| 6 | Portal del cliente (sitio estático aparte) |
