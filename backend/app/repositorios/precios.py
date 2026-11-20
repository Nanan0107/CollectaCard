"""Repositorio del historial de precios (componente REP)."""
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modelos import HistoricoPrecio


def insertar_precios(sesion: Session, precios: list[dict], id_ejecucion: int) -> int:
    """Inserción idempotente: un precio ya guardado (misma carta, variante, fuente y fecha) se ignora.

    Devuelve cuántos registros nuevos se insertaron.
    """
    if not precios:
        return 0
    filas = [{**p, "id_ejecucion": id_ejecucion} for p in precios]
    sentencia = (
        insert(HistoricoPrecio)
        .values(filas)
        .on_conflict_do_nothing(index_elements=["id_carta", "variante", "fuente", "fecha_fuente"])
        .returning(HistoricoPrecio.id_precio)
    )
    return len(sesion.execute(sentencia).all())
