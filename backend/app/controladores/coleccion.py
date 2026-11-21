"""Rutas /api/coleccion (COL): RF-15, RF-16, RF-17. Todas requieren sesión (RNF-19)."""
from flask import Blueprint, g, jsonify, request

from app.esquemas import AgregarElementoSchema, CambiarCantidadSchema
from app.servicios import coleccion

from . import bd, requiere_sesion

bp = Blueprint("coleccion", __name__)


@bp.get("")
@requiere_sesion
def listar():
    return jsonify(coleccion.listar(bd(), g.sesion_usuario.id_usuario))


@bp.post("")
@requiere_sesion
def agregar():
    datos = AgregarElementoSchema().load(request.get_json(silent=True) or {})
    resultado = coleccion.agregar(bd(), g.sesion_usuario.id_usuario, datos["cartaId"], datos["variante"], datos["cantidad"])
    return jsonify(resultado), (200 if resultado["yaExistia"] else 201)


@bp.patch("/<carta_id>/<variante>")
@requiere_sesion
def cambiar_cantidad(carta_id: str, variante: str):
    datos = CambiarCantidadSchema().load(request.get_json(silent=True) or {})
    return jsonify(coleccion.cambiar_cantidad(bd(), g.sesion_usuario.id_usuario, carta_id, variante, datos["cantidad"]))


@bp.delete("/<carta_id>/<variante>")
@requiere_sesion
def quitar(carta_id: str, variante: str):
    coleccion.quitar(bd(), g.sesion_usuario.id_usuario, carta_id, variante)
    return "", 204
