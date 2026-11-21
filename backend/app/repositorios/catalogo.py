"""Repositorio del catálogo: expansiones y cartas (componente REP, compartido por API y ETL)."""
from sqlalchemy import func, select, tuple_, update
from sqlalchemy.dialects.postgresql import distinct_on, insert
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


# --- Consultas de la API (CAT: RF-01, RF-02, RF-04, RF-05) ---

# Orden de preferencia para elegir la variante principal de una carta (su precio aparece en el listado).
ORDEN_VARIANTES = ("normal", "holofoil", "reverseHolofoil", "1stEditionHolofoil", "1stEditionNormal")


def _precio_principal():
    """Subconsulta: último precio de la variante principal de cada carta (para ordenar por precio)."""
    from sqlalchemy import String, case, cast

    from app.modelos import HistoricoPrecio as H

    ultimos = (
        select(H.id_carta, H.variante, H.precio_mercado)
        .ext(distinct_on(H.id_carta, H.variante))
        .order_by(H.id_carta, H.variante, H.fecha_fuente.desc())
        .subquery()
    )
    prioridad = case({v: i for i, v in enumerate(ORDEN_VARIANTES)}, value=cast(ultimos.c.variante, String), else_=99)
    return (
        select(ultimos.c.id_carta, ultimos.c.precio_mercado.label("precio"))
        .ext(distinct_on(ultimos.c.id_carta))
        .order_by(ultimos.c.id_carta, prioridad)
        .subquery()
    )


def buscar(sesion: Session, *, texto: str = "", numero: str | None = None, total_impreso: int | None = None,
           expansion: str = "", rareza: str = "", supertipo: str = "", orden: str = "nombre-asc",
           limite: int = 12, desplazamiento: int = 0) -> tuple[list[tuple[Carta, Expansion]], int]:
    """Busca cartas activas. `texto` ya viene normalizado (minúsculas, sin tildes)."""
    consulta = select(Carta, Expansion).join(Expansion, Expansion.id_expansion == Carta.id_expansion).where(Carta.activa.is_(True))
    if texto:
        consulta = consulta.where(Carta.nombre_busqueda.contains(texto, autoescape=True))
    if numero is not None:
        # TCGdex rellena con ceros (006): se comparan sin ceros a la izquierda.
        consulta = consulta.where(func.ltrim(Carta.numero, "0") == numero.lstrip("0"))
        if total_impreso is not None:
            consulta = consulta.where(Expansion.total_impreso == total_impreso)
    if expansion:
        consulta = consulta.where(Expansion.nombre == expansion)
    if rareza:
        consulta = consulta.where(Carta.rareza == rareza)
    if supertipo:
        consulta = consulta.where(Carta.supertipo == supertipo)

    total = sesion.scalar(select(func.count()).select_from(consulta.subquery()))

    if orden in ("precio-asc", "precio-desc"):
        principal = _precio_principal()
        consulta = consulta.outerjoin(principal, principal.c.id_carta == Carta.id_carta)
        precio = principal.c.precio.asc() if orden == "precio-asc" else principal.c.precio.desc()
        consulta = consulta.order_by(precio.nulls_last(), Carta.nombre, Carta.id_carta)
    elif orden == "nombre-desc":
        consulta = consulta.order_by(Carta.nombre.desc(), Carta.id_carta)
    elif orden == "lanzamiento-desc":
        consulta = consulta.order_by(Expansion.fecha_lanzamiento.desc().nulls_last(), Carta.nombre, Carta.id_carta)
    else:  # nombre-asc: nombre y fecha de lanzamiento de la expansión (RF-01)
        consulta = consulta.order_by(Carta.nombre, Expansion.fecha_lanzamiento.nulls_last(), Carta.id_carta)

    filas = sesion.execute(consulta.limit(limite).offset(desplazamiento)).all()
    return [(c, e) for c, e in filas], total


def por_id(sesion: Session, id_carta: str) -> tuple[Carta, Expansion] | None:
    fila = sesion.execute(
        select(Carta, Expansion).join(Expansion, Expansion.id_expansion == Carta.id_expansion).where(Carta.id_carta == id_carta)
    ).first()
    return (fila[0], fila[1]) if fila else None


def por_ids(sesion: Session, ids: list[str]) -> dict[str, tuple[Carta, Expansion]]:
    if not ids:
        return {}
    filas = sesion.execute(
        select(Carta, Expansion).join(Expansion, Expansion.id_expansion == Carta.id_expansion).where(Carta.id_carta.in_(ids))
    ).all()
    return {c.id_carta: (c, e) for c, e in filas}


def opciones_filtro(sesion: Session) -> dict[str, list[str]]:
    """Expansiones (más recientes primero) y rarezas presentes en el catálogo activo."""
    activas = select(Carta.id_expansion).where(Carta.activa.is_(True)).distinct().subquery()
    expansiones = sesion.scalars(
        select(Expansion.nombre).where(Expansion.id_expansion.in_(select(activas.c.id_expansion)))
        .order_by(Expansion.fecha_lanzamiento.desc().nulls_last(), Expansion.nombre)
    ).all()
    rarezas = sesion.scalars(
        select(Carta.rareza).where(Carta.activa.is_(True), Carta.rareza.is_not(None)).distinct().order_by(Carta.rareza)
    ).all()
    return {"expansiones": list(expansiones), "rarezas": list(rarezas)}


def sugerir_nombre(sesion: Session, texto: str, umbral: float = 0.35) -> str | None:
    """«¿Quisiste decir…?»: nombre más parecido por similitud de trigramas (pg_trgm)."""
    similitud = func.similarity(Carta.nombre_busqueda, texto)
    return sesion.scalar(
        select(Carta.nombre).where(Carta.activa.is_(True), similitud >= umbral)
        .order_by(similitud.desc(), Carta.nombre).limit(1)
    )
