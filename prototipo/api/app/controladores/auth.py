"""Rutas /api/auth (AUT): RF-10, RF-11, RF-12.

Plantilla: usa un usuario de demostración en memoria con hash Argon2id.
TODO: RepositorioUsuarios, bloqueo tras 5 intentos y token CSRF.
"""
from argon2.exceptions import VerifyMismatchError
from flask import Blueprint, jsonify, request, session

from ..errores import ErrorApi
from ..esquemas import LoginSchema, RegistroSchema
from ..servicios.autenticacion import hasher

bp = Blueprint("auth", __name__)

_USUARIOS = {"demo@collectacard.test": {"nombre": "Jafeth", "hash": hasher.hash("demo1234")}}


@bp.post("/login")
def login():
    datos = LoginSchema().load(request.get_json(silent=True) or {})
    correo = datos["correo"].lower()
    usuario = _USUARIOS.get(correo)
    try:
        if not usuario:
            raise VerifyMismatchError
        hasher.verify(usuario["hash"], datos["contrasena"])
    except VerifyMismatchError:
        # Mensaje genérico: no revela si el correo existe. No se registra la contraseña (RNF-09).
        raise ErrorApi("CREDENCIALES", "El correo o la contraseña no son correctos.", 401)
    session.clear()
    session.permanent = True
    session["usuario"] = correo
    return jsonify({"nombre": usuario["nombre"], "correo": correo})


@bp.post("/registro")
def registro():
    datos = RegistroSchema().load(request.get_json(silent=True) or {})
    correo = datos["correo"].lower()
    if correo in _USUARIOS:
        raise ErrorApi("CORREO_REGISTRADO", "Ya existe una cuenta con ese correo.", 409, {"correo": ["Ya registrado."]})
    _USUARIOS[correo] = {"nombre": datos["nombre"].strip(), "hash": hasher.hash(datos["contrasena"])}
    session.clear()
    session.permanent = True
    session["usuario"] = correo
    return jsonify({"nombre": datos["nombre"].strip(), "correo": correo}), 201


@bp.post("/logout")
def logout():
    session.clear()
    return "", 204


@bp.get("/sesion")
def sesion_actual():
    correo = session.get("usuario")
    if not correo:
        raise ErrorApi("SIN_SESION", "No hay una sesión activa.", 401)
    return jsonify({"nombre": _USUARIOS[correo]["nombre"], "correo": correo})
