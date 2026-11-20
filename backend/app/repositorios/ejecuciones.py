"""Repositorio de EJECUCIONES_ETL: registro, concurrencia y reanudación (DAS §5)."""
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modelos import EjecucionETL

# Una ejecución en_curso más antigua que esto se considera abandonada: GitHub mató el job sin que cerrara.
LIMITE_EN_CURSO = timedelta(minutes=70)  # timeout del job (60 min) + margen


def cerrar_abandonadas(sesion: Session, ahora: datetime) -> int:
    resultado = sesion.execute(
        update(EjecucionETL)
        .where(EjecucionETL.estado == "en_curso", EjecucionETL.inicio < ahora - LIMITE_EN_CURSO)
        .values(estado="fallida", fin=ahora, mensaje_error="Ejecución abandonada: el proceso terminó sin cerrarla.")
    )
    return resultado.rowcount or 0


def hay_en_curso(sesion: Session) -> bool:
    return sesion.scalar(select(func.count()).where(EjecucionETL.estado == "en_curso")) > 0


def pagina_para_reanudar(sesion: Session, expansiones: list[str], ahora: datetime) -> int:
    """Último lote confirmado por una ejecución fallida del mismo día (UTC) con la misma lista; 0 si no hay."""
    inicio_dia = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    ultima = sesion.scalars(
        select(EjecucionETL)
        .where(EjecucionETL.inicio >= inicio_dia)
        .order_by(EjecucionETL.inicio.desc(), EjecucionETL.id_ejecucion.desc())
        .limit(1)
    ).first()
    if ultima and ultima.estado == "fallida" and ultima.expansiones == expansiones:
        return ultima.ultima_pagina
    return 0


def crear(sesion: Session, expansiones: list[str], ultima_pagina: int, ahora: datetime) -> EjecucionETL:
    ejecucion = EjecucionETL(inicio=ahora, estado="en_curso", expansiones=expansiones, ultima_pagina=ultima_pagina)
    sesion.add(ejecucion)
    sesion.flush()
    return ejecucion


def ultima_exitosa(sesion: Session) -> EjecucionETL | None:
    """Última ejecución terminada con éxito (para /salud y el reporte)."""
    return sesion.scalars(
        select(EjecucionETL).where(EjecucionETL.estado == "exitosa")
        .order_by(EjecucionETL.fin.desc(), EjecucionETL.id_ejecucion.desc()).limit(1)
    ).first()
