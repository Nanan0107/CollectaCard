"""Rutas /api/cartas: catálogo (CAT), precios (PRE) y tendencia (AGT)."""
from flask import Blueprint, jsonify, request

from app.esquemas import BusquedaSchema, RangoSchema
from app.servicios import catalogo, precios

from . import bd

bp = Blueprint("cartas", __name__)


@bp.get("")
def buscar():
    """GET /api/cartas?q=&expansion=&rareza=&tipo=&orden=&pagina= (RF-01, RF-02, RF-04)."""
    return jsonify(catalogo.buscar(bd(), **BusquedaSchema().load(request.args)))


@bp.get("/filtros")
def filtros():
    """GET /api/cartas/filtros: opciones de expansión, rareza y tipo presentes en el catálogo (RF-04)."""
    return jsonify(catalogo.filtros(bd()))


@bp.get("/<carta_id>")
def detalle(carta_id: str):
    """GET /api/cartas/{id} (RF-05, RF-06): datos de la carta y último precio de cada variante."""
    return jsonify(catalogo.detalle(bd(), carta_id))


@bp.get("/<carta_id>/precios")
def historial(carta_id: str):
    """GET /api/cartas/{id}/precios?variante=&rango=7|30|90|todo (RF-07, RF-13)."""
    return jsonify(precios.historial(bd(), carta_id, **RangoSchema().load(request.args)))


@bp.get("/<carta_id>/tendencia")
def tendencia(carta_id: str):
    """GET /api/cartas/{id}/tendencia?variante=&rango= (RF-14): Agente Analista de Tendencias."""
    return jsonify(precios.tendencia(bd(), carta_id, **RangoSchema().load(request.args)))
