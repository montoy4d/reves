# syntax=docker/dockerfile:1.7
# Imagen de Reves: interfaz compilada desde frontend/ + servidor Python sin privilegios.
# Uso rápido: docker compose up -d   ·   Guía completa: docs/despliegue-docker.md

ARG PYTHON_VERSION=3.12
ARG NODE_VERSION=22

# --- 1. Interfaz Svelte --------------------------------------------------------------
FROM node:${NODE_VERSION}-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# vite.config.js escribe en ../src/reves/static -> /app/src/reves/static
RUN npm run build

# --- 2. Ruedas de Python ---------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim-bookworm AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
# Sustituye la interfaz incluida en el repo por la recién compilada.
RUN rm -rf src/reves/static
COPY --from=frontend /app/src/reves/static ./src/reves/static
# Solo ruedas precompiladas para las dependencias: sqlcipher3 ya trae SQLCipher estático
# (linux/amd64 y linux/arm64), así que no hacen falta compiladores ni librerías del sistema.
RUN pip wheel --only-binary=:all: --wheel-dir /wheels .

# --- 3. Imagen final ---------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim-bookworm AS runtime

LABEL org.opencontainers.image.title="Reves" \
      org.opencontainers.image.description="El expediente completo de cada pentest, local y cifrado." \
      org.opencontainers.image.source="https://github.com/montoy4d/reves" \
      org.opencontainers.image.licenses="MIT"

ARG UID=10001
ARG GID=10001

RUN groupadd --gid "${GID}" reves \
 && useradd --uid "${UID}" --gid "${GID}" --home-dir /home/reves --create-home \
            --shell /usr/sbin/nologin reves \
 && install -d -o reves -g reves -m 0700 /data

COPY --from=builder /wheels /tmp/wheels
RUN pip install --no-cache-dir --no-index --disable-pip-version-check /tmp/wheels/*.whl \
 && rm -rf /tmp/wheels

# Dentro del contenedor se escucha en 0.0.0.0; el aislamiento lo da publicar el puerto
# SOLO en 127.0.0.1 del anfitrión (compose.yaml ya lo hace).
ENV REVES_HOST=0.0.0.0 \
    REVES_PORT=7340 \
    REVES_DATA_DIR=/data \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER reves
WORKDIR /home/reves
VOLUME ["/data"]
EXPOSE 7340

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import os,urllib.request as u; p=os.environ.get('REVES_PORT','7340'); u.urlopen(f'http://127.0.0.1:{p}/api/health', timeout=4)"]

ENTRYPOINT ["reves", "--no-browser"]
