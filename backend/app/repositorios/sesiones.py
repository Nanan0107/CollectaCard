"""Repositorio de sesiones del lado del servidor (AUT: RF-10, RF-12, RNF-19).

Solo se guardan los hash SHA-256 del identificador de sesión y del token CSRF.
"""
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modelos import Sesion


def crear(sesion: Session, id_usuario: int, token_hash: str, csrf_hash: str, ahora: datetime) -> Sesion:
    registro = Sesion(id_usuario=id_usuario, token_hash=token_hash, csrf_hash=csrf_hash, creada_en=ahora, ultimo_uso=ahora)
    sesion.add(registro)
    sesion.flush()
    return registro


def vigente_por_token(sesion: Session, token_hash: str) -> Sesion | None:
    return sesion.scalar(select(Sesion).where(Sesion.token_hash == token_hash, Sesion.revocada_en.is_(None)))


def revocar(sesion: Session, registro: Sesion, ahora: datetime) -> None:
    registro.revocada_en = ahora


def revocar_todas(sesion: Session, id_usuario: int, ahora: datetime) -> None:
    sesion.execute(update(Sesion).where(Sesion.id_usuario == id_usuario, Sesion.revocada_en.is_(None)).values(revocada_en=ahora))
