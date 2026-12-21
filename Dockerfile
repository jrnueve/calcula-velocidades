# syntax=docker/dockerfile:1

# =========================================================
# Etapa 1: build
# Instala las dependencias en un virtualenv aislado.
# =========================================================
FROM python:3.14-slim AS build

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Primero solo requirements.txt: esta capa se cachea mientras no cambie.
COPY requirements.txt .
RUN pip install -r requirements.txt

# =========================================================
# Etapa 2: runtime
# Solo Python, el virtualenv y el código.
# =========================================================
FROM python:3.7-slim-buster AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY app.py velocidades.py ./
COPY templates ./templates

# No correr como root.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120", "app:app"]
