"""PU-12: Agente Analista de Tendencias con series fijas calculadas a mano (DAS §6)."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.agente.analista import LEYENDA, analizar

HOY = date(2026, 11, 20)


def serie(*precios, fin=HOY):
    """Un precio por día, terminando en `fin`."""
    n = len(precios)
    return [(fin - timedelta(days=n - 1 - i), Decimal(str(p))) for i, p in enumerate(precios)]


def test_al_alza_con_valores_calculados_a_mano():
    # Medianas: ini = med(10, 10, 10) = 10; fin = med(12, 12, 12) = 12; V = +20 %.
    # Media = 110 / 10 = 11; suma de cuadrados = 6,5; s = sqrt(6,5 / 9) = 0,8498; CV = 7,7 %.
    r = analizar(serie(10, 10, 10, 10.5, 11, 11, 11.5, 12, 12, 12), HOY)
    assert r["estado"] == "suficiente"
    assert r["clasificacion"] == "al_alza"
    assert (r["variacion_pct"], r["precio_inicial"], r["precio_final"]) == (20.0, 10.0, 12.0)
    assert r["minimo"] == {"precio": 10.0, "fecha": "2026-11-11"}
    assert r["maximo"] == {"precio": 12.0, "fecha": "2026-11-18"}
    assert r["volatilidad_pct"] == 7.7
    assert (r["n_registros"], r["n_atipicos"], r["desde"], r["hasta"]) == (10, 0, "2026-11-11", "2026-11-20")


def test_a_la_baja():
    # ini = med(20, 20, 19) = 20; fin = med(17, 16, 16) = 16; V = -20 %.
    r = analizar(serie(20, 20, 19, 18, 17, 16, 16), HOY)
    assert (r["clasificacion"], r["variacion_pct"]) == ("a_la_baja", -20.0)


def test_umbral_de_5_por_ciento():
    # ini = 100, fin = 105: V = +5 % exacto -> al alza; 104,99 -> estable.
    assert analizar(serie(100, 100, 100, 105, 105, 105), HOY)["clasificacion"] == "al_alza"
    assert analizar(serie(100, 100, 100, 104.99, 104.99, 104.99), HOY)["clasificacion"] == "estable"


def test_precios_constantes_son_estables_con_cv_cero():
    r = analizar(serie(*[5] * 8), HOY)
    assert (r["clasificacion"], r["variacion_pct"], r["volatilidad_pct"]) == ("estable", 0.0, 0.0)


def test_cuatro_registros_son_insuficientes():
    r = analizar(serie(1, 2, 3, 4), HOY)
    assert r["estado"] == "insuficiente" and r["motivo"] == "pocos_registros"
    assert r["mensaje"] == "No hay suficientes datos para calcular la tendencia (se necesitan 5 registros; hay 4)."


def test_cinco_registros_alcanzan():
    assert analizar(serie(1, 1, 1, 1, 1), HOY)["estado"] == "suficiente"


def test_ultimo_registro_de_hace_8_dias_esta_desactualizado():
    r = analizar(serie(1, 1, 1, 1, 1, fin=HOY - timedelta(days=8)), HOY)
    assert (r["estado"], r["motivo"], r["antiguedad_dias"]) == ("insuficiente", "desactualizado", 8)
    assert analizar(serie(1, 1, 1, 1, 1, fin=HOY - timedelta(days=7)), HOY)["estado"] == "suficiente"


def test_excluye_atipicos_con_iqr_por_3():
    # Q1 = Q3 = 10 -> IQR = 0: el 100 queda fuera de [10, 10] y se excluye.
    r = analizar(serie(10, 10, 10, 100, 10, 10, 10), HOY)
    assert (r["n_atipicos"], r["n_usados"], r["clasificacion"], r["maximo"]["precio"]) == (1, 6, "estable", 10.0)


def test_si_tras_excluir_atipicos_quedan_menos_de_5_es_insuficiente():
    r = analizar(serie(10, 10, 10, 10, 500), HOY)
    assert r["estado"] == "insuficiente" and r["n_atipicos"] == 1


def test_la_salida_no_recomienda_comprar_ni_vender():
    r = analizar(serie(10, 10, 10, 10.5, 11, 11, 11.5, 12, 12, 12), HOY)
    assert r["leyenda"] == LEYENDA
    texto = str(r).lower()
    for prohibida in ("comprar ahora", "vender ahora", "buen momento", "recomendamos"):
        assert prohibida not in texto


@pytest.mark.parametrize("desordenada", [True])
def test_ordena_por_fecha(desordenada):
    s = serie(10, 10, 10, 12, 12, 12)
    assert analizar(list(reversed(s)), HOY)["clasificacion"] == "al_alza"
