"""Errores con formato uniforme {"error": {"codigo", "mensaje", "campos"?}} y sin detalles técnicos (RF-09, E4)."""
import logging

from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

log = logging.getLogger(__name__)


class ErrorApi(Exception):
    def __init__(self, codigo: str, mensaje: str, estado: int = 400, campos: dict | None = None, cabeceras: dict | None = None):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.estado, self.campos = codigo, mensaje, estado, campos
        self.cabeceras = cabeceras or {}  # p. ej. Retry-After en 429


def respuesta_error(codigo: str, mensaje: str, estado: int, campos: dict | None = None):
    cuerpo = {"error": {"codigo": codigo, "mensaje": mensaje}}
    if campos:
        cuerpo["error"]["campos"] = campos
    return jsonify(cuerpo), estado


def registrar_manejadores(app) -> None:
    @app.errorhandler(ErrorApi)
    def _error_api(e: ErrorApi):
        cuerpo, estado = respuesta_error(e.codigo, e.mensaje, e.estado, e.campos)
        return cuerpo, estado, e.cabeceras

    @app.errorhandler(ValidationError)
    def _validacion(e: ValidationError):
        campos = e.messages if isinstance(e.messages, dict) else {"_": e.messages}
        primero = next(iter(campos.values()), ["Revisa los campos marcados."])
        mensaje = primero[0] if isinstance(primero, list) and primero else "Revisa los campos marcados."
        return respuesta_error("ENTRADA_INVALIDA", mensaje, 400, campos)

    @app.errorhandler(HTTPException)
    def _http(e: HTTPException):
        codigos = {404: "NO_ENCONTRADO", 405: "METODO_NO_PERMITIDO", 415: "TIPO_NO_SOPORTADO"}
        mensajes = {404: "El recurso no existe.", 405: "Método no permitido."}
        return respuesta_error(codigos.get(e.code, "ERROR_HTTP"), mensajes.get(e.code, e.name), e.code)

    @app.errorhandler(Exception)
    def _inesperado(e: Exception):
        log.exception("Error inesperado")  # RNF-09: nivel ERROR; la respuesta no incluye detalles técnicos
        return respuesta_error("ERROR_INTERNO", "No pudimos completar la solicitud. Intenta de nuevo.", 500)
