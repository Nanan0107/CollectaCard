"""USUARIOS y SESIONES (DAS §4, diccionario de datos)."""
from datetime import datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, CHAR, ForeignKey, Identity, Index, SmallInteger, String, Text,
    func, text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base

TIMESTAMPTZ = TIMESTAMP(timezone=True)


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(40))
    correo: Mapped[str] = mapped_column(String(254))
    # Hash Argon2id en formato PHC; nunca la contraseña.
    password_hash: Mapped[str] = mapped_column(Text)
    intentos_fallidos: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
    creado_en: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())

    __table_args__ = (
        CheckConstraint("char_length(nombre) BETWEEN 2 AND 40", name="nombre_longitud"),
        CheckConstraint("intentos_fallidos >= 0", name="intentos_no_negativos"),
        # Correo único sin distinguir mayúsculas.
        Index("uq_usuarios_correo_lower", func.lower(text("correo")), unique=True),
    )


class Sesion(Base):
    __tablename__ = "sesiones"

    id_sesion: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_usuario: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), index=True
    )
    # SHA-256 en hexadecimal; el valor original solo vive en la cookie.
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(CHAR(64))
    creada_en: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())
    ultimo_uso: Mapped[datetime] = mapped_column(TIMESTAMPTZ, server_default=func.now())
    revocada_en: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
