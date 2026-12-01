"""Datos semilla: exporta e importa el catálogo y los precios para levantar el sistema sin depender de TCGdex.

    python -m scripts.semilla exportar [--carpeta datos/semilla]   # desde una base con datos (lo hace el equipo)
    python -m scripts.semilla importar [--carpeta datos/semilla]   # en una base vacía (lo hace docker compose)

Se exportan solo tablas del catálogo y del historial (EXPANSIONES, EJECUCIONES_ETL, CARTAS, HISTORICO_PRECIOS),
nunca usuarios, sesiones ni colecciones. El historial sintético de demostración viaja ligado a su ejecución
marcada «SINTÉTICO», así que sigue siendo identificable (y borrable con sembrar_historial_demo --borrar).
"""
import argparse
import gzip
import logging
import sys
from pathlib import Path

from sqlalchemy import text

from app.config import url_bd
from app.db import crear_motor

log = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "datos" / "semilla"

# Orden de carga: respeta las llaves foráneas. Columnas explícitas para no depender del orden físico.
TABLAS = {
    "expansiones": ["id_expansion", "nombre", "serie", "total_impreso", "fecha_lanzamiento"],
    "ejecuciones_etl": ["id_ejecucion", "inicio", "fin", "estado", "expansiones", "ultima_pagina", "procesadas",
                        "insertadas", "omitidas", "fallidas", "mensaje_error"],
    "cartas": ["id_carta", "id_expansion", "numero", "nombre", "nombre_busqueda", "supertipo", "subtipos", "tipos",
               "rareza", "url_imagen_peq", "url_imagen_gde", "activa", "actualizada_en"],
    "historico_precios": ["id_precio", "id_carta", "variante", "fuente", "precio_mercado", "precio_bajo", "precio_alto",
                          "moneda", "fecha_fuente", "capturado_en", "id_ejecucion"],
}
CON_IDENTIDAD = {"ejecuciones_etl": "id_ejecucion", "historico_precios": "id_precio"}


def exportar(carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    motor = crear_motor(url_bd())
    with motor.connect() as conexion:
        cursor = conexion.connection.cursor()
        for tabla, columnas in TABLAS.items():
            destino = carpeta / f"{tabla}.csv.gz"
            filas = 0
            orden = columnas[0]
            sql = f"COPY (SELECT {', '.join(columnas)} FROM {tabla} ORDER BY {orden}) TO STDOUT WITH (FORMAT csv, HEADER true)"
            with gzip.open(destino, "wb", compresslevel=9) as salida, cursor.copy(sql) as copia:
                for bloque in copia:
                    salida.write(bloque)
            with gzip.open(destino, "rt", encoding="utf-8") as f:
                filas = sum(1 for _ in f) - 1
            log.info("%s: %d filas -> %s (%.1f KB)", tabla, filas, destino.name, destino.stat().st_size / 1024)


def importar(carpeta: Path) -> bool:
    """Carga la semilla si la base no tiene cartas. Devuelve True si cargó datos."""
    motor = crear_motor(url_bd())
    with motor.begin() as conexion:
        if conexion.scalar(text("SELECT count(*) FROM cartas")):
            log.info("La base ya tiene cartas: no se carga la semilla.")
            return False
        cursor = conexion.connection.cursor()
        for tabla, columnas in TABLAS.items():
            origen = carpeta / f"{tabla}.csv.gz"
            if not origen.exists():
                raise FileNotFoundError(f"Falta {origen}")
            sql = f"COPY {tabla} ({', '.join(columnas)}) FROM STDIN WITH (FORMAT csv, HEADER true)"
            with gzip.open(origen, "rb") as entrada, cursor.copy(sql) as copia:
                while bloque := entrada.read(1 << 16):
                    copia.write(bloque)
            log.info("%s: cargada", tabla)
        # Las columnas de identidad deben seguir después del último id importado.
        for tabla, columna in CON_IDENTIDAD.items():
            conexion.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{tabla}', '{columna}'), "
                f"COALESCE((SELECT max({columna}) FROM {tabla}), 0) + 1, false)"))
        conteos = {t: conexion.scalar(text(f"SELECT count(*) FROM {t}")) for t in TABLAS}
    log.info("Semilla cargada: %s", conteos)
    return True


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("accion", choices=["exportar", "importar"])
    p.add_argument("--carpeta", type=Path, default=CARPETA)
    args = p.parse_args(argv)
    if args.accion == "exportar":
        exportar(args.carpeta)
    else:
        importar(args.carpeta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
