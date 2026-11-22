"""Configuración de conexión a Neon y espera de arranque en frío (Fase 1)."""
import pytest
from sqlalchemy.exc import OperationalError

from app.config import url_bd, url_bd_directa
from etl.actualizar import esperar_bd

NEON_POOLER = "postgresql://u:p@ep-abc-pooler.us-east-2.aws.neon.tech/neondb"
NEON_DIRECTA = "postgresql://u:p@ep-abc.us-east-2.aws.neon.tech/neondb"


@pytest.fixture(autouse=True)
def sin_variables(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECTA", raising=False)


def test_falta_database_url():
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        url_bd()


def test_neon_exige_sslmode(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", NEON_POOLER)
    with pytest.raises(RuntimeError, match="sslmode=require"):
        url_bd()


def test_neon_con_sslmode_se_normaliza_a_psycopg(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", NEON_POOLER + "?sslmode=require")
    assert url_bd().startswith("postgresql+psycopg://")


def test_base_local_no_exige_ssl(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost:5433/x")
    assert url_bd() == "postgresql+psycopg://u:p@localhost:5433/x"


def test_url_directa_cae_a_database_url_si_no_existe(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost:5433/x")
    assert url_bd_directa() == url_bd()


def test_url_directa_tiene_prioridad_para_alembic(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", NEON_POOLER + "?sslmode=require")
    monkeypatch.setenv("DATABASE_URL_DIRECTA", NEON_DIRECTA + "?sslmode=require")
    assert "-pooler" not in url_bd_directa() and "-pooler" in url_bd()


def test_url_directa_a_neon_tambien_exige_sslmode(monkeypatch):
    monkeypatch.setenv("DATABASE_URL_DIRECTA", NEON_DIRECTA)
    with pytest.raises(RuntimeError, match="DATABASE_URL_DIRECTA"):
        url_bd_directa()


# --- esperar_bd (arranque en frío) ---

class MotorFalso:
    def __init__(self, fallos):
        self.fallos, self.intentos = fallos, 0

    def connect(self):
        self.intentos += 1
        if self.intentos <= self.fallos:
            raise OperationalError("SELECT 1", {}, Exception("conexión rechazada"))
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, *a):
        return None


def test_esperar_bd_conecta_a_la_primera_sin_dormir():
    esperas = []
    assert esperar_bd(MotorFalso(0), dormir=esperas.append) is True and esperas == []


def test_esperar_bd_reintenta_mientras_neon_despierta():
    esperas = []
    assert esperar_bd(MotorFalso(2), dormir=esperas.append) is True
    assert esperas == [2, 4]


def test_esperar_bd_se_rinde_tras_los_reintentos():
    esperas, motor = [], MotorFalso(99)
    assert esperar_bd(motor, dormir=esperas.append) is False
    assert esperas == [2, 4, 8] and motor.intentos == 4
