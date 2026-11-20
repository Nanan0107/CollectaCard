"""Punto de entrada del Worker ETL: python -m etl.actualizar [--expansiones a,b,c]

Lo ejecuta GitHub Actions a diario (ADR-005). Código de salida 1 si la ejecución falla, para que
el planificador notifique al equipo.
"""
import argparse
import logging
import os
import sys
import time
from typing import Callable

from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.config import url_bd
from app.db import crear_fabrica_sesiones, crear_motor

from . import bitacora
from .cliente_http import ClienteHTTP
from .fuente_tcgdex import URL_TCGDEX, FuenteTCGdex
from .orquestador import ejecutar

# Expansiones del prototipo (~986 cartas): una por era, con cartas muy buscadas.
EXPANSIONES_POR_DEFECTO = ["base1", "swsh7", "sv03.5", "sv08", "me01"]

ESPERAS_BD = (2, 4, 8)  # segundos entre intentos; cubre el arranque en frío de Neon

log = logging.getLogger(__name__)


def esperar_bd(motor, dormir: Callable[[float], None] = time.sleep) -> bool:
    """Comprueba la conexión (SELECT 1) con reintentos; Neon tarda unos segundos en despertar tras suspenderse."""
    for intento in range(len(ESPERAS_BD) + 1):
        try:
            with motor.connect() as conexion:
                conexion.execute(text("SELECT 1"))
            return True
        except OperationalError as e:
            if intento == len(ESPERAS_BD):
                log.error("No se pudo conectar a la base de datos tras %d intentos: %s",
                          intento + 1, (str(e).splitlines() or [""])[0])
                return False
            log.warning("Base de datos no disponible (¿arranque en frío?); reintento %d en %d s.",
                        intento + 1, ESPERAS_BD[intento])
            dormir(ESPERAS_BD[intento])
    return False


def leer_argumentos(argv=None):
    parser = argparse.ArgumentParser(description="Actualiza el catálogo y los precios desde TCGdex.")
    parser.add_argument("--expansiones", default=os.environ.get("ETL_EXPANSIONES"),
                        help="Id de expansiones de TCGdex separados por comas "
                             f"(por defecto ETL_EXPANSIONES o {','.join(EXPANSIONES_POR_DEFECTO)}).")
    parser.add_argument("--intervalo", type=float, default=0.25,
                        help="Segundos mínimos entre solicitudes a la fuente (por defecto 0.25).")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    bitacora.configurar()
    args = leer_argumentos(argv)
    expansiones = [e.strip() for e in (args.expansiones or "").split(",") if e.strip()] or EXPANSIONES_POR_DEFECTO

    motor = crear_motor(url_bd())
    if not esperar_bd(motor):
        return 1  # sin conexión no se crea ninguna ejecución
    fabrica = crear_fabrica_sesiones(motor)
    fuente = FuenteTCGdex(ClienteHTTP(URL_TCGDEX, intervalo_minimo=args.intervalo))
    tiempo_max = float(os.environ.get("ETL_TIEMPO_MAX_MIN", "50")) * 60
    resumen = ejecutar(fabrica, fuente, expansiones, tiempo_max=tiempo_max)
    c = fuente.cliente
    log.info("Fuente: %d solicitudes, %d reintentos, %d respuestas 429.", c.solicitudes, c.reintentos, c.respuestas_429)
    return 1 if resumen.estado == "fallida" else 0


if __name__ == "__main__":
    sys.exit(main())
