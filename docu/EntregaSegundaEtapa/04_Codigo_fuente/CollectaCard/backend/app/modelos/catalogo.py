"""EXPANSIONES y CARTAS (DAS §4, diccionario de datos)."""
from datetime import date, datetime

from sqlalchemy import (
    Boolean, Date, DateTime, ForeignKey, Index, SmallInteger, String, Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


class Expansion(Base):
    __tablename__ = "expansiones"

    # Identificador de la fuente (base1, sv3pt5).
    id_expansion: Mapped[str] = mapped_column(String(20), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80))
    serie: Mapped[str] = mapped_column(String(80))
    total_impreso: Mapped[int | None] = mapped_column(SmallInteger)
    fecha_lanzamiento: Mapped[date | None] = mapped_column(Date)


class Carta(Base):
    __tablename__ = "cartas"

    # Identificador de la fuente, <id_expansion>-<numero>.
    id_carta: Mapped[str] = mapped_column(String(40), primary_key=True)
    id_expansion: Mapped[str] = mapped_column(
        String(20), ForeignKey("expansiones.id_expansion", ondelete="RESTRICT")
    )
    # Texto: puede contener letras (TG05, SV107).
    numero: Mapped[str] = mapped_column(String(10))
    nombre: Mapped[str] = mapped_column(String(120))
    # Minúsculas y sin tildes; lo calcula el ETL. Índice trigram para RF-01.
    nombre_busqueda: Mapped[str] = mapped_column(String(120))
    supertipo: Mapped[str] = mapped_column(String(20))
    subtipos: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    # Tipos de energía de un Pokémon en inglés, como los publica la fuente (Fire, Water). Nulo en entrenadores y energías.
    tipos: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    rareza: Mapped[str | None] = mapped_column(String(40))
    url_imagen_peq: Mapped[str | None] = mapped_column(Text)
    url_imagen_gde: Mapped[str | None] = mapped_column(Text)
    activa: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    # Última vez que el ETL cambió algún dato de la carta (no se toca si la fuente no trajo cambios).
    actualizada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("id_expansion", "numero"),
        Index(
            "ix_cartas_nombre_busqueda_trgm",
            "nombre_busqueda",
            postgresql_using="gin",
            postgresql_ops={"nombre_busqueda": "gin_trgm_ops"},
        ),
    )
