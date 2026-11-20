"""Repositorio del catálogo: expansiones y cartas (componente REP, compartido por API y ETL)."""
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modelos import Carta, Expansion


def upsert_expansion(sesion: Session, datos: dict) -> None:
    sentencia = insert(Expansion).values(**datos)
    sentencia = sentencia.on_conflict_do_update(
        index_elements=[Expansion.id_expansion],
        set_={k: sentencia.excluded[k] for k in datos if k != "id_expansion"},
    )
    sesion.execute(sentencia)


def upsert_cartas(sesion: Session, cartas: list[dict]) -> None:
    """Inserta o actualiza cartas por id. Una carta que vuelve a aparecer queda activa."""
    if not cartas:
        return
    sentencia = insert(Carta).values(cartas)
    columnas = [k for k in cartas[0] if k != "id_carta"]
    sentencia = sentencia.on_conflict_do_update(
        index_elements=[Carta.id_carta],
        set_={k: sentencia.excluded[k] for k in columnas},
    )
    sesion.execute(sentencia)


def desactivar_ausentes(sesion: Session, id_expansion: str, ids_presentes: list[str]) -> int:
    """Marca activa = false las cartas de la expansión que ya no publica la fuente; su historial se conserva."""
    resultado = sesion.execute(
        update(Carta)
        .where(Carta.id_expansion == id_expansion, Carta.activa.is_(True), Carta.id_carta.not_in(ids_presentes))
        .values(activa=False)
    )
    return resultado.rowcount or 0
