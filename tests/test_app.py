"""Tests mínimos del servicio (se ejecutan con: python -m pytest -q)."""

import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app  # noqa: E402
from velocidades import calcular_velocidades  # noqa: E402

CSV = (
    "latitude,longitude,speed,timestamp,domain\n"
    "-34.63,-58.48,0,2024-10-04 10:41:43-03:00,ABC123\n"
    "-34.63,-58.48,30,2024-10-04 10:42:43-03:00,ABC123\n"
    "-34.63,-58.48,60,2024-10-04 10:43:43-03:00,ABC123\n"
    "-34.63,-58.48,,2024-10-04 10:44:43-03:00,ABC123\n"     # vacío: se descarta
    "-34.63,-58.48,-5,2024-10-04 10:45:43-03:00,ABC123\n"   # negativo: se descarta
)


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _upload(client, contenido: str, nombre: str = "datos.csv"):
    data = {"archivo": (io.BytesIO(contenido.encode()), nombre)}
    return client.post("/procesar", data=data, content_type="multipart/form-data")


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_index_muestra_formulario(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b'name="archivo"' in resp.data


def test_calcular_velocidades():
    r = calcular_velocidades(CSV.encode())
    assert r["reportes"] == 5
    assert r["reportes_validos"] == 3
    assert r["velocidad_promedio"] == 30.0
    assert r["velocidad_promedio_en_movimiento"] == 45.0
    assert r["velocidad_maxima"] == 60.0


def test_calcular_velocidades_sin_columna_speed():
    with pytest.raises(ValueError, match="speed"):
        calcular_velocidades(b"latitude,longitude\n-34.6,-58.4\n")


def test_procesar_devuelve_resultado(client):
    resp = _upload(client, CSV, nombre="abc.csv")
    assert resp.status_code == 200
    datos = resp.get_json()
    assert datos["archivo"] == "abc.csv"
    assert datos["velocidad_maxima"] == 60.0


def test_rechaza_archivo_que_no_es_csv(client):
    resp = _upload(client, CSV, nombre="datos.txt")
    assert resp.status_code == 400
    assert "csv" in resp.get_json()["error"]


def test_rechaza_csv_sin_velocidades_validas(client):
    resp = _upload(client, "speed\n\n-1\n")
    assert resp.status_code == 400
