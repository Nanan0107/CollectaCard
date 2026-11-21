"""Fábrica de la aplicación Flask (API REST, ADR-001 y ADR-002)."""
import logging

from flask import Flask, g

from .config import Config, url_bd
from .db import crear_fabrica_sesiones, crear_motor
from .errores import registrar_manejadores


def create_app(config: type = Config, fabrica_sesiones=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app.extensions["db_sesiones"] = fabrica_sesiones or crear_fabrica_sesiones(crear_motor(url_bd()))

    @app.teardown_appcontext
    def _cerrar_bd(_error):
        sesion = g.pop("bd", None)
        if sesion is not None:
            sesion.rollback()  # descarta lo que un servicio no confirmó
            sesion.close()

    @app.after_request
    def _cabeceras(respuesta):
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Referrer-Policy"] = "same-origin"
        if respuesta.mimetype == "application/json":
            respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    from .controladores import auth, cartas, coleccion, salud

    app.register_blueprint(salud.bp)
    app.register_blueprint(cartas.bp, url_prefix="/api/cartas")
    app.register_blueprint(auth.bp, url_prefix="/api/auth")
    app.register_blueprint(coleccion.bp, url_prefix="/api/coleccion")
    registrar_manejadores(app)
    return app
