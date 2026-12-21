"""
app.py - Servicio web que calcula las velocidades promedio y máxima de un CSV de reportes GPS.

Flujo: el usuario sube un .csv desde el navegador, el servidor lo procesa con
velocidades.calcular_velocidades() y el resultado se muestra en la página.
"""

import logging
import os

from flask import Flask, jsonify, render_template, request

from velocidades import calcular_velocidades

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("calcula-velocidades")

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "200"))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024


@app.get("/")
def index():
    return render_template("index.html", max_mb=MAX_UPLOAD_MB)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/procesar")
def procesar():
    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename:
        return jsonify(error="No se recibió ningún archivo."), 400
    if not archivo.filename.lower().endswith(".csv"):
        return jsonify(error="El archivo debe tener extensión .csv"), 400

    try:
        resultado = calcular_velocidades(archivo.read())
    except ValueError as e:
        return jsonify(error=str(e)), 400

    resultado["archivo"] = archivo.filename
    logger.info("Procesado %s: %s", archivo.filename, resultado)
    return jsonify(resultado)


@app.errorhandler(413)
def archivo_muy_grande(_e):
    return jsonify(error=f"El archivo supera el límite de {MAX_UPLOAD_MB} MB."), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=False)
