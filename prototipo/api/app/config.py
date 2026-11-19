"""Configuración por variables de entorno (ADR-002). Los secretos nunca se versionan."""
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "solo-para-desarrollo")
    DATABASE_URL = os.environ.get("DATABASE_URL")  # TODO: usar con SQLAlchemy 2
    CORS_ORIGEN = os.environ.get("CORS_ORIGEN", "http://localhost:5173")
    JSON_SORT_KEYS = False

    # Sesión (RF-10, RF-12, RNF-19)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_DEBUG") != "1"
    PERMANENT_SESSION_LIFETIME = 30 * 60  # 30 minutos de inactividad
    MAX_INTENTOS_LOGIN = 5
    MINUTOS_BLOQUEO = 15
