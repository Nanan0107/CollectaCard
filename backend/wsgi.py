"""Punto de entrada de la API: `flask --app wsgi run` (desarrollo) o un servidor WSGI en producción."""
from app import create_app

app = create_app()
