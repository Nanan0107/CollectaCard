"""Rutas /api/cartas (CAT, PRE, AGT)."""
from flask import Blueprint, jsonify, request

from ..errores import ErrorApi, no_implementado
from ..esquemas import BusquedaSchema, HistorialSchema
from ..servicios import catalogo, precios

bp = Blueprint("cartas", __name__)


@bp.get("")
def buscar():
    """GET /api/cartas?q=&expansion=&rareza=&tipo=&orden=&pagina= (RF-01, RF-02, RF-04)."""
    params = BusquedaSchema().load(request.args)
    return jsonify(catalogo.buscar(**params))


@bp.get("/<carta_id>")
def detalle(carta_id: str):
    """GET /api/cartas/{id} (RF-05, RF-06)."""
    carta = catalogo.detalle(carta_id)
    if not carta:
        raise ErrorApi("NO_ENCONTRADA", "No encontramos esa carta.", 404)
    return jsonify(carta)


@bp.get("/<carta_id>/precios")
def historial(carta_id: str):
    """GET /api/cartas/{id}/precios?variante=&rango=7|30|90|todo (RF-07, RF-13)."""
    params = HistorialSchema().load(request.args)
    carta = catalogo.detalle(carta_id)
    if not carta:
        raise ErrorApi("NO_ENCONTRADA", "No encontramos esa carta.", 404)
    datos = precios.historial(carta, params["variante"], params["rango"])
    if datos is None:
        raise ErrorApi("VARIANTE_INVALIDA", "Esa variante no existe para esta carta.", 404)
    return jsonify(datos)


@bp.get("/<carta_id>/tendencia")
def tendencia(carta_id: str):
    """GET /api/cartas/{id}/tendencia?variante=&rango= (RF-14). Ver servicios/tendencia.py."""
    return no_implementado("Tendencia del Agente Analista")
