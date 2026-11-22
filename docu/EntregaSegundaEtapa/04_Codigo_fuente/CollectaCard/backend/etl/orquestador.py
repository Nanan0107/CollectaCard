"""Orquestador ETL (componente ETL del C4 nivel 3): extracción por lotes, carga y métricas.

Un lote es una expansión. Cada lote se carga en su propia transacción: si falla, solo ese lote se
revierte y los anteriores quedan confirmados (DAS §5, fallas y reanudación).
"""
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Callable

from sqlalchemy import text, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from app.modelos import EjecucionETL
from app.repositorios import catalogo, ejecuciones, precios as repo_precios

from .fuente import ErrorFuente, FuenteDePrecios, RecursoNoEncontrado
from .validacion import CartaInvalida, preparar_carta, preparar_expansion

log = logging.getLogger(__name__)

MAX_FALLOS_SEGUIDOS = 5  # si la fuente falla tantas cartas seguidas, se asume caída y se detiene
PAUSA_SEGUNDA_PASADA = 30  # s de espera antes de reintentar las cartas que fallaron por la fuente
TIEMPO_MAX_POR_DEFECTO = 50 * 60  # s; menor que el timeout-minutes: 60 del workflow


class TiempoAgotado(Exception):
    """Se superó el presupuesto de tiempo de la ejecución; el lote en curso no se confirma."""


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
             ahora: Callable[[], datetime] = _ahora, tiempo_max: float | None = TIEMPO_MAX_POR_DEFECTO,
             reloj: Callable[[], float] = time.monotonic,
             dormir: Callable[[float], None] = time.sleep) -> Resumen:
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

    limite = None if tiempo_max is None else reloj() + tiempo_max

    def revisar_tiempo() -> None:
        if limite is not None and reloj() > limite:
            raise TiempoAgotado(f"Tiempo agotado: se superaron los {tiempo_max / 60:.0f} min de la ejecución.")

    try:
        for numero_lote, id_expansion in enumerate(expansiones, start=1):
            if numero_lote <= lote_inicial:
                continue
            revisar_tiempo()
            _procesar_lote(fabrica, fuente, id_ejecucion, numero_lote, id_expansion, resumen,
                           revisar_tiempo=revisar_tiempo, dormir=dormir)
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
                   id_expansion: str, resumen: Resumen, *, revisar_tiempo: Callable[[], None] = lambda: None,
                   dormir: Callable[[float], None] = time.sleep) -> None:
    # Extracción y transformación (fuera de la transacción: no se retiene una conexión durante la red).
    try:
        expansion = fuente.obtener_expansion(id_expansion)
    except ErrorFuente as e:
        raise ErrorFuente(f"No se pudo obtener la expansión {id_expansion}: {e}") from e

    def obtener(id_carta: str):
        resultado = preparar_carta(fuente.obtener_carta(id_carta), fuente=fuente.origen_precio)
        if resultado.carta["id_expansion"] != expansion.id:
            raise CartaInvalida(f"pertenece a {resultado.carta['id_expansion']}, no a {expansion.id}")
        return resultado

    cartas, precios = {}, []
    pendientes: list[str] = []  # fallaron por la fuente (no 404 ni inválidas): tienen una segunda pasada
    procesadas = omitidas = fallidas = fallos_seguidos = 0

    def aceptar(resultado) -> None:
        nonlocal omitidas
        cartas[resultado.carta["id_carta"]] = resultado.carta
        precios.extend(resultado.precios)
        omitidas += resultado.omitidos

    for id_carta in expansion.ids_cartas:
        revisar_tiempo()
        procesadas += 1
        try:
            resultado = obtener(id_carta)
        except (RecursoNoEncontrado, CartaInvalida) as e:
            fallidas += 1
            log.warning("Carta %s fallida: %s", id_carta, e)
            continue
        except ErrorFuente as e:
            pendientes.append(id_carta)
            fallos_seguidos += 1
            log.warning("Carta %s fallida; se reintentará al final del lote: %s", id_carta, e)
            if fallos_seguidos >= MAX_FALLOS_SEGUIDOS:
                raise ErrorFuente(f"La fuente falló {fallos_seguidos} cartas seguidas en {id_expansion}") from e
            continue
        fallos_seguidos = 0
        aceptar(resultado)

    # Segunda pasada: una sola vez, tras una pausa. Solo las que vuelvan a fallar cuentan como fallidas.
    if pendientes:
        log.info("Segunda pasada de %d cartas en %s tras %d s.", len(pendientes), id_expansion, PAUSA_SEGUNDA_PASADA)
        dormir(PAUSA_SEGUNDA_PASADA)
        for id_carta in pendientes:
            revisar_tiempo()
            try:
                aceptar(obtener(id_carta))
            except (ErrorFuente, CartaInvalida) as e:  # incluye RecursoNoEncontrado
                fallidas += 1
                log.warning("Carta %s fallida tras la segunda pasada: %s", id_carta, e)

    # Carga: una transacción por lote. Si la conexión se corta (Neon) o hay un choque inesperado,
    # se reintenta una vez con una sesión nueva; si vuelve a fallar, la ejecución termina fallida.
    for intento in (1, 2):
        try:
            insertadas, desactivadas, rechazadas = _cargar_lote(
                fabrica, expansion, cartas, precios, id_ejecucion, numero_lote, procesadas, omitidas, fallidas)
            break
        except (OperationalError, IntegrityError) as e:
            if intento == 2:
                raise
            log.warning("Falló la carga del lote %d (%s); se reintenta con una sesión nueva: %s",
                        numero_lote, id_expansion, _mensaje_seguro(e))
    fallidas += len(rechazadas)

    resumen.procesadas += procesadas
    resumen.insertadas += insertadas
    resumen.omitidas += omitidas
    resumen.fallidas += fallidas
    log.info("Lote %d (%s) confirmado: %d cartas, %d precios nuevos, %d omitidos, %d fallidas%s.",
             numero_lote, id_expansion, procesadas, insertadas, omitidas, fallidas,
             f", {desactivadas} desactivadas" if desactivadas else "")


