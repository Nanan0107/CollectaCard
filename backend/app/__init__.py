"""Fábrica de la aplicación Flask (API REST, ADR-001 y ADR-002)."""
import logging

from flask import Flask, g, request

from .config import Config, url_bd
from .db import crear_fabrica_sesiones, crear_motor
from .errores import ErrorApi, registrar_manejadores


def _cliente_gemini(clave: str):
    """Cliente de Gemini (ADR-007) o None si no hay clave: el resto de la aplicación funciona igual."""
    if not clave:
        return None
    from google import genai
    from google.genai import types
    # 15 s por llamada; un reintento solo ante 503 (modelo saturado). Un 429 (cuota) nunca se reintenta.
    reintento = types.HttpRetryOptions(attempts=2, initial_delay=1, http_status_codes=[503])
    return genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=15_000, retry_options=reintento))


def create_app(config: type = Config, fabrica_sesiones=None, agente_cliente=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app.extensions["db_sesiones"] = fabrica_sesiones or crear_fabrica_sesiones(crear_motor(url_bd()))
    app.extensions["agente_cliente"] = agente_cliente or _cliente_gemini(app.config.get("GEMINI_API_KEY", ""))

    @app.before_request
    def _rechazar_caracter_nulo():
        """RNF-15: PostgreSQL no admite el carácter nulo (U+0000) en texto; se rechaza antes de llegar a la base."""
        cuerpo = request.get_data(cache=True)
        if ("\x00" in request.path
                or any("\x00" in k or "\x00" in v for k, v in request.args.items(multi=True))
                or b"\x00" in cuerpo or b"\\u0000" in cuerpo):
            raise ErrorApi("ENTRADA_INVALIDA", "La solicitud contiene caracteres no permitidos.", 400)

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

    from .controladores import agente, auth, cartas, coleccion, salud

    app.register_blueprint(salud.bp)
    app.register_blueprint(agente.bp, url_prefix="/api/agente")
    app.register_blueprint(cartas.bp, url_prefix="/api/cartas")
    app.register_blueprint(auth.bp, url_prefix="/api/auth")
    app.register_blueprint(coleccion.bp, url_prefix="/api/coleccion")
    registrar_manejadores(app)
    return app
