"""Repositorio del catálogo: expansiones y cartas (componente REP, compartido por API y ETL)."""
from sqlalchemy import func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modelos import Carta, Expansion

TROZO = 500  # filas por INSERT


def upsert_expansion(sesion: Session, datos: dict) -> None:
    sentencia = insert(Expansion).values(**datos)
    sentencia = sentencia.on_conflict_do_update(
        index_elements=[Expansion.id_expansion],
        set_={k: sentencia.excluded[k] for k in datos if k != "id_expansion"},
    )
    sesion.execute(sentencia)


def upsert_cartas(sesion: Session, cartas: list[dict]) -> None:
    """Inserta o actualiza cartas por id. Una carta que vuelve a aparecer queda activa.

    Solo escribe, y solo entonces actualiza `actualizada_en`, si cambió algún campo: así una
    corrida sin cambios no genera escrituras inútiles (WAL) en Neon.
    """
    columnas = [k for k in cartas[0] if k != "id_carta"] if cartas else []
    for i in range(0, len(cartas), TROZO):  # troceo: tope de 65 535 parámetros por sentencia
        sentencia = insert(Carta).values(cartas[i:i + TROZO])
        actuales = tuple_(*(getattr(Carta, k) for k in columnas))
        nuevos = tuple_(*(sentencia.excluded[k] for k in columnas))
        sentencia = sentencia.on_conflict_do_update(
            index_elements=[Carta.id_carta],
            set_={**{k: sentencia.excluded[k] for k in columnas}, "actualizada_en": func.now()},
            where=actuales.is_distinct_from(nuevos),
        )
        sesion.execute(sentencia)


def desactivar_ausentes(sesion: Session, id_expansion: str, ids_presentes: list[str]) -> int:
    """Marca activa = false las cartas de la expansión que ya no publica la fuente; su historial se conserva."""
    resultado = sesion.execute(
        update(Carta)
        .where(Carta.id_expansion == id_expansion, Carta.activa.is_(True), Carta.id_carta.not_in(ids_presentes))
        .values(activa=False, actualizada_en=func.now())
    )
    return resultado.rowcount or 0


def separar_conflictos_de_numero(sesion: Session, id_expansion: str, cartas: dict[str, dict]) -> dict[str, str]:
    """Cartas que chocarían con UNIQUE(id_expansion, numero): el mismo número con otro id_carta.

    Compara con la BD y entre las propias cartas del lote (gana la primera). Devuelve
    {id_carta rechazada: motivo}; así el ETL la cuenta como fallida en vez de revertir el lote.
    """
    dueño = {numero: id_carta for id_carta, numero in sesion.execute(
        select(Carta.id_carta, Carta.numero).where(Carta.id_expansion == id_expansion))}
    rechazadas: dict[str, str] = {}
    for id_carta, carta in cartas.items():
        otro = dueño.get(carta["numero"])
        if otro is not None and otro != id_carta:
            rechazadas[id_carta] = f"el número {carta['numero']} ya pertenece a {otro}"
        else:
            dueño[carta["numero"]] = id_carta
    return rechazadas
