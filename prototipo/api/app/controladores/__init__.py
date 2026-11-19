"""Controladores REST (CTRL): validan la entrada, verifican la sesión y delegan en los servicios."""
from functools import wraps

from flask import session

from ..errores import ErrorApi


def requiere_sesion(f):
    """Rutas protegidas (RF-12, RF-15–17, RNF-19)."""

    @wraps(f)
    def envoltura(*args, **kwargs):
        if "usuario" not in session:
            raise ErrorApi("SIN_SESION", "Inicia sesión para continuar.", 401)
        return f(*args, **kwargs)

    return envoltura
