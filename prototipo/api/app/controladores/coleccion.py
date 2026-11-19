"""Rutas /api/coleccion (COL): RF-15, RF-16, RF-17.

Plantilla con almacenamiento en memoria por usuario. TODO: RepositorioColeccion y Decimal.
"""
import itertools

from flask import Blueprint, jsonify, request, session

from . import requiere_sesion
from ..errores import ErrorApi
from ..esquemas import AgregarElementoSchema, CambiarCantidadSchema
from ..servicios import catalogo

bp = Blueprint("coleccion", __name__)

_COLECCIONES: dict[str, list[dict]] = {}
_ids = itertools.count(1)


def _mia() -> list[dict]:
    return _COLECCIONES.setdefault(session["usuario"], [])


def _con_valor(e: dict) -> dict:
    carta = catalogo.detalle(e["carta_id"])
    v = next((v for v in carta["variantes"] if v["nombre"] == e["variante"]), None)
    precio = float(v["precio"]) if v and v["precio"] is not None else None
    return {**e, "nombre": carta["nombre"], "precio": precio, "valor": None if precio is None else round(precio * e["cantidad"], 2)}


@bp.get("")
@requiere_sesion
def listar():
    elementos = [_con_valor(e) for e in _mia()]
    con_precio = [e for e in elementos if e["valor"] is not None]
    return jsonify(
        {
            "elementos": elementos,
            "total": round(sum(e["valor"] for e in con_precio), 2),
            "cartas_sin_precio": sum(e["cantidad"] for e in elementos if e["valor"] is None),
            "moneda": "USD",
        }
    )


@bp.post("")
@requiere_sesion
def agregar():
    datos = AgregarElementoSchema().load(request.get_json(silent=True) or {})
    carta = catalogo.detalle(datos["carta_id"])
    if not carta or not any(v["nombre"] == datos["variante"] for v in carta["variantes"]):
        raise ErrorApi("NO_ENCONTRADA", "La carta o la variante no existen.", 404)
    existente = next((e for e in _mia() if e["carta_id"] == datos["carta_id"] and e["variante"] == datos["variante"]), None)
    if existente:
        if existente["cantidad"] + datos["cantidad"] > 999:
            raise ErrorApi("ENTRADA_INVALIDA", "La cantidad total no puede superar 999.")
        existente["cantidad"] += datos["cantidad"]
        return jsonify(_con_valor(existente))
    nuevo = {"id": next(_ids), **datos}
    _mia().append(nuevo)
    return jsonify(_con_valor(nuevo)), 201


def _buscar(elemento_id: int) -> dict:
    e = next((e for e in _mia() if e["id"] == elemento_id), None)
    if not e:  # 404 también si pertenece a otro usuario (RNF-19)
        raise ErrorApi("NO_ENCONTRADO", "Ese elemento no está en tu colección.", 404)
    return e


@bp.patch("/<int:elemento_id>")
@requiere_sesion
def cambiar_cantidad(elemento_id: int):
    datos = CambiarCantidadSchema().load(request.get_json(silent=True) or {})
    e = _buscar(elemento_id)
    e["cantidad"] = datos["cantidad"]
    return jsonify(_con_valor(e))


@bp.delete("/<int:elemento_id>")
@requiere_sesion
def quitar(elemento_id: int):
    e = _buscar(elemento_id)
    _mia().remove(e)
    return "", 204
