"""Fixtures de base de datos: aplica las migraciones a TEST_DATABASE_URL y aísla cada prueba en una transacción."""
import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.config import normalizar_url_bd
from app.db import crear_motor

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def motor():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL no está definida; se omiten las pruebas de base de datos.")
    url = normalizar_url_bd(url)
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.attributes["url"] = url
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    motor = crear_motor(url)
    yield motor
    motor.dispose()


@pytest.fixture
def sesion(motor):
    """Cada prueba corre en una transacción que se revierte al final."""
    with motor.connect() as conexion:
        transaccion = conexion.begin()
        s = Session(bind=conexion, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        transaccion.rollback()


@pytest.fixture
def fabrica(motor):
    """Pruebas que necesitan transacciones reales (ETL, reporte, siembra): se limpia la BD antes y después."""
    def limpiar():
        with motor.begin() as c:
            c.execute(text("TRUNCATE historico_precios, coleccion_items, cartas, expansiones, ejecuciones_etl "
                           "RESTART IDENTITY CASCADE"))
    limpiar()
    yield sessionmaker(bind=motor, expire_on_commit=False)
    limpiar()
