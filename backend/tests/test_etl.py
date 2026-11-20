"""Orquestador ETL contra la base de pruebas, con una fuente falsa (criterio de aceptación de RF-08)."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import sessionmaker

from app.modelos import Carta, EjecucionETL, Expansion, HistoricoPrecio
from etl.fuente import CartaFuente, ErrorFuente, ExpansionFuente, PrecioFuente, RecursoNoEncontrado
from etl.orquestador import ejecutar


@pytest.fixture
def fabrica(motor):
    """Las pruebas del ETL necesitan transacciones reales; se limpia la BD antes y después."""
    def limpiar():
        with motor.begin() as c:
            c.execute(text("TRUNCATE historico_precios, coleccion_items, cartas, expansiones, ejecuciones_etl "
                           "RESTART IDENTITY CASCADE"))
    limpiar()
    yield sessionmaker(bind=motor, expire_on_commit=False)
    limpiar()


class FuenteFalsa:
    origen_precio = "tcgplayer"

    def __init__(self, expansiones: dict[str, list[str]], fecha="2026-11-19T22:00:00Z"):
        self.expansiones = expansiones
        self.fecha = fecha
        self.fallan_expansiones: set[str] = set()
        self.fallan_cartas: set[str] = set()
        self.no_existen: set[str] = set()

    def obtener_expansion(self, id_expansion):
        if id_expansion in self.fallan_expansiones:
            raise ErrorFuente("HTTP 502")
        return ExpansionFuente(id_expansion, f"Exp {id_expansion}", "Serie", 10, "2024-01-01",
                               list(self.expansiones[id_expansion]))

    def obtener_carta(self, id_carta):
        if id_carta in self.no_existen:
            raise RecursoNoEncontrado("404")
        if id_carta in self.fallan_cartas:
            raise ErrorFuente("HTTP 502")
        id_exp, numero = id_carta.split("-")
        return CartaFuente(id_carta, id_exp, numero, f"Carta {id_carta}", "Pokémon", ["Basic"], "Common",
                           None, None, self.fecha,
                           [PrecioFuente("normal", 1.25, 1, 2), PrecioFuente("reverseHolofoil", None)])


def contar(fabrica, modelo, *condiciones):
    with fabrica() as s:
        return s.scalar(select(func.count()).select_from(modelo).where(*condiciones))


def ejecucion(fabrica, id_ejecucion):
    with fabrica() as s:
        return s.get(EjecucionETL, id_ejecucion)


def test_ejecucion_exitosa_carga_catalogo_y_precios(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2"], "b": ["b-1"]})
    r = ejecutar(fabrica, fuente, ["a", "b"])
    assert r.estado == "exitosa"
    assert (r.procesadas, r.insertadas, r.omitidas, r.fallidas) == (3, 3, 3, 0)
    assert contar(fabrica, Expansion) == 2 and contar(fabrica, Carta) == 3
    assert contar(fabrica, HistoricoPrecio) == 3
    e = ejecucion(fabrica, r.id_ejecucion)
    assert (e.estado, e.ultima_pagina, e.procesadas, e.insertadas, e.omitidas) == ("exitosa", 2, 3, 3, 3)
    assert e.fin is not None and e.expansiones == ["a", "b"]


def test_repetir_el_mismo_dia_no_duplica(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2"]})
    ejecutar(fabrica, fuente, ["a"])
    r = ejecutar(fabrica, fuente, ["a"])
    assert r.estado == "exitosa" and r.insertadas == 0
    assert contar(fabrica, HistoricoPrecio) == 2


def test_nueva_fecha_de_la_fuente_agrega_historial(fabrica):
    fuente = FuenteFalsa({"a": ["a-1"]})
    ejecutar(fabrica, fuente, ["a"])
    fuente.fecha = "2026-11-20T22:00:00Z"
    ejecutar(fabrica, fuente, ["a"])
    assert contar(fabrica, HistoricoPrecio, HistoricoPrecio.id_carta == "a-1") == 2


def test_carta_fallida_no_detiene_la_ejecucion(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2", "a-3"]})
    fuente.no_existen = {"a-2"}
    fuente.fallan_cartas = {"a-3"}
    r = ejecutar(fabrica, fuente, ["a"])
    assert r.estado == "exitosa" and r.fallidas == 2 and contar(fabrica, Carta) == 1


def test_fuente_caida_falla_la_ejecucion(fabrica):
    ids = [f"a-{i}" for i in range(1, 8)]
    fuente = FuenteFalsa({"a": ids})
    fuente.fallan_cartas = set(ids)
    r = ejecutar(fabrica, fuente, ["a"])
    assert r.estado == "fallida" and "seguidas" in r.mensaje_error


def test_falla_conserva_lotes_previos_y_se_reanuda(fabrica):
    fuente = FuenteFalsa({"a": ["a-1"], "b": ["b-1"], "c": ["c-1"]})
    fuente.fallan_expansiones = {"b"}
    r1 = ejecutar(fabrica, fuente, ["a", "b", "c"])
    assert r1.estado == "fallida" and "b" in r1.mensaje_error
    e1 = ejecucion(fabrica, r1.id_ejecucion)
    assert e1.ultima_pagina == 1 and e1.fin is not None
    assert contar(fabrica, HistoricoPrecio) == 1  # el lote "a" quedó confirmado

    fuente.fallan_expansiones = set()
    r2 = ejecutar(fabrica, fuente, ["a", "b", "c"])
    assert r2.estado == "exitosa" and r2.lote_inicial == 1
    assert r2.procesadas == 2  # solo b y c
    assert contar(fabrica, HistoricoPrecio) == 3


def test_otra_lista_no_reanuda(fabrica):
    fuente = FuenteFalsa({"a": ["a-1"], "b": ["b-1"]})
    fuente.fallan_expansiones = {"b"}
    ejecutar(fabrica, fuente, ["a", "b"])
    fuente.fallan_expansiones = set()
    assert ejecutar(fabrica, fuente, ["b", "a"]).lote_inicial == 0


def test_no_inicia_si_hay_otra_en_curso(fabrica):
    with fabrica() as s, s.begin():
        s.add(EjecucionETL(estado="en_curso", inicio=datetime.now(UTC)))
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1"]}), ["a"])
    assert r.estado == "omitida" and contar(fabrica, Carta) == 0


def test_cierra_ejecucion_abandonada(fabrica):
    with fabrica() as s, s.begin():
        s.add(EjecucionETL(estado="en_curso", inicio=datetime.now(UTC) - timedelta(hours=3)))
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1"]}), ["a"])
    assert r.estado == "exitosa"
    assert contar(fabrica, EjecucionETL, EjecucionETL.estado == "fallida") == 1


def test_carta_que_sale_de_la_fuente_se_desactiva_y_conserva_historial(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2"]})
    ejecutar(fabrica, fuente, ["a"])
    fuente.expansiones["a"] = ["a-1"]
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        assert s.get(Carta, "a-2").activa is False
        assert s.get(Carta, "a-1").activa is True
    assert contar(fabrica, HistoricoPrecio, HistoricoPrecio.id_carta == "a-2") == 1
