"""Interfaz FuenteDePrecios (RNF-16): aísla al ETL del proveedor externo.

Los adaptadores traducen el formato del proveedor a estas estructuras neutras. Los valores de
precio llegan crudos (como los entrega la fuente); validarlos y convertirlos es tarea de etl.validacion.
"""
from dataclasses import dataclass, field
from typing import Any, Protocol


class ErrorFuente(Exception):
    """La fuente no respondió correctamente después de los reintentos."""


class RecursoNoEncontrado(ErrorFuente):
    """La fuente respondió 404 para el recurso pedido (no se reintenta)."""


@dataclass
class ExpansionFuente:
    id: str
    nombre: str
    serie: str
    total_impreso: int | None
    fecha_lanzamiento: str | None  # AAAA-MM-DD
    ids_cartas: list[str] = field(default_factory=list)


@dataclass
class PrecioFuente:
    variante: str  # clave ya traducida al enum Variante (normal, holofoil, ...)
    mercado: Any
    bajo: Any = None
    alto: Any = None


@dataclass
class CartaFuente:
    id: str | None
    id_expansion: str | None
    numero: str | None
    nombre: str | None
    supertipo: str | None
    subtipos: list[str]
    rareza: str | None
    url_imagen_peq: str | None
    url_imagen_gde: str | None
    fecha_precio: str | None  # fecha en que la fuente actualizó el precio (texto ISO)
    precios: list[PrecioFuente]
    variantes_desconocidas: list[str] = field(default_factory=list)
    tipos: list[str] = field(default_factory=list)  # tipos de energía (Fire, Water...)


class FuenteDePrecios(Protocol):
    # Origen del precio que se guarda en HISTORICO_PRECIOS.fuente (p. ej. 'tcgplayer').
    origen_precio: str

    def obtener_expansion(self, id_expansion: str) -> ExpansionFuente: ...

    def obtener_carta(self, id_carta: str) -> CartaFuente: ...
