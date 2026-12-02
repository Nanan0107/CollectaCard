#!/bin/sh
# Arranque de la API en Docker: esquema, datos semilla, cuenta demo y servidor WSGI.
set -e
echo "Aplicando migraciones..."
alembic upgrade head
echo "Cargando datos semilla (solo si la base está vacía)..."
python -m scripts.semilla importar
echo "Preparando la cuenta de demostración..."
python -m scripts.crear_usuario_demo
echo "Iniciando la API en el puerto 5000..."
# --timeout 60: el asistente puede encadenar varias llamadas a Gemini (máximo ~40 s, ver app/agente/asistente.py).
exec gunicorn --workers 3 --timeout 60 --bind 0.0.0.0:5000 --access-logfile - wsgi:app
