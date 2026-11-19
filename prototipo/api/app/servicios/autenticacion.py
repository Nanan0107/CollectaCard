"""Autenticación y Sesiones (AUT): RF-10, RF-11, RF-12.

TODO (con base de datos):
- Guardar usuarios con hash Argon2id (`argon2.PasswordHasher`), nunca la contraseña.
- Contar intentos fallidos por correo y bloquear 15 minutos tras 5 fallos.
- Sesión del lado del servidor con cookie HttpOnly + token CSRF en cabecera.
"""
from argon2 import PasswordHasher

hasher = PasswordHasher()  # parámetros por defecto de argon2-cffi (Argon2id)


def registrar(nombre: str, correo: str, contrasena: str) -> dict:
    """Plantilla: muestra cómo se calcularía el hash; no persiste nada."""
    _hash = hasher.hash(contrasena)  # noqa: F841 — se guardará en RepositorioUsuarios
    return {"nombre": nombre, "correo": correo}
