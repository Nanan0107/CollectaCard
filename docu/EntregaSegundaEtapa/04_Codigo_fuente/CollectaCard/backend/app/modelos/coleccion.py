"""COLECCION_ITEMS: una fila por carta poseída en una variante (RF-15..RF-17)."""
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from .precios import TIPO_VARIANTE, Variante

TIMESTAMPTZ = TIMESTAMP(timezone=True)


class ColeccionItem(Base):
    __tablename__ = "coleccion_items"

    id_usuario: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), primary_key=True
    )
    id_carta: Mapped[str] = mapped_column(
        String(40), ForeignKey("cartas.id_carta", ondelete="RESTRICT"), primary_key=True, index=True
    )
    variante: Mapped[Variante] = mapped_column(TIPO_VARIANTE, primary_key=True)
    cantidad: Mapped[int] = mapped_column(Integer)
    agregado_en: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(
        TIMESTAMPTZ, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint("cantidad BETWEEN 1 AND 999", name="cantidad_rango"),
    )
