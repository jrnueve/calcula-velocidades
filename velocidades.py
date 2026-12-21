"""
velocidades.py - Estadísticas de velocidad a partir de un CSV de reportes GPS.
"""

import io

import pandas as pd

COLUMNA_VELOCIDAD = "speed"


def calcular_velocidades(contenido: bytes) -> dict:
    """
    Lee un CSV con la columna 'speed' y devuelve las velocidades promedio y máxima.

    Se descartan los valores vacíos, no numéricos o negativos.
    'promedio_en_movimiento' considera solo los reportes con velocidad mayor a 0.
    """
    try:
        df = pd.read_csv(io.BytesIO(contenido), usecols=lambda c: c == COLUMNA_VELOCIDAD)
    except Exception as e:
        raise ValueError(f"No se pudo leer el CSV: {e}") from e

    if COLUMNA_VELOCIDAD not in df.columns:
        raise ValueError(f"El CSV no tiene la columna '{COLUMNA_VELOCIDAD}'.")

    velocidades = pd.to_numeric(df[COLUMNA_VELOCIDAD], errors="coerce")
    validas = velocidades[velocidades >= 0].dropna()
    if validas.empty:
        raise ValueError("El CSV no tiene velocidades válidas.")

    en_movimiento = validas[validas > 0]
    return {
        "reportes": int(len(df)),
        "reportes_validos": int(len(validas)),
        "velocidad_promedio": round(float(validas.mean()), 2),
        "velocidad_promedio_en_movimiento": (
            round(float(en_movimiento.mean()), 2) if not en_movimiento.empty else 0.0
        ),
        "velocidad_maxima": round(float(validas.max()), 2),
    }
