"""Autenticación y Sesiones (AUT): RF-10, RF-11, RF-12, RNF-19.

- Contraseñas: solo el hash Argon2id (m=19 MiB, t=2, p=1; DAS, diccionario de USUARIOS).
- Sesión del lado del servidor: la cookie lleva un identificador aleatorio; la base guarda su SHA-256.
- CSRF: token aleatorio por sesión que el frontend envía en la cabecera X-CSRF-Token; se guarda su SHA-256.
- Bloqueo: 5 intentos fallidos consecutivos bloquean la cuenta 15 minutos.
- Expiración: 30 minutos sin actividad.
"""
import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errores import ErrorApi
from app.modelos import Sesion, Usuario
from app.repositorios import sesiones as repo_sesiones
from app.repositorios import usuarios as repo_usuarios

log = logging.getLogger(__name__)

hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
_HASH_FICTICIO = hasher.hash("contrasena-que-no-existe-1")  # iguala el tiempo de respuesta si el correo no existe

MAX_INTENTOS = 5
BLOQUEO = timedelta(minutes=15)
INACTIVIDAD = timedelta(minutes=30)

MENSAJE_CREDENCIALES = "Correo o contraseña incorrectos."
MENSAJE_BLOQUEO = "Demasiados intentos. Intenta de nuevo en 15 minutos."


def _ahora() -> datetime:
    return datetime.now(UTC)


def _sha256(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


@dataclass
class SesionNueva:
    token: str  # va en la cookie HttpOnly
    csrf: str   # va en el cuerpo JSON y luego en la cabecera X-CSRF-Token
    usuario: Usuario


def usuario_json(usuario: Usuario) -> dict:
    return {"nombre": usuario.nombre, "correo": usuario.correo}


def _abrir_sesion(sesion: Session, usuario: Usuario) -> SesionNueva:
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    repo_sesiones.crear(sesion, usuario.id_usuario, _sha256(token), _sha256(csrf), _ahora())
    return SesionNueva(token, csrf, usuario)


def registrar(sesion: Session, nombre: str, correo: str, contrasena: str) -> SesionNueva:
    """RF-11: crea la cuenta (solo el hash) e inicia sesión."""
    correo = correo.strip()
    if repo_usuarios.por_correo(sesion, correo):
        raise ErrorApi("CORREO_REGISTRADO", "Este correo ya está registrado.", 409, {"correo": ["Este correo ya está registrado."]})
    try:
        usuario = repo_usuarios.crear(sesion, nombre.strip(), correo, hasher.hash(contrasena))
    except IntegrityError:  # registro simultáneo con el mismo correo
        sesion.rollback()
        raise ErrorApi("CORREO_REGISTRADO", "Este correo ya está registrado.", 409, {"correo": ["Este correo ya está registrado."]})
    nueva = _abrir_sesion(sesion, usuario)
    sesion.commit()
    log.info("Cuenta creada (usuario %s)", usuario.id_usuario)
    return nueva


def iniciar_sesion(sesion: Session, correo: str, contrasena: str) -> SesionNueva:
    """RF-10. El mensaje de error no revela si el correo existe; la contraseña nunca se registra."""
    ahora = _ahora()
    usuario = repo_usuarios.por_correo(sesion, correo)
    if usuario is None:
        try:
            hasher.verify(_HASH_FICTICIO, contrasena)
        except VerifyMismatchError:
            pass
        log.info("Inicio de sesión fallido (correo no registrado)")
        raise ErrorApi("CREDENCIALES", MENSAJE_CREDENCIALES, 401)

    if usuario.bloqueado_hasta and usuario.bloqueado_hasta > ahora:
        log.warning("Inicio de sesión rechazado: cuenta bloqueada (usuario %s)", usuario.id_usuario)
        raise ErrorApi("CUENTA_BLOQUEADA", MENSAJE_BLOQUEO, 429)

    try:
        hasher.verify(usuario.password_hash, contrasena)
    except (VerifyMismatchError, InvalidHashError):
        bloqueada = repo_usuarios.registrar_fallo(usuario, ahora, MAX_INTENTOS, BLOQUEO)
        sesion.commit()
        log.warning("Inicio de sesión fallido (usuario %s)%s", usuario.id_usuario, "; cuenta bloqueada" if bloqueada else "")
        if bloqueada:
            raise ErrorApi("CUENTA_BLOQUEADA", MENSAJE_BLOQUEO, 429)
        raise ErrorApi("CREDENCIALES", MENSAJE_CREDENCIALES, 401)

    repo_usuarios.registrar_exito(usuario)
    if hasher.check_needs_rehash(usuario.password_hash):
        usuario.password_hash = hasher.hash(contrasena)
    nueva = _abrir_sesion(sesion, usuario)
    sesion.commit()
    log.info("Inicio de sesión (usuario %s)", usuario.id_usuario)
    return nueva


def sesion_vigente(sesion: Session, token: str | None) -> Sesion | None:
    """Sesión válida para el token de la cookie, o None. Renueva la marca de actividad (RF-12)."""
    if not token:
        return None
    registro = repo_sesiones.vigente_por_token(sesion, _sha256(token))
    if registro is None:
        return None
    ahora = _ahora()
    if ahora - registro.ultimo_uso > INACTIVIDAD:
        repo_sesiones.revocar(sesion, registro, ahora)
        sesion.commit()
        return None
    registro.ultimo_uso = ahora
    sesion.commit()
    return registro


def csrf_valido(registro: Sesion, csrf: str | None) -> bool:
    return bool(csrf) and hmac.compare_digest(registro.csrf_hash, _sha256(csrf))


def renovar_csrf(sesion: Session, registro: Sesion) -> str:
    """Entrega un token CSRF nuevo (p. ej. al recargar la página, cuando el frontend perdió el anterior)."""
    csrf = secrets.token_urlsafe(32)
    registro.csrf_hash = _sha256(csrf)
    sesion.commit()
    return csrf


def cerrar_sesion(sesion: Session, registro: Sesion) -> None:
    """RF-12: revoca la sesión en el servidor."""
    repo_sesiones.revocar(sesion, registro, _ahora())
    sesion.commit()
    log.info("Cierre de sesión (usuario %s)", registro.id_usuario)


def usuario_de(sesion: Session, registro: Sesion) -> Usuario:
    return repo_usuarios.por_id(sesion, registro.id_usuario)
