# Entrega: TP Integrador - Arquitectura de CI centralizada y seguridad de contenedores

**Alumno:** Jorge Josserme

## Repositorios

| Repositorio | Rol |
|---|---|
| https://github.com/jrnueve/ci-central | Plantillas corporativas: Composite Action `setup-ambiente` y Reusable Workflow `ci-docker.yml` |
| https://github.com/jrnueve/calcula-velocidades | Microservicio consumidor (Python 3.14 + Flask): calcula velocidad promedio y máxima de un CSV GPS |

Imagen publicada: https://github.com/users/jrnueve/packages/container/package/calcula-velocidades

## Adaptación a Python

La guía del curso usa Node.js. El TP admite Node o Python; esta solución usa Python:

| Guía (Node) | Esta solución (Python) |
|---|---|
| `actions/setup-node` | `actions/setup-python` (Python 3.14) |
| `actions/cache` sobre `~/.npm`, key con `package-lock.json` | `actions/cache` sobre `~/.cache/pip`, key con `requirements*.txt` |
| `npm ci` / `npm test` | `pip install -r requirements-dev.txt` / `python -m pytest -q` |
| `npm prune --omit=dev` en el Dockerfile | `requirements.txt` (runtime) separado de `requirements-dev.txt` (pytest, solo CI) |
| Demo de bloqueo con `node:14-alpine` | Demo de bloqueo con `python:3.7.0-alpine3.8` |

## Evidencia por criterio de la rúbrica

### 1. Arquitectura DRY

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) solo tiene `concurrency`, `uses: jrnueve/ci-central/.github/workflows/ci-docker.yml@main` y `with:` (`image-name`, `python-version`, `publish`). No hay checkout, Docker, Trivy ni login.
- En Actions el job aparece como **CI central / Test, build, scan y publish**.
- Ejecución inicial completa: https://github.com/jrnueve/calcula-velocidades/actions/runs/50826633246

![Job CI central llamado desde ci-central](docs/evidencias/3.5%20Arquitectura%20DRY.png)

Historial de ejecuciones (verdes, canceladas y la fallida en Trivy):

![Lista de ejecuciones en Actions](docs/evidencias/3.1%20Lista%20de%20ejecuciones.png)

### 2. Optimización

**Caché con `actions/cache` dentro de la Composite Action** (segunda ejecución, sin cambios de dependencias):
https://github.com/jrnueve/calcula-velocidades/actions/runs/50829036565

```
Cache restored from key: Linux-py3.14-pip-90e86dd4fdb08ca777586b9c842a6ced965a977ae62922562d4245cc31b21251
Cache hit exacto: true
#11 CACHED ... #18 CACHED      <- capas de Docker desde la caché type=gha
```

![Caché restaurada en la Composite Action](docs/evidencias/3.2%20Cache_1.png)

![Cache hit exacto](docs/evidencias/3.2%20Cache_2.png)

![Capas CACHED en el build](docs/evidencias/3.2%20Cache_3.png)

**Concurrencia con `cancel-in-progress: true`** (dos pushes seguidos; el primero se cancela a los 6 s):
https://github.com/jrnueve/calcula-velocidades/actions/runs/50831038678

![Ejecución cancelada por concurrencia](docs/evidencias/3.3%20Concurrencia.png)

### 3. Seguridad inmutable

**Gatekeeper de Trivy** (`exit-code: "1"`, `severity: CRITICAL`) con base vulnerable `python:3.7.0-alpine3.8`:
https://github.com/jrnueve/calcula-velocidades/actions/runs/50843413572

- Tests y build: verdes.
- **Escaneo de vulnerabilidades con Trivy: falla** con 4 CVEs `CRITICAL` con parche disponible:

| Paquete | CVE | Instalada | Corregida |
|---|---|---|---|
| libbz2 | CVE-2019-12900 | 1.0.6-r6 | 1.0.6-r7 |
| musl, musl-utils | CVE-2019-14697 | 1.1.19-r10 | 1.1.19-r11 |
| sqlite-libs | CVE-2019-8457 | 3.24.0-r0 | 3.25.3-r1 |

- **Login en GHCR** y **Publicar la imagen**: omitidos. El tag `sha-ea68cd1` no existe en el registro.
- `despliegue-simulado`: omitido.

![Trivy bloquea la imagen y la publicación se omite](docs/evidencias/3.4%20Bloqueo%20de%20Trivy.png)

Restauración con `git revert` (sin reescribir la historia), de nuevo en verde:
https://github.com/jrnueve/calcula-velocidades/actions/runs/50844750806

**Dockerfile multi-stage** ([Dockerfile](Dockerfile)): la etapa `build` instala las dependencias en un virtualenv; la etapa `runtime` copia solo el virtualenv y el código, sin pytest ni caché de pip, y corre con un usuario sin privilegios.

> Nota: un primer intento con `python:3.7-slim-buster` (commit `fce44c2`) pasó el escaneo. Debian 10 dejó de recibir parches y sus CVEs nuevos figuran como "sin parche", que `ignore-unfixed: true` descarta. Se eligió una base con CVEs críticos **con parche disponible**, que es lo que la política corporativa debe bloquear.

### 4. Gestión de artefactos

Cada imagen en GHCR tiene un tag `sha-xxxxxxx` que coincide con el commit que la generó (`docker/metadata-action` con `type=sha,format=short`). `latest` solo se agrega en `main`.

| Tag en GHCR | Commit |
|---|---|
| `sha-fffd784`, `latest` | `fffd784` Revert (restauración) |
| `sha-25e1826` | `25e1826` ci: prueba de concurrencia 2 |
| `sha-cd5e262` | `cd5e262` ci: segunda ejecución para evidenciar caché |
| `sha-c79c3d3` | `c79c3d3` feat: servicio calcula-velocidades |

Los commits sin imagen confirman los controles: `ea68cd1` (bloqueado por Trivy) y `90c1e39` (cancelado por concurrencia).

```bash
docker pull ghcr.io/jrnueve/calcula-velocidades:sha-fffd784
```

### 5. Bonus: GitHub Environments y aprobación manual

- Environment `produccion` con **Required reviewers**: `jrnueve`.

![Environment produccion con revisor obligatorio](docs/evidencias/4.5%20Enviroment.png)

- Job `despliegue-simulado` con `needs: ci` y `environment: produccion`: queda en *Waiting* hasta la aprobación.

![despliegue-simulado esperando aprobación](docs/evidencias/4.2%20Waiting_1.png)

- Historial de despliegues aprobados: https://github.com/jrnueve/calcula-velocidades/deployments/activity_log?environments_filter=produccion

![Historial de despliegues a produccion](docs/evidencias/4.5%20Deployments.png)

- Despliegue aprobado:

![Log del despliegue aprobado](docs/evidencias/4.4%20Aprobado.png)
- Log después de aprobar (ejecución https://github.com/jrnueve/calcula-velocidades/actions/runs/50826633246):

```
Iniciando despliegue hacia Producción
Imagen aprobada para desplegar: ghcr.io/jrnueve/calcula-velocidades:sha-c79c3d3
```

## Uso de la aplicación

```bash
docker run --rm -p 8000:8000 ghcr.io/jrnueve/calcula-velocidades:latest
```

Abrir http://localhost:8000, subir un CSV con la columna `speed` y presionar **Calcular**. Detalle en el [README](README.md).
