# Despliegue con Docker

Docker es la forma más sencilla de ejecutar Reves sin instalar Python ni Node en tu equipo: la imagen compila la interfaz, instala el servidor y lo ejecuta con un usuario sin privilegios. Tus datos viven en un volumen y siguen cifrados igual que con `pipx`.

> Reves es una aplicación **local de un solo usuario**. La imagen está pensada para tu propio equipo, no para un servidor compartido ni para exponerla a internet.

## Requisitos

- Docker Engine 24+ con el plugin Compose v2 (`docker compose version`), o Docker Desktop en Windows/macOS.
- Arquitecturas soportadas: `linux/amd64` y `linux/arm64` (incluye Apple Silicon y Raspberry Pi 4/5 de 64 bits).

## Inicio rápido

```bash
git clone https://github.com/montoy4d/reves.git && cd reves
docker compose up -d --build
```

Abre **http://127.0.0.1:7340** en tu navegador y crea tu bóveda.

| Acción | Comando |
|---|---|
| Ver estado y salud | `docker compose ps` |
| Ver registros | `docker compose logs -f reves` |
| Detener | `docker compose stop` |
| Iniciar de nuevo | `docker compose start` |
| Actualizar a la última versión | `git pull && docker compose up -d --build` |
| Eliminar el contenedor (conserva los datos) | `docker compose down` |

> `docker compose down -v` **borra el volumen** con tu bóveda. No lo uses salvo que tengas un respaldo `.reves`.

## Cómo queda desplegado

```mermaid
flowchart LR
    subgraph host["Tu equipo (anfitrión)"]
        browser["Navegador<br/>http://127.0.0.1:7340"]
        lo(["127.0.0.1:7340<br/>solo loopback"])
        lan(["IP de tu red<br/>p. ej. 192.168.1.20"])
        subgraph docker["Docker"]
            subgraph ctr["Contenedor reves · usuario 10001 · rootfs de solo lectura"]
                uv["Uvicorn + FastAPI<br/>0.0.0.0:7340"]
                ui["Interfaz Svelte<br/>(estáticos)"]
                tmp[("/tmp<br/>tmpfs")]
            end
            vol[("Volumen reves-data<br/>montado en /data")]
        end
    end
    attacker["Otro equipo de la red"]

    browser --> lo --> uv
    uv --- ui
    uv -->|"vault.json · reves.db · blobs/ · backups/"| vol
    uv -.-> tmp
    attacker -. "sin puerto publicado" .-x lan
```

Puntos clave:

- **Dentro** del contenedor Reves escucha en `0.0.0.0` (variable `REVES_HOST`), porque el `127.0.0.1` del contenedor no es alcanzable desde el anfitrión.
- **Fuera**, `compose.yaml` publica el puerto **solo en `127.0.0.1` del anfitrión**. El resultado es el mismo que con `pipx`: nadie de tu red puede conectarse.
- Aun así, Reves sigue validando la cabecera `Host` y el `Origin` (protección contra DNS rebinding y CSRF), así que una petición con otro host recibe `400`.

## Seguridad del contenedor

La configuración sigue el principio de mínimo privilegio (OWASP Top 10 · A05 Configuración de seguridad incorrecta, A06 Componentes vulnerables).

| Medida | Dónde | Para qué |
|---|---|---|
| Puerto publicado en `127.0.0.1` | `compose.yaml` → `ports` | Reves no queda expuesto a la red local ni a internet |
| Usuario sin privilegios (`10001`) | `Dockerfile` → `USER reves` | Un fallo en la aplicación no da root en el contenedor |
| Sistema de archivos de solo lectura | `read_only: true` | Solo se puede escribir en `/data` y en `/tmp` (tmpfs en memoria) |
| Sin capacidades de Linux | `cap_drop: [ALL]` | Reves no necesita ninguna |
| `no-new-privileges` | `security_opt` | Bloquea la escalada con binarios setuid |
| Límites de procesos y memoria | `pids_limit`, `mem_limit` | Frena abusos (fork bombs, consumo excesivo). Argon2id usa 64 MiB por derivación |
| Imagen final sin compiladores ni `apt` | `Dockerfile` (multi-etapa) | Menos superficie de ataque; `sqlcipher3` trae SQLCipher precompilado |
| Carpeta `/data` con permisos `0700` | `Dockerfile` | Solo el usuario de Reves puede leer la bóveda |
| `.dockerignore` estricto | `.dockerignore` | Nunca entran a la imagen datos locales, `.env`, `.git` ni bóvedas `.reves` |

```mermaid
flowchart TB
    subgraph build["docker compose build (multi-etapa)"]
        direction LR
        s1["1 · frontend<br/>node:22-alpine<br/>npm ci + vite build"]
        s2["2 · builder<br/>python:3.12-slim<br/>pip wheel (solo ruedas binarias)"]
        s3["3 · runtime<br/>python:3.12-slim<br/>pip install --no-index"]
        s1 -->|"src/reves/static"| s2 -->|"/wheels"| s3
    end
    s3 --> img[["reves:local<br/>usuario 10001 · HEALTHCHECK /api/health"]]
```

