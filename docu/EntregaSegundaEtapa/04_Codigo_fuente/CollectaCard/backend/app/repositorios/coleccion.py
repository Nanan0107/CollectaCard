"""Repositorio de la colección (COL: RF-15, RF-16, RF-17). Toda consulta filtra por el usuario (RNF-19)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import ColeccionItem


def listar(sesion: Session, id_usuario: int) -> list[ColeccionItem]:
    return list(sesion.scalars(
        select(ColeccionItem).where(ColeccionItem.id_usuario == id_usuario).order_by(ColeccionItem.agregado_en, ColeccionItem.id_carta)
    ))


def obtener(sesion: Session, id_usuario: int, id_carta: str, variante: str) -> ColeccionItem | None:
    return sesion.get(ColeccionItem, (id_usuario, id_carta, variante))


def crear(sesion: Session, id_usuario: int, id_carta: str, variante: str, cantidad: int) -> ColeccionItem:
    item = ColeccionItem(id_usuario=id_usuario, id_carta=id_carta, variante=variante, cantidad=cantidad)
    sesion.add(item)
    sesion.flush()
    return item


def quitar(sesion: Session, item: ColeccionItem) -> None:
    sesion.delete(item)
    sesion.flush()
