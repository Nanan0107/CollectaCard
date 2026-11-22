"""Siembra de historial sintético (Fase 7): protecciones, determinismo, idempotencia y --borrar."""
import random
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.modelos import EjecucionETL, HistoricoPrecio
from etl.orquestador import ejecutar
from scripts.sembrar_historial_demo import MARCA, ErrorDemo, borrar, generar_serie, main, sembrar, url_demo
from fuente_falsa import FuenteFalsa

PRODUCCION = "postgresql://u:p@ep-prod-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require"
DEMO = "postgresql://u:p@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require"


# --- Protecciones (sin base de datos) ---

def test_rechaza_si_falta_demo_database_url():
    with pytest.raises(ErrorDemo, match="DEMO_DATABASE_URL"):
        url_demo({"DATABASE_URL": PRODUCCION})


def test_rechaza_la_url_de_produccion():
    with pytest.raises(ErrorDemo, match="DATABASE_URL"):
        url_demo({"DEMO_DATABASE_URL": PRODUCCION, "DATABASE_URL": PRODUCCION})


def test_rechaza_la_misma_base_aunque_cambie_pooler_por_directa():
    directa = PRODUCCION.replace("-pooler", "")
    with pytest.raises(ErrorDemo):
        url_demo({"DEMO_DATABASE_URL": directa, "DATABASE_URL": PRODUCCION})
    with pytest.raises(ErrorDemo, match="DATABASE_URL_DIRECTA"):
        url_demo({"DEMO_DATABASE_URL": PRODUCCION, "DATABASE_URL_DIRECTA": directa})


def test_acepta_una_rama_distinta():
    assert url_demo({"DEMO_DATABASE_URL": DEMO, "DATABASE_URL": PRODUCCION}).startswith("postgresql+psycopg://")


def test_main_sale_con_codigo_1_si_se_pasa_la_url_de_produccion():
    entorno = {"DEMO_DATABASE_URL": PRODUCCION, "DATABASE_URL": PRODUCCION}
    assert main([], entorno) == 1
    assert main(["--borrar"], entorno) == 1


# --- Generación de series (sin base de datos) ---

def serie(patron, dias=30, semilla="s", ancla=Decimal("10.00")):
    return generar_serie(random.Random(semilla), ancla, dias, patron)


def test_serie_es_determinista_y_positiva():
    assert serie("aleatoria", 90) == serie("aleatoria", 90)
    assert serie("aleatoria", 90, semilla="otra") != serie("aleatoria", 90)
    assert len(serie("aleatoria", 90)) == 90 and all(p >= Decimal("0.01") for p in serie("aleatoria", 90))


def test_patron_al_alza_el_pasado_era_mas_barato():
    s = serie("alza", 90)  # s[0] = el día más cercano; s[-1] = el más antiguo
    assert sum(s[-10:]) < sum(s[:10])


def test_patron_a_la_baja_el_pasado_era_mas_caro():
    s = serie("baja", 90)
    assert sum(s[-10:]) > sum(s[:10])


def test_patron_estable_se_mantiene_cerca_del_ancla():
    assert all(Decimal("8.00") <= p <= Decimal("12.50") for p in serie("estable"))


def test_patron_atipico_tiene_un_unico_pico():
    s = serie("atipico")
    assert s[14] > Decimal("30.00")  # 4 veces el ancla en el día 15
    assert sorted(s)[-2] < Decimal("15.00")


# --- Con base de datos ---

def cargar_reales(fabrica):
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1", "a-2", "a-3", "a-4", "a-5"]}), ["a"], dormir=lambda s: None)
    assert r.estado == "exitosa"
    return r


def contar(fabrica, modelo, *cond):
    with fabrica() as s:
        return s.scalar(select(func.count()).select_from(modelo).where(*cond))


def test_sembrar_crea_ejecucion_marcada_y_precios_anteriores_a_los_reales(fabrica):
    real = cargar_reales(fabrica)
    r = sembrar(fabrica, dias=10, semilla=1, ahora=datetime(2026, 11, 20, tzinfo=UTC))
    assert r["series"] == 5 and r["insertadas"] == 50
    with fabrica() as s:
        e = s.get(EjecucionETL, r["id_ejecucion"])
        assert e.estado == "exitosa" and e.mensaje_error == MARCA
        primera_real = s.scalar(select(func.min(HistoricoPrecio.fecha_fuente))
                                .where(HistoricoPrecio.id_ejecucion == real.id_ejecucion))
        ultima_sintetica = s.scalar(select(func.max(HistoricoPrecio.fecha_fuente))
                                    .where(HistoricoPrecio.id_ejecucion == r["id_ejecucion"]))
        assert ultima_sintetica < primera_real
    assert contar(fabrica, HistoricoPrecio) == 55


def test_sembrar_es_idempotente_y_reutiliza_la_ejecucion(fabrica):
    cargar_reales(fabrica)
    primera = sembrar(fabrica, dias=10)
    segunda = sembrar(fabrica, dias=10)
    assert segunda["insertadas"] == 0 and segunda["id_ejecucion"] == primera["id_ejecucion"]
    assert contar(fabrica, EjecucionETL, EjecucionETL.mensaje_error == MARCA) == 1
    assert contar(fabrica, HistoricoPrecio) == 55


def test_sembrar_sin_precios_reales_se_rechaza(fabrica):
    with pytest.raises(ErrorDemo, match="precios reales"):
        sembrar(fabrica, dias=10)
    assert contar(fabrica, EjecucionETL) == 0


def test_borrar_deja_la_base_como_estaba(fabrica):
    real = cargar_reales(fabrica)
    sembrar(fabrica, dias=10)
    resultado = borrar(fabrica)
    assert resultado == {"precios": 50, "ejecuciones": 1}
    assert contar(fabrica, HistoricoPrecio) == 5 and contar(fabrica, EjecucionETL) == 1
    with fabrica() as s:
        assert s.scalars(select(EjecucionETL.id_ejecucion)).one() == real.id_ejecucion
    assert borrar(fabrica) == {"precios": 0, "ejecuciones": 0}  # repetirlo no falla


def test_sembrar_de_nuevo_tras_borrar_vuelve_a_insertar(fabrica):
    cargar_reales(fabrica)
    sembrar(fabrica, dias=10)
    borrar(fabrica)
    assert sembrar(fabrica, dias=10)["insertadas"] == 50
