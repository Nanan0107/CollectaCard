"""Errores con formato uniforme: {"error": {"codigo", "mensaje"}} sin detalles técnicos (RF-09)."""
import logging

from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

log = logging.getLogger(__name__)


class ErrorApi(Exception):
    def __init__(self, codigo: str, mensaje: str, estado: int = 400, campos: dict | None = None):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.estado = estado
        self.campos = campos


def respuesta_error(codigo: str, mensaje: str, estado: int, campos: dict | None = None):
    cuerpo = {"error": {"codigo": codigo, "mensaje": mensaje}}
    if campos:
        cuerpo["error"]["campos"] = campos
    return jsonify(cuerpo), estado


def registrar_manejadores(app):
    @app.errorhandler(ErrorApi)
    def _error_api(e: ErrorApi):
        return respuesta_error(e.codigo, e.mensaje, e.estado, e.campos)

    @app.errorhandler(ValidationError)
    def _validacion(e: ValidationError):
        return respuesta_error("ENTRADA_INVALIDA", "Revisa los campos marcados.", 400, e.messages)

    @app.errorhandler(HTTPException)
    def _http(e: HTTPException):
        codigos = {404: "NO_ENCONTRADO", 405: "METODO_NO_PERMITIDO", 501: "NO_IMPLEMENTADO"}
        return respuesta_error(codigos.get(e.code, "ERROR_HTTP"), e.description or e.name, e.code)

    @app.errorhandler(Exception)
    def _inesperado(e: Exception):
        log.exception("Error inesperado")  # RNF-09: nivel ERROR, sin datos sensibles
        return respuesta_error("ERROR_INTERNO", "No pudimos completar la solicitud. Intenta de nuevo.", 500)


def no_implementado(que: str):
    """Respuesta 501 para las rutas que aún son plantilla."""
    return respuesta_error("NO_IMPLEMENTADO", f"{que}: pendiente de implementar (plantilla).", 501)
