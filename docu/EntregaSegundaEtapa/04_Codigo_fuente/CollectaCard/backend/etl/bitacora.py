"""Bitácora JSON con niveles (RNF-09, DAS LOG): una línea por evento, legible por máquina."""
import json
import logging
from datetime import UTC, datetime


class FormatoJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        evento = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "nivel": record.levelname,
            "modulo": record.name,
            "mensaje": record.getMessage(),
        }
        if record.exc_info:  # solo el tipo: el detalle puede incluir SQL o parámetros
            evento["excepcion"] = record.exc_info[0].__name__
        return json.dumps(evento, ensure_ascii=False)


def configurar(nivel: int = logging.INFO) -> None:
    manejador = logging.StreamHandler()
    manejador.setFormatter(FormatoJSON())
    raiz = logging.getLogger()
    raiz.handlers[:] = [manejador]
    raiz.setLevel(nivel)
