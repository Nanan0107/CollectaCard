"""Orquestador ETL (componente ETL del C4 nivel 3): extracción por lotes, carga y métricas.

Un lote es una expansión. Cada lote se carga en su propia transacción: si falla, solo ese lote se
revierte y los anteriores quedan confirmados (DAS §5, fallas y reanudación).
"""
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Callable

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.modelos import EjecucionETL
from app.repositorios import catalogo, ejecuciones, precios as repo_precios

from .fuente import ErrorFuente, FuenteDePrecios, RecursoNoEncontrado
from .validacion import CartaInvalida, preparar_carta, preparar_expansion

log = logging.getLogger(__name__)

MAX_FALLOS_SEGUIDOS = 5  # si la fuente falla tantas cartas seguidas, se asume caída y se detiene


@dataclass
class Resumen:
    id_ejecucion: int | None
    estado: str  # exitosa, fallida u omitida (no inició por haber otra en curso)
    procesadas: int = 0
    insertadas: int = 0
    omitidas: int = 0
    fallidas: int = 0
    lote_inicial: int = 0
    mensaje_error: str | None = None


def _ahora() -> datetime:
    return datetime.now(UTC)


def _mensaje_seguro(error: Exception) -> str:
    """Primera línea del error, sin el SQL completo ni parámetros (RNF de bitácora sin datos sensibles)."""
    primera = (str(error).splitlines() or [""])[0]
    return f"{type(error).__name__}: {primera}"[:500]


def ejecutar(fabrica: sessionmaker, fuente: FuenteDePrecios, expansiones: list[str], *,
             ahora: Callable[[], datetime] = _ahora) -> Resumen:
    # 1. Planificación: cerrar abandonadas, impedir concurrencia y decidir desde qué lote empezar.
    try:
        with fabrica() as s, s.begin():
            if ejecuciones.cerrar_abandonadas(s, ahora()):
                log.warning("Se cerró como fallida una ejecución abandonada.")
            if ejecuciones.hay_en_curso(s):
                log.warning("Ya hay una ejecución en curso; esta no inicia.")
                return Resumen(None, "omitida")
            lote_inicial = ejecuciones.pagina_para_reanudar(s, expansiones, ahora())
            ejecucion = ejecuciones.crear(s, expansiones, lote_inicial, ahora())
            id_ejecucion = ejecucion.id_ejecucion
    except IntegrityError:  # otra ejecución se registró entre la verificación y la inserción
        log.warning("Otra ejecución inició al mismo tiempo; esta no inicia.")
        return Resumen(None, "omitida")

    resumen = Resumen(id_ejecucion, "en_curso", lote_inicial=lote_inicial)
    if lote_inicial:
        log.info("Reanudando la ejecución del día desde el lote %d de %d.", lote_inicial + 1, len(expansiones))
    log.info("Ejecución %d iniciada: %s", id_ejecucion, ", ".join(expansiones))

    try:
        for numero_lote, id_expansion in enumerate(expansiones, start=1):
            if numero_lote <= lote_inicial:
                continue
            _procesar_lote(fabrica, fuente, id_ejecucion, numero_lote, id_expansion, resumen)
        resumen.estado = "exitosa"
    except Exception as e:  # cualquier falla deja la ejecución registrada como fallida
        resumen.estado = "fallida"
        resumen.mensaje_error = _mensaje_seguro(e)
        log.error("Ejecución %d fallida: %s", id_ejecucion, resumen.mensaje_error)

    with fabrica() as s, s.begin():
        s.execute(update(EjecucionETL).where(EjecucionETL.id_ejecucion == id_ejecucion)
                  .values(estado=resumen.estado, fin=ahora(), mensaje_error=resumen.mensaje_error))
    log.info("Ejecución %d %s: %d procesadas, %d precios insertados, %d omitidos, %d fallidas.",
             id_ejecucion, resumen.estado, resumen.procesadas, resumen.insertadas, resumen.omitidas, resumen.fallidas)
    return resumen


def _procesar_lote(fabrica, fuente: FuenteDePrecios, id_ejecucion: int, numero_lote: int,
                   id_expansion: str, resumen: Resumen) -> None:
    # Extracción y transformación (fuera de la transacción: no se retiene una conexión durante la red).
    try:
        expansion = fuente.obtener_expansion(id_expansion)
    except ErrorFuente as e:
        raise ErrorFuente(f"No se pudo obtener la expansión {id_expansion}: {e}") from e

    cartas, precios = {}, []
    procesadas = omitidas = fallidas = fallos_seguidos = 0
    for id_carta in expansion.ids_cartas:
        procesadas += 1
        try:
            resultado = preparar_carta(fuente.obtener_carta(id_carta), fuente=fuente.origen_precio)
            if resultado.carta["id_expansion"] != expansion.id:
                raise CartaInvalida(f"pertenece a {resultado.carta['id_expansion']}, no a {expansion.id}")
        except (RecursoNoEncontrado, CartaInvalida) as e:
            fallidas += 1
            log.warning("Carta %s fallida: %s", id_carta, e)
            continue
        except ErrorFuente as e:
            fallidas += 1
            fallos_seguidos += 1
            log.warning("Carta %s fallida: %s", id_carta, e)
            if fallos_seguidos >= MAX_FALLOS_SEGUIDOS:
                raise ErrorFuente(f"La fuente falló {fallos_seguidos} cartas seguidas en {id_expansion}") from e
            continue
        fallos_seguidos = 0
        cartas[resultado.carta["id_carta"]] = resultado.carta
        precios.extend(resultado.precios)
        omitidas += resultado.omitidos

    # Carga: una transacción por lote, junto con el avance de la ejecución.
    with fabrica() as s, s.begin():
        catalogo.upsert_expansion(s, preparar_expansion(expansion))
        catalogo.upsert_cartas(s, list(cartas.values()))
        insertadas = repo_precios.insertar_precios(s, precios, id_ejecucion)
        desactivadas = catalogo.desactivar_ausentes(s, expansion.id, expansion.ids_cartas)
        s.execute(
            update(EjecucionETL).where(EjecucionETL.id_ejecucion == id_ejecucion).values(
                ultima_pagina=numero_lote,
                procesadas=EjecucionETL.procesadas + procesadas,
                insertadas=EjecucionETL.insertadas + insertadas,
                omitidas=EjecucionETL.omitidas + omitidas,
                fallidas=EjecucionETL.fallidas + fallidas,
            )
        )

    resumen.procesadas += procesadas
    resumen.insertadas += insertadas
    resumen.omitidas += omitidas
    resumen.fallidas += fallidas
    log.info("Lote %d (%s) confirmado: %d cartas, %d precios nuevos, %d omitidos, %d fallidas%s.",
             numero_lote, id_expansion, procesadas, insertadas, omitidas, fallidas,
             f", {desactivadas} desactivadas" if desactivadas else "")
