"""Configuración por variables de entorno (ADR-002). Los secretos nunca se versionan."""
import os

from dotenv import load_dotenv

load_dotenv()


def normalizar_url_bd(url: str) -> str:
    """Neon entrega 'postgresql://...'; SQLAlchemy necesita el driver psycopg 3 explícito."""
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo):]
    return url


def url_bd() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Falta la variable de entorno DATABASE_URL (ver .env.example).")
    return normalizar_url_bd(url)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
