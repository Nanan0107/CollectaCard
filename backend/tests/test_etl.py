"""Orquestador ETL contra la base de pruebas, con una fuente falsa (criterio de aceptación de RF-08)."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.modelos import Carta, EjecucionETL, Expansion, HistoricoPrecio
from app.repositorios import catalogo, precios as repo_precios
from etl.orquestador import PAUSA_SEGUNDA_PASADA, ejecutar
from fuente_falsa import FuenteFalsa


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
    r = ejecutar(fabrica, fuente, ["a"], dormir=lambda s: None)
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


def test_ejecucion_de_hace_80_min_se_cierra_como_abandonada(fabrica):
    with fabrica() as s, s.begin():
        s.add(EjecucionETL(estado="en_curso", inicio=datetime.now(UTC) - timedelta(minutes=80)))
    assert ejecutar(fabrica, FuenteFalsa({"a": ["a-1"]}), ["a"]).estado == "exitosa"
    assert contar(fabrica, EjecucionETL, EjecucionETL.estado == "fallida") == 1


def test_ejecucion_de_hace_60_min_sigue_en_curso_y_bloquea_la_nueva(fabrica):
    with fabrica() as s, s.begin():
        s.add(EjecucionETL(estado="en_curso", inicio=datetime.now(UTC) - timedelta(minutes=60)))
    assert ejecutar(fabrica, FuenteFalsa({"a": ["a-1"]}), ["a"]).estado == "omitida"


# --- Fase 3: segunda pasada y presupuesto de tiempo ---

def test_segunda_pasada_recupera_una_carta_con_503_transitorio(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2", "a-3"]})
    fuente.fallan_una_vez = {"a-2"}
    pausas = []
    r = ejecutar(fabrica, fuente, ["a"], dormir=pausas.append)
    assert r.estado == "exitosa" and r.fallidas == 0 and r.procesadas == 3
    assert contar(fabrica, Carta) == 3 and contar(fabrica, HistoricoPrecio) == 3
    assert pausas == [PAUSA_SEGUNDA_PASADA]


def test_sin_cartas_pendientes_no_hay_pausa(fabrica):
    pausas = []
    ejecutar(fabrica, FuenteFalsa({"a": ["a-1", "a-2"]}), ["a"], dormir=pausas.append)
    assert pausas == []


def test_carta_que_falla_dos_veces_cuenta_una_sola_vez_como_fallida(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2"]})
    fuente.fallan_cartas = {"a-2"}
    r = ejecutar(fabrica, fuente, ["a"], dormir=lambda s: None)
    assert r.estado == "exitosa" and r.fallidas == 1 and contar(fabrica, Carta) == 1
    assert ejecucion(fabrica, r.id_ejecucion).fallidas == 1


def test_tiempo_agotado_falla_sin_confirmar_el_lote_en_curso_y_se_reanuda(fabrica):
    reloj = [0.0]
    fuente = FuenteFalsa({"a": ["a-1"], "b": ["b-1", "b-2"]})
    fuente.al_obtener = lambda id_carta: reloj.__setitem__(0, 100.0) if id_carta == "b-1" else None
    r = ejecutar(fabrica, fuente, ["a", "b"], tiempo_max=50, reloj=lambda: reloj[0])
    assert r.estado == "fallida" and "tiempo agotado" in r.mensaje_error.lower()
    assert contar(fabrica, Carta) == 1  # el lote a quedó confirmado; el b no
    assert ejecucion(fabrica, r.id_ejecucion).ultima_pagina == 1

    fuente.al_obtener = lambda id_carta: None
    r2 = ejecutar(fabrica, fuente, ["a", "b"], tiempo_max=50, reloj=lambda: 0.0)
    assert r2.estado == "exitosa" and r2.lote_inicial == 1 and contar(fabrica, Carta) == 3


# --- Fase 4: carga robusta ---

def test_conflicto_de_numero_con_otro_id_es_carta_fallida_y_el_lote_se_confirma(fabrica):
    with fabrica() as s, s.begin():
        s.add(Expansion(id_expansion="a", nombre="Exp a", serie="Serie"))
        s.flush()
        s.add(Carta(id_carta="a-viejo", id_expansion="a", numero="2", nombre="Vieja", nombre_busqueda="vieja",
                    supertipo="Pokémon"))
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1", "a-2"]}), ["a"])  # a-2 trae el número 2, ya de a-viejo
    assert r.estado == "exitosa" and r.fallidas == 1
    with fabrica() as s:
        assert s.get(Carta, "a-2") is None and s.get(Carta, "a-1") is not None
    assert contar(fabrica, HistoricoPrecio, HistoricoPrecio.id_carta == "a-2") == 0
    assert contar(fabrica, HistoricoPrecio, HistoricoPrecio.id_carta == "a-1") == 1
    assert ejecucion(fabrica, r.id_ejecucion).fallidas == 1


def test_separar_conflictos_detecta_numeros_repetidos_dentro_del_lote(sesion):
    sesion.add(Expansion(id_expansion="a", nombre="Exp a", serie="Serie"))
    sesion.flush()
    cartas = {"a-1": {"numero": "1"}, "a-uno": {"numero": "1"}, "a-2": {"numero": "2"}}
    rechazadas = catalogo.separar_conflictos_de_numero(sesion, "a", cartas)
    assert list(rechazadas) == ["a-uno"] and "a-1" in rechazadas["a-uno"]


def _carta(i: int) -> dict:
    return {"id_carta": f"t-{i}", "id_expansion": "t", "numero": str(i), "nombre": f"Carta {i}",
            "nombre_busqueda": f"carta {i}", "supertipo": "Pokémon", "subtipos": None, "rareza": None,
            "url_imagen_peq": None, "url_imagen_gde": None, "activa": True}


def test_troceo_de_cartas_y_precios_con_mas_de_500_filas(sesion):
    sesion.add(Expansion(id_expansion="t", nombre="T", serie="S"))
    e = EjecucionETL()
    sesion.add(e)
    sesion.flush()
    catalogo.upsert_cartas(sesion, [_carta(i) for i in range(1201)])
    assert sesion.scalar(select(func.count()).select_from(Carta)) == 1201

    base = datetime(2026, 1, 1).date()
    precios = [{"id_carta": "t-0", "variante": "normal", "fuente": "tcgplayer", "precio_mercado": 1.5,
                "precio_bajo": None, "precio_alto": None, "moneda": "USD", "fecha_fuente": base + timedelta(days=d)}
               for d in range(1201)]
    assert repo_precios.insertar_precios(sesion, precios, e.id_ejecucion) == 1201
    assert repo_precios.insertar_precios(sesion, precios, e.id_ejecucion) == 0  # idempotente


def test_actualizada_en_cambia_solo_si_cambian_los_datos(fabrica):
    fuente = FuenteFalsa({"a": ["a-1"]})
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        primera = s.get(Carta, "a-1").actualizada_en
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        assert s.get(Carta, "a-1").actualizada_en == primera  # sin cambios: no se escribe

    fuente.sufijo = " (corregida)"
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        c = s.get(Carta, "a-1")
        assert c.nombre.endswith("(corregida)") and c.actualizada_en > primera


def test_desactivar_ausentes_actualiza_actualizada_en(fabrica):
    fuente = FuenteFalsa({"a": ["a-1", "a-2"]})
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        antes = s.get(Carta, "a-2").actualizada_en
    fuente.expansiones["a"] = ["a-1"]
    ejecutar(fabrica, fuente, ["a"])
    with fabrica() as s:
        assert s.get(Carta, "a-2").actualizada_en > antes


def _cortar_conexion(monkeypatch, cuando):
    """Hace que upsert_cartas falle con OperationalError mientras `cuando(cartas)` sea verdadero y quede cupo."""
    original, llamadas = catalogo.upsert_cartas, []

    def falso(sesion, cartas):
        if cuando(cartas, len(llamadas)):
            llamadas.append(1)
            raise OperationalError("INSERT", {}, Exception("conexión cortada por el servidor"))
        return original(sesion, cartas)

    monkeypatch.setattr(catalogo, "upsert_cartas", falso)
    return llamadas


def test_lote_se_reintenta_una_vez_tras_operational_error(fabrica, monkeypatch):
    cortes = _cortar_conexion(monkeypatch, lambda cartas, n: n < 1)  # solo falla la primera vez
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1", "a-2"]}), ["a"])
    assert r.estado == "exitosa" and len(cortes) == 1
    assert contar(fabrica, Carta) == 2 and contar(fabrica, HistoricoPrecio) == 2


def test_si_el_reintento_tambien_falla_la_ejecucion_es_fallida_y_conserva_lotes_previos(fabrica, monkeypatch):
    cortes = _cortar_conexion(monkeypatch, lambda cartas, n: cartas[0]["id_expansion"] == "b")
    r = ejecutar(fabrica, FuenteFalsa({"a": ["a-1"], "b": ["b-1"]}), ["a", "b"])
    assert r.estado == "fallida" and "OperationalError" in r.mensaje_error and len(cortes) == 2
    assert contar(fabrica, Carta) == 1 and ejecucion(fabrica, r.id_ejecucion).ultima_pagina == 1
