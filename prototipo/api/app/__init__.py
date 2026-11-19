"""Fábrica de la aplicación Flask de CollectaCard (monolito modular, ADR-001/ADR-002)."""
import logging

from flask import Flask

from .config import Config
from .errores import registrar_manejadores


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.sort_keys = False
    app.json.ensure_ascii = False

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    from .controladores.salud import bp as salud_bp
    from .controladores.cartas import bp as cartas_bp
    from .controladores.auth import bp as auth_bp
    from .controladores.coleccion import bp as coleccion_bp

    app.register_blueprint(salud_bp)
    app.register_blueprint(cartas_bp, url_prefix="/api/cartas")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(coleccion_bp, url_prefix="/api/coleccion")

    registrar_manejadores(app)

    @app.after_request
    def _cabeceras(resp):
        # CORS mínimo para el front en desarrollo; en producción, mismo dominio.
        resp.headers["Access-Control-Allow-Origin"] = app.config["CORS_ORIGEN"]
        resp.headers["Access-Control-Allow-Credentials"] = "true"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    return app
