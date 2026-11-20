"""Punto de entrada del Worker ETL: python -m etl.actualizar [--expansiones a,b,c]

Lo ejecuta GitHub Actions a diario (ADR-005). Código de salida 1 si la ejecución falla, para que
el planificador notifique al equipo.
"""
import argparse
import logging
import os
import sys

from app.config import url_bd
from app.db import crear_fabrica_sesiones, crear_motor

from .cliente_http import ClienteHTTP
from .fuente_tcgdex import URL_TCGDEX, FuenteTCGdex
from .orquestador import ejecutar

# Expansiones del prototipo (~986 cartas): una por era, con cartas muy buscadas.
EXPANSIONES_POR_DEFECTO = ["base1", "swsh7", "sv03.5", "sv08", "me01"]


def leer_argumentos(argv=None):
    parser = argparse.ArgumentParser(description="Actualiza el catálogo y los precios desde TCGdex.")
    parser.add_argument("--expansiones", default=os.environ.get("ETL_EXPANSIONES"),
                        help="Id de expansiones de TCGdex separados por comas "
                             f"(por defecto ETL_EXPANSIONES o {','.join(EXPANSIONES_POR_DEFECTO)}).")
    parser.add_argument("--intervalo", type=float, default=0.25,
                        help="Segundos mínimos entre solicitudes a la fuente (por defecto 0.25).")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = leer_argumentos(argv)
    expansiones = [e.strip() for e in (args.expansiones or "").split(",") if e.strip()] or EXPANSIONES_POR_DEFECTO

    fabrica = crear_fabrica_sesiones(crear_motor(url_bd()))
    fuente = FuenteTCGdex(ClienteHTTP(URL_TCGDEX, intervalo_minimo=args.intervalo))
    resumen = ejecutar(fabrica, fuente, expansiones)
    logging.getLogger(__name__).info("Solicitudes a la fuente: %d", fuente.cliente.solicitudes)
    return 1 if resumen.estado == "fallida" else 0


if __name__ == "__main__":
    sys.exit(main())
