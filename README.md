# calcula-velocidades

Servicio web que recibe un CSV de reportes GPS y muestra en pantalla la velocidad promedio y la velocidad máxima.

Es el microservicio consumidor del TP integrador: su pipeline solo llama a la plantilla central de [`ci-central`](https://github.com/jrnueve/ci-central).

## Uso local con Docker Compose

```bash
docker compose up -d --build
```

1. Abrí http://localhost:8000
2. Elegí el CSV y presioná **Calcular**.
3. El resultado aparece en la página.

También se puede usar desde consola:

```bash
curl -F "archivo=@data/abc123.csv" http://localhost:8000/procesar
```

```json
{
  "archivo": "abc123.csv",
  "reportes": 155868,
  "reportes_validos": 155868,
  "velocidad_promedio": 12.05,
  "velocidad_promedio_en_movimiento": 20.9,
  "velocidad_maxima": 120.0
}
```

Para apagarlo: `docker compose down`.

## Formato de entrada

CSV con encabezado y una columna `speed` (km/h). Las demás columnas se ignoran.

- Se descartan los valores vacíos, no numéricos o negativos.
- `velocidad_promedio` usa todos los reportes válidos, incluidos los detenidos (`speed = 0`).
- `velocidad_promedio_en_movimiento` usa solo los reportes con `speed > 0`.

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/` | Formulario de carga |
| POST | `/procesar` | Campo `archivo` (CSV). Devuelve el resultado en JSON, o `400` con `{"error": ...}` |
| GET | `/health` | `{"status": "ok"}` |

## Configuración

| Variable | Default | Descripción |
|---|---|---|
| `MAX_UPLOAD_MB` | `200` | Tamaño máximo del CSV |
| `LOG_LEVEL` | `INFO` | Nivel de logs |

## Tests

```bash
docker run --rm -v "$PWD:/src" -w /src python:3.14-slim \
  sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q"
```

O con un virtualenv local: `pip install -r requirements-dev.txt` y `python -m pytest -q`.

## Estructura

```
calcula-velocidades/
├── app.py                      <- Flask: carga del CSV y respuesta
├── velocidades.py              <- cálculo de velocidad promedio y máxima
├── templates/index.html        <- frontend
├── tests/test_app.py           <- tests con pytest
├── requirements.txt            <- dependencias de la app (van a la imagen)
├── requirements-dev.txt        <- + pytest (solo CI)
├── Dockerfile                  <- multi-stage, Python 3.14, usuario sin privilegios
├── docker-compose.yml
└── .github/workflows/ci.yml    <- concurrency + llamada a ci-central + despliegue simulado
```

## CI/CD

`.github/workflows/ci.yml` no tiene pasos de construcción. Llama a `jrnueve/ci-central/.github/workflows/ci-docker.yml@main`, que:

1. Prepara Python 3.14 con caché de pip e instala `requirements-dev.txt`.
2. Corre `python -m pytest -q`.
3. Construye la imagen, la escanea con Trivy y frena el pipeline si hay vulnerabilidades `CRITICAL`.
4. Publica `ghcr.io/jrnueve/calcula-velocidades:sha-xxxxxxx` y `latest`.

Después, el job `despliegue-simulado` espera aprobación manual en el environment `produccion`.

Para la demostración del bloqueo se cambió la etapa final del `Dockerfile` por `FROM python:3.7.0-alpine3.8 AS runtime` (y `USER 10001:10001`, porque Alpine no trae `useradd`). Trivy encuentra 4 CVEs `CRITICAL` con parche disponible y la imagen no se publica. Ver [ENTREGA.md](ENTREGA.md).
