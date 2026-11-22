"""Modelos del dominio. Importarlos aquí registra todas las tablas en Base.metadata (Alembic)."""
from .catalogo import Carta, Expansion
from .coleccion import ColeccionItem
from .precios import EjecucionETL, HistoricoPrecio, Variante
from .usuarios import Sesion, Usuario

__all__ = [
    "Carta", "ColeccionItem", "EjecucionETL", "Expansion", "HistoricoPrecio", "Sesion",
    "Usuario", "Variante",
]
