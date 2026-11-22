"""Frescura de precios (RNF-17), última ejecución exitosa y reporte, con datos fijos."""
from datetime import UTC, date, datetime

from app.modelos import Carta, EjecucionETL, Expansion, HistoricoPrecio, Variante
from app.repositorios import ejecuciones, precios
from etl.reporte import construir_reporte

AHORA = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)  # el corte de 48 h cae el 18/11/2026


def carta(id_carta, activa=True):
    return Carta(id_carta=id_carta, id_expansion="x", numero=id_carta[-1], nombre=id_carta,
                 nombre_busqueda=id_carta, supertipo="Pokémon", activa=activa)


def precio(id_carta, fecha, id_ejecucion, variante=Variante.NORMAL):
    return HistoricoPrecio(id_carta=id_carta, variante=variante, fuente="tcgplayer", precio_mercado=1,
                           fecha_fuente=fecha, id_ejecucion=id_ejecucion)


def sembrar(sesion):
    sesion.add(Expansion(id_expansion="x", nombre="X", serie="S"))
    ejecucion = EjecucionETL(estado="exitosa", fin=AHORA, procesadas=5, insertadas=5)
    sesion.add(ejecucion)
    sesion.flush()
    sesion.add_all([carta("x-a"), carta("x-b"), carta("x-c"), carta("x-d", activa=False), carta("x-e")])
    sesion.flush()
    e = ejecucion.id_ejecucion
    sesion.add_all([
        precio("x-a", date(2026, 11, 19), e),                       # fresca
        precio("x-b", date(2026, 11, 10), e),                       # vieja
        precio("x-c", date(2026, 11, 1), e),                        # una variante vieja...
        precio("x-c", date(2026, 11, 18), e, Variante.HOLOFOIL),    # ...y otra justo en el límite: fresca
        precio("x-d", date(2026, 11, 19), e),                       # inactiva: no cuenta
    ])                                                              # x-e no tiene precio: no cuenta
    sesion.flush()
    return ejecucion


def test_frescura_cuenta_solo_cartas_activas_con_precio(sesion):
    sembrar(sesion)
    assert precios.frescura(sesion, AHORA) == 66.7  # 2 de 3: x-a y x-c


def test_frescura_sin_precios_es_none(sesion):
    assert precios.frescura(sesion, AHORA) is None


def test_frescura_depende_de_la_hora_actual(sesion):
    sembrar(sesion)
    assert precios.frescura(sesion, datetime(2026, 11, 30, tzinfo=UTC)) == 0.0


def test_ultima_exitosa(sesion):
    assert ejecuciones.ultima_exitosa(sesion) is None
    ejecucion = sembrar(sesion)
    sesion.add(EjecucionETL(estado="fallida", fin=AHORA, mensaje_error="x"))
    sesion.flush()
    assert ejecuciones.ultima_exitosa(sesion).id_ejecucion == ejecucion.id_ejecucion


def test_reporte_incluye_ejecucion_frescura_y_conteos(sesion):
    sembrar(sesion)
    texto, fresca = construir_reporte(sesion, AHORA)
    assert fresca == 66.7
    assert "66.7 %" in texto and "exitosa" in texto
    assert "| Cartas | 5 |" in texto and "| Precios | 5 |" in texto and "| Expansiones | 1 |" in texto
