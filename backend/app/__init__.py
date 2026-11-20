"""Fábrica de la aplicación Flask (API REST, ADR-002)."""
from flask import Flask

from .config import Config, url_bd
from .db import crear_fabrica_sesiones, crear_motor


def create_app(config: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)

    motor = crear_motor(url_bd())
    app.extensions["db_sesiones"] = crear_fabrica_sesiones(motor)

    # Los Blueprints de controladores (CTRL) se registran aquí en los siguientes pasos.
    return app
