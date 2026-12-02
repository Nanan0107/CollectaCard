"""Configuración por variables de entorno (ADR-002). Los secretos nunca se versionan."""
import os
from urllib.parse import parse_qs, urlsplit

from dotenv import load_dotenv

load_dotenv()


def normalizar_url_bd(url: str) -> str:
    """Neon entrega 'postgresql://...'; SQLAlchemy necesita el driver psycopg 3 explícito."""
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo):]
    return url


def _exigir_ssl_en_neon(url: str, nombre: str) -> None:
    """Neon solo acepta conexiones cifradas: para hosts neon.tech se exige sslmode=require o más estricto."""
    partes = urlsplit(url)
    if (partes.hostname or "").endswith("neon.tech"):
        modo = parse_qs(partes.query).get("sslmode", [""])[0]
        if modo not in ("require", "verify-ca", "verify-full"):
            raise RuntimeError(f"{nombre} apunta a Neon: agregue ?sslmode=require a la cadena de conexión.")


def url_bd() -> str:
    """URL de la API y el ETL; en Neon, la del pooler (host con '-pooler')."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Falta la variable de entorno DATABASE_URL (ver .env.example).")
    _exigir_ssl_en_neon(url, "DATABASE_URL")
    return normalizar_url_bd(url)


def url_bd_directa() -> str:
    """URL para Alembic: conexión directa, sin PgBouncer en modo transacción. Si no existe, se usa DATABASE_URL."""
    url = os.environ.get("DATABASE_URL_DIRECTA")
    if not url:
        return url_bd()
    _exigir_ssl_en_neon(url, "DATABASE_URL_DIRECTA")
    return normalizar_url_bd(url)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    # Cookie de sesión (RNF-19): HttpOnly y SameSite=Lax siempre; Secure salvo en desarrollo local sin HTTPS.
    COOKIE_SESION = "cc_sesion"
    COOKIE_SEGURA = os.environ.get("COOKIE_SEGURA", "1") != "0"
    # Asistente (RF-18, ADR-007): sin clave la API funciona y el chat responde 503 AGENTE_NO_CONFIGURADO.
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    # Versión fija (no el alias "latest") para que el comportamiento evaluado no cambie sin aviso.
    GEMINI_MODELO = os.environ.get("GEMINI_MODELO") or "gemini-3.5-flash-lite"
