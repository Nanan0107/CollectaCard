"""GET /salud (RNF-07): estado de la API, de la base de datos y fecha de la última actualización de precios."""
from datetime import UTC, datetime

from flask import Blueprint, jsonify

from app.servicios import salud as servicio

from . import bd

bp = Blueprint("salud", __name__)


@bp.get("/salud")
def salud():
    estado = servicio.estado(bd(), datetime.now(UTC))
    return jsonify(estado), (200 if estado["bd"] == "ok" else 503)