def _cargar_lote(fabrica, expansion, cartas: dict, precios: list, id_ejecucion: int, numero_lote: int,
                 procesadas: int, omitidas: int, fallidas: int) -> tuple[int, int, dict[str, str]]:
    """Orden de carga: expansión → cartas → precios → desactivación → avance, en una sola transacción."""
    with fabrica() as s, s.begin():
        s.execute(text("SET LOCAL statement_timeout = '60s'"))  # un bloqueo no debe consumir el job
        rechazadas = catalogo.separar_conflictos_de_numero(s, expansion.id, cartas)
        for id_carta, motivo in rechazadas.items():
            log.warning("Carta %s fallida: %s", id_carta, motivo)
        aceptadas = [c for i, c in cartas.items() if i not in rechazadas]
        precios_ok = [p for p in precios if p["id_carta"] not in rechazadas]

        catalogo.upsert_expansion(s, preparar_expansion(expansion))
        catalogo.upsert_cartas(s, aceptadas)
        insertadas = repo_precios.insertar_precios(s, precios_ok, id_ejecucion)
        desactivadas = catalogo.desactivar_ausentes(s, expansion.id, expansion.ids_cartas)
        s.execute(
            update(EjecucionETL).where(EjecucionETL.id_ejecucion == id_ejecucion).values(
                ultima_pagina=numero_lote,
                procesadas=EjecucionETL.procesadas + procesadas,
                insertadas=EjecucionETL.insertadas + insertadas,
                omitidas=EjecucionETL.omitidas + omitidas,
                fallidas=EjecucionETL.fallidas + fallidas + len(rechazadas),
            )
        )
    return insertadas, desactivadas, rechazadas
