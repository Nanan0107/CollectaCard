from datetime import datetime, timezone

from flask import Blueprint, jsonify

bp = Blueprint("salud", __name__)


@bp.get("/salud")
def salud():
    # TODO: incluir el estado de la base de datos y la fecha de la última ejecución del ETL.
    return jsonify({"estado": "ok", "hora": datetime.now(timezone.utc).isoformat()})
