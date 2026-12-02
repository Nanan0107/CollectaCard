"""Ruta /api/agente (AGT-IA): RF-18. Requiere sesión: el asistente usa la colección del usuario y una cuota limitada."""
from flask import Blueprint, current_app, g, jsonify, request

from app.esquemas import ChatSchema
from app.servicios import agente

from . import bd, requiere_sesion

bp = Blueprint("agente", __name__)


@bp.post("/chat")
@requiere_sesion
def chat():
    datos = ChatSchema().load(request.get_json(silent=True) or {})
    return jsonify(agente.conversar(bd(), current_app.extensions["agente_cliente"], current_app.config["GEMINI_MODELO"],
                                    g.sesion_usuario.id_usuario, datos["mensaje"].strip(), datos["historial"]))
