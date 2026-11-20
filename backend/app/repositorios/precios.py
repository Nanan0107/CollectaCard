"""Repositorio del historial de precios (componente REP)."""
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modelos import Carta, HistoricoPrecio

TROZO = 500  # filas por INSERT: PostgreSQL admite 65 535 parámetros por sentencia
VENTANA_FRESCURA = timedelta(hours=48)  # RNF-17


def insertar_precios(sesion: Session, precios: list[dict], id_ejecucion: int) -> int:
    """Inserción idempotente: un precio ya guardado (misma carta, variante, fuente y fecha) se ignora.

    Se inserta en trozos de 500 filas dentro de la transacción de la sesión.
    Devuelve cuántos registros nuevos se insertaron.
    """
    insertadas = 0
    for i in range(0, len(precios), TROZO):
        filas = [{**p, "id_ejecucion": id_ejecucion} for p in precios[i:i + TROZO]]
        sentencia = (
            insert(HistoricoPrecio)
            .values(filas)
            .on_conflict_do_nothing(index_elements=["id_carta", "variante", "fuente", "fecha_fuente"])
            .returning(HistoricoPrecio.id_precio)
        )
        insertadas += len(sesion.execute(sentencia).all())
    return insertadas


def frescura(sesion: Session, ahora: datetime) -> float | None:
    """RNF-17: % de cartas activas con precio en la fuente cuyo último precio tiene 48 h o menos.

    None si ninguna carta activa tiene precio todavía.
    """
    corte = (ahora - VENTANA_FRESCURA).date()
    ultimo = (
        select(HistoricoPrecio.id_carta, func.max(HistoricoPrecio.fecha_fuente).label("ultima"))
        .join(Carta, Carta.id_carta == HistoricoPrecio.id_carta)
        .where(Carta.activa.is_(True))
        .group_by(HistoricoPrecio.id_carta)
        .subquery()
    )
    total, frescas = sesion.execute(
        select(func.count(), func.count().filter(ultimo.c.ultima >= corte)).select_from(ultimo)
    ).one()
    return None if total == 0 else round(100 * frescas / total, 1)
