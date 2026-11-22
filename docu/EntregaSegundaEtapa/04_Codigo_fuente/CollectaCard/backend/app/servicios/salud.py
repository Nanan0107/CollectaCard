"""Estado del sistema para /salud (RNF-07, RNF-17)."""
import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.repositorios import ejecuciones as repo_ejecuciones
from app.repositorios import precios as repo_precios

log = logging.getLogger(__name__)


def estado(sesion: Session, ahora) -> dict:
    resultado = {"estado": "ok", "bd": "ok", "hora": ahora.isoformat(), "ultimaActualizacion": None, "frescuraPct": None}
    try:
        sesion.execute(text("SELECT 1"))
        ultima = repo_ejecuciones.ultima_exitosa(sesion)
        resultado["ultimaActualizacion"] = ultima.fin.isoformat() if ultima and ultima.fin else None
        resultado["frescuraPct"] = repo_precios.frescura(sesion, ahora)
    except SQLAlchemyError:
        log.exception("La base de datos no responde")
        resultado.update(estado="degradado", bd="error")
    return resultado
