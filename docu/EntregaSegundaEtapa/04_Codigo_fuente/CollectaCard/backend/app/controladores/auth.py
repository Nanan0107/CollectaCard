"""Rutas /api/auth (AUT): RF-10, RF-11, RF-12."""
from flask import Blueprint, current_app, g, jsonify, request

from app.esquemas import LoginSchema, RegistroSchema
from app.servicios import autenticacion

from . import bd, requiere_sesion

bp = Blueprint("auth", __name__)


def _con_cookie(respuesta, nueva: autenticacion.SesionNueva):
    respuesta.set_cookie(
        current_app.config["COOKIE_SESION"], nueva.token,
        httponly=True, samesite="Lax", secure=current_app.config["COOKIE_SEGURA"], path="/",
    )
    return respuesta


@bp.post("/registro")
def registro():
    datos = RegistroSchema().load(request.get_json(silent=True) or {})
    nueva = autenticacion.registrar(bd(), datos["nombre"], datos["correo"], datos["contrasena"])
    cuerpo = {"usuario": autenticacion.usuario_json(nueva.usuario), "csrf": nueva.csrf}
    return _con_cookie(jsonify(cuerpo), nueva), 201


@bp.post("/login")
def login():
    datos = LoginSchema().load(request.get_json(silent=True) or {})
    nueva = autenticacion.iniciar_sesion(bd(), datos["correo"], datos["contrasena"])
    return _con_cookie(jsonify({"usuario": autenticacion.usuario_json(nueva.usuario), "csrf": nueva.csrf}), nueva)


@bp.get("/sesion")
@requiere_sesion
def sesion_actual():
    """Devuelve el usuario de la sesión y un token CSRF nuevo (el frontend lo pierde al recargar)."""
    usuario = autenticacion.usuario_de(bd(), g.sesion_usuario)
    csrf = autenticacion.renovar_csrf(bd(), g.sesion_usuario)
    return jsonify({"usuario": autenticacion.usuario_json(usuario), "csrf": csrf})


@bp.post("/logout")
@requiere_sesion
def logout():
    autenticacion.cerrar_sesion(bd(), g.sesion_usuario)
    respuesta = current_app.response_class(status=204)
    respuesta.delete_cookie(current_app.config["COOKIE_SESION"], path="/")
    return respuesta
