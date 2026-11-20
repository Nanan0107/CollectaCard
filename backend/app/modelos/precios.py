"""HISTORICO_PRECIOS y EJECUCIONES_ETL (DAS §4 y §5)."""
import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger, CHAR, CheckConstraint, Date, Enum, ForeignKey, Identity, Index, Integer, Numeric, String,
    Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import ARRAY, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base

TIMESTAMPTZ = TIMESTAMP(timezone=True)


class Variante(str, enum.Enum):
    """Claves de variante tal como las publica la fuente (objeto tcgplayer.prices)."""

    NORMAL = "normal"
    HOLOFOIL = "holofoil"
    REVERSE_HOLOFOIL = "reverseHolofoil"
    PRIMERA_EDICION_HOLOFOIL = "1stEditionHolofoil"
    PRIMERA_EDICION_NORMAL = "1stEditionNormal"


# Tipo enumerado de PostgreSQL compartido por HISTORICO_PRECIOS y COLECCION_ITEMS.
TIPO_VARIANTE = Enum(
    Variante,
    name="variante",
    values_callable=lambda e: [m.value for m in e],
    validate_strings=True,
)


class EjecucionETL(Base):
    __tablename__ = "ejecuciones_etl"

    id_ejecucion: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    inicio: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())
    fin: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
    estado: Mapped[str] = mapped_column(String(10), server_default=text("'en_curso'"))
    # Lotes que procesa la ejecución, en orden (con TCGdex, un lote = una expansión).
    # Permite reanudar solo si la lista coincide. Nulo = catálogo completo.
    expansiones: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    # Último lote confirmado (índice desde 1); el nombre viene del DAS v1.1, donde el lote era una página.
    ultima_pagina: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    procesadas: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    insertadas: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    omitidas: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    fallidas: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    mensaje_error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("estado IN ('en_curso', 'exitosa', 'fallida')", name="estado_valido"),
        CheckConstraint(
            "ultima_pagina >= 0 AND procesadas >= 0 AND insertadas >= 0 "
            "AND omitidas >= 0 AND fallidas >= 0",
            name="metricas_no_negativas",
        ),
        # Como máximo una ejecución en curso, aunque dos procesos arranquen a la vez (DAS §5, planificación).
        Index("uq_ejecuciones_etl_una_en_curso", "estado", unique=True,
              postgresql_where=text("estado = 'en_curso'")),
    )


class HistoricoPrecio(Base):
    __tablename__ = "historico_precios"

    id_precio: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_carta: Mapped[str] = mapped_column(
        String(40), ForeignKey("cartas.id_carta", ondelete="RESTRICT")
    )
    variante: Mapped[Variante] = mapped_column(TIPO_VARIANTE)
    fuente: Mapped[str] = mapped_column(String(20))
    # Campo market de TCGplayer, USD. Nunca float.
    precio_mercado: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    precio_bajo: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    precio_alto: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    moneda: Mapped[str] = mapped_column(CHAR(3), server_default=text("'USD'"))
    # Campo updatedAt de la fuente.
    fecha_fuente: Mapped[date] = mapped_column(Date)
    capturado_en: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())
    id_ejecucion: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ejecuciones_etl.id_ejecucion", ondelete="RESTRICT")
    )

    __table_args__ = (
        # Hace idempotente la carga del ETL (ON CONFLICT DO NOTHING).
        # También sirve de índice para consultar el historial de una carta por variante y fecha.
        UniqueConstraint("id_carta", "variante", "fuente", "fecha_fuente"),
        CheckConstraint("precio_mercado > 0", name="precio_mercado_positivo"),
        CheckConstraint("moneda = 'USD'", name="moneda_usd"),
    )
