"""Repositorio de usuarios (AUT: RF-10, RF-11)."""
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelos import Usuario


def por_correo(sesion: Session, correo: str) -> Usuario | None:
    """Búsqueda sin distinguir mayúsculas (usa el índice único sobre lower(correo))."""
    return sesion.scalar(select(Usuario).where(func.lower(Usuario.correo) == correo.strip().lower()))


def por_id(sesion: Session, id_usuario: int) -> Usuario | None:
    return sesion.get(Usuario, id_usuario)


def crear(sesion: Session, nombre: str, correo: str, password_hash: str) -> Usuario:
    usuario = Usuario(nombre=nombre, correo=correo, password_hash=password_hash)
    sesion.add(usuario)
    sesion.flush()
    return usuario


def registrar_fallo(usuario: Usuario, ahora: datetime, maximo: int, bloqueo) -> bool:
    """Suma un intento fallido; al llegar al máximo bloquea la cuenta y reinicia el contador. True si quedó bloqueada."""
    usuario.intentos_fallidos += 1
    if usuario.intentos_fallidos >= maximo:
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = ahora + bloqueo
        return True
    return False


def registrar_exito(usuario: Usuario) -> None:
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
