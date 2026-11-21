"""Controladores REST (CTRL): validan la entrada, verifican la sesión y delegan en los servicios.

Reglas (DAS, acoplamiento): los controladores solo llaman servicios; nunca a repositorios ni a SQL.
"""
from functools import wraps

from flask import current_app, g, request

from app.errores import ErrorApi
from app.servicios import autenticacion

METODOS_QUE_MODIFICAN = {"POST", "PUT", "PATCH", "DELETE"}


def bd():
    """Sesión de base de datos de la solicitud actual (se cierra al terminar; ver app/__init__.py)."""
    if "bd" not in g:
        g.bd = current_app.extensions["db_sesiones"]()
    return g.bd


def requiere_sesion(f):
    """Rutas protegidas (RF-12, RF-15–17, RNF-19): sesión vigente y, si la solicitud modifica datos, token CSRF."""

    @wraps(f)
    def envoltura(*args, **kwargs):
        token = request.cookies.get(current_app.config["COOKIE_SESION"])
        registro = autenticacion.sesion_vigente(bd(), token)
        if registro is None:
            raise ErrorApi("SIN_SESION", "Inicia sesión para continuar.", 401)
        if request.method in METODOS_QUE_MODIFICAN and not autenticacion.csrf_valido(registro, request.headers.get("X-CSRF-Token")):
            raise ErrorApi("CSRF_INVALIDO", "La sesión no es válida. Recarga la página e inténtalo de nuevo.", 403)
        g.sesion_usuario = registro
        return f(*args, **kwargs)

    return envoltura