## Configuración

Las variables se pueden definir en un archivo `.env` junto a `compose.yaml` (está en `.gitignore`).

| Variable | Por defecto | Descripción |
|---|---|---|
| `REVES_PORT` | `7340` | Puerto interno **y** publicado. Deben coincidir porque Reves valida `Host` y `Origin` con ese puerto |
| `REVES_HOST` | `0.0.0.0` en la imagen | Dirección de escucha dentro del contenedor. Solo acepta IP literales |
| `REVES_DATA_DIR` | `/data` | Carpeta de la bóveda dentro del contenedor |

Ejemplo para usar el puerto 7341:

```bash
echo "REVES_PORT=7341" > .env
docker compose up -d
# http://127.0.0.1:7341
```

> No publiques un puerto distinto al interno (por ejemplo `127.0.0.1:8080:7340`): el navegador enviaría `Host: 127.0.0.1:8080` y Reves rechazaría la petición. Cambia `REVES_PORT` en su lugar.

## Datos y respaldos

La bóveda vive en el volumen `reves-data`. Todo lo que contiene ya está cifrado (SQLCipher + AES-256-GCM), igual que en `~/.reves`.

**Respaldo recomendado:** desde la interfaz, *Ajustes → Respaldos → Exportar bóveda*. Descarga un `.reves` cifrado a tu navegador.

**Copia del volumen completo** (con el contenedor detenido para que la base esté cerrada):

```bash
docker compose stop
docker run --rm -v reves-data:/data:ro -v "$PWD":/backup alpine \
  tar czf /backup/reves-data-$(date +%F).tgz -C /data .
docker compose start
```

**Restaurar** esa copia en un volumen vacío:

```bash
docker compose down
docker volume rm reves-data
docker volume create reves-data
docker run --rm -v reves-data:/data -v "$PWD":/backup alpine \
  sh -c "tar xzf /backup/reves-data-AAAA-MM-DD.tgz -C /data && chown -R 10001:10001 /data && chmod 700 /data"
docker compose up -d
```

### Migrar desde una instalación con pipx

```bash
docker compose up -d --no-start      # crea el volumen sin arrancar Reves
docker run --rm -v reves-data:/data -v "$HOME/.reves":/src:ro alpine \
  sh -c "cp -a /src/. /data/ && rm -f /data/reves.lock && chown -R 10001:10001 /data && chmod 700 /data"
docker compose start
```

Cierra antes la instancia de `pipx`: Reves no permite abrir dos veces la misma bóveda.

### Usar una carpeta del equipo en vez de un volumen

Si prefieres ver los archivos cifrados en una carpeta propia, cambia el volumen en `compose.yaml`:

```yaml
    volumes:
      - ./data:/data
```

y dale la propiedad al usuario del contenedor antes de arrancar (Linux/macOS):

```bash
mkdir -p data && sudo chown 10001:10001 data && chmod 700 data
```

En Docker Desktop para Windows es preferible el volumen con nombre: los permisos `0700/0600` no se aplican sobre carpetas de NTFS.

## Sin Compose

```bash
docker build -t reves:local .
docker run -d --name reves --restart unless-stopped --init \
  -p 127.0.0.1:7340:7340 \
  -v reves-data:/data \
  --read-only --tmpfs /tmp:size=64m \
  --cap-drop ALL --security-opt no-new-privileges:true \
  reves:local
```

## Ciclo de vida del contenedor

```mermaid
sequenceDiagram
    autonumber
    actor U as Tú
    participant DC as docker compose
    participant C as Contenedor reves
    participant V as Volumen /data
    U->>DC: docker compose up -d --build
    DC->>C: crear y arrancar (usuario 10001)
    C->>V: InstanceLock (reves.lock, flock)
    C-->>DC: HEALTHCHECK GET /api/health → 200 (healthy)
    U->>C: Navegador → 127.0.0.1:7340
    C-->>U: Contraseña maestra → bóveda desbloqueada (DEK solo en RAM)
    Note over C,V: Lecturas y escrituras siempre cifradas en /data
    U->>DC: docker compose stop
    DC->>C: SIGTERM
    C->>C: lifespan: vault.close() borra la DEK de memoria
    C->>V: se libera el lock
```

Al reiniciar el contenedor la DEK ya no está en memoria: Reves pide otra vez la contraseña maestra, igual que al reiniciar el equipo.

## Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `400 Invalid host header` | El puerto publicado no coincide con el interno, o entras por otra IP | Usa `http://127.0.0.1:<REVES_PORT>` y la misma cifra en ambos lados |
| `Reves ya está abierto con esta carpeta de datos` | Otro proceso usa la misma bóveda | Detén la otra instancia (pipx u otro contenedor) |
| `PermissionError` en `/data` | La carpeta montada no pertenece al usuario 10001 | `sudo chown -R 10001:10001 data && chmod 700 data` |
| El contenedor queda `unhealthy` | El servidor no arrancó | `docker compose logs reves` |
| No carga desde otro equipo de la red | Es intencional | Reves es local. Para usarlo en otro equipo, instálalo allí |
