"""Entorno de Alembic: usa los modelos de app.modelos y DATABASE_URL_DIRECTA (o DATABASE_URL si no existe)."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import app.modelos  # noqa: F401  (registra las tablas en Base.metadata)
from app.config import normalizar_url_bd, url_bd_directa
from app.db import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    # Las pruebas pasan su propia URL en config.attributes; si no, la conexión directa
    # (el DDL y los locks de Alembic no deben pasar por PgBouncer en modo transacción).
    url = config.attributes.get("url")
    return normalizar_url_bd(url) if url else url_bd_directa()


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = create_engine(_url(), poolclass=pool.NullPool)
    with motor.connect() as conexion:
        context.configure(connection=conexion, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
