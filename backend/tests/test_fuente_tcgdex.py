"""Adaptador TCGdex y validación, con respuestas reales guardadas en tests/datos (sin red ni BD)."""
import io
import json
import urllib.error
from decimal import Decimal
from datetime import date
from pathlib import Path

import pytest

from etl.cliente_http import ClienteHTTP
from etl.fuente import CartaFuente, ErrorFuente, PrecioFuente, RecursoNoEncontrado
from etl.fuente_tcgdex import traducir_carta, traducir_expansion
from etl.validacion import CartaInvalida, convertir_precio, normalizar_busqueda, preparar_carta, preparar_expansion

DATOS = Path(__file__).parent / "datos"


def cargar(nombre):
    return json.loads((DATOS / nombre).read_text())


def test_traduce_carta_pokemon_moderna():
    c = traducir_carta(cargar("carta_sv03.5-006.json"))
    assert (c.id, c.id_expansion, c.numero, c.nombre) == ("sv03.5-006", "sv03.5", "006", "Charizard ex")
    assert c.supertipo == "Pokémon"
    assert c.subtipos == ["Stage2", "ex"]
    assert c.tipos == ["Fire"]
    assert c.url_imagen_peq == "https://assets.tcgdex.net/en/sv/sv03.5/006/low.webp"
    assert [p.variante for p in c.precios] == ["holofoil"]
    assert c.fecha_precio.startswith("2026-")


def test_traduce_energia():
    c = traducir_carta(cargar("carta_sv03.5-207.json"))
    assert c.supertipo == "Energy" and c.subtipos == ["Normal"]


def test_variantes_antiguas_se_traducen_al_enum():
    c = traducir_carta(cargar("carta_neo1-9.json"))
    assert {p.variante for p in c.precios} == {"1stEditionHolofoil", "holofoil"}
    assert c.variantes_desconocidas == []


def test_variante_repetida_o_desconocida_se_reporta():
    datos = cargar("carta_base1-4.json")
    datos["pricing"]["tcgplayer"]["unlimited-holofoil"] = {"marketPrice": 1}
    datos["pricing"]["tcgplayer"]["galaxy-foil"] = {"marketPrice": 1}
    c = traducir_carta(datos)
    assert [p.variante for p in c.precios] == ["holofoil"]
    assert sorted(c.variantes_desconocidas) == ["galaxy-foil", "unlimited-holofoil"]


def test_traduce_expansion():
    e = traducir_expansion(cargar("expansion_base1.json"))
    assert (e.id, e.nombre, e.serie, e.total_impreso, e.fecha_lanzamiento) == ("base1", "Base Set", "Base", 102, "1999-01-09")
    assert e.ids_cartas == ["base1-1", "base1-2", "base1-3"]
    assert preparar_expansion(e)["fecha_lanzamiento"] == date(1999, 1, 9)


def test_preparar_carta_real():
    r = preparar_carta(traducir_carta(cargar("carta_base1-4.json")), fuente="tcgplayer")
    assert r.carta["nombre_busqueda"] == "charizard"
    assert r.omitidos == 0
    (p,) = r.precios
    assert p["variante"] == "holofoil" and p["moneda"] == "USD" and p["fuente"] == "tcgplayer"
    assert isinstance(p["precio_mercado"], Decimal)
    assert p["fecha_fuente"].year == 2026


@pytest.mark.parametrize("valor, esperado", [
    (8.21, Decimal("8.21")),
    ("0.125", Decimal("0.12")),   # redondeo bancario
    ("0.135", Decimal("0.14")),
    (100000, Decimal("100000.00")),
    (100000.01, None),
    (0, None), (-3, None), (None, None), ("abc", None), (True, None), (float("nan"), None),
])
def test_convertir_precio(valor, esperado):
    assert convertir_precio(valor) == esperado


def test_normalizar_busqueda():
    assert normalizar_busqueda("  Pokémon  Flabébé ex ") == "pokemon flabebe ex"


def carta_fuente(**cambios):
    datos = dict(id="x-1", id_expansion="x", numero="1", nombre="Pikachu", supertipo="Pokémon", subtipos=[],
                 rareza=None, url_imagen_peq=None, url_imagen_gde=None, fecha_precio="2026-11-19T22:16:19Z",
                 precios=[PrecioFuente("normal", 1.5, 1, 3)])
    datos.update(cambios)
    return CartaFuente(**datos)


def test_precios_invalidos_se_omiten_y_cuentan():
    r = preparar_carta(carta_fuente(precios=[PrecioFuente("normal", None), PrecioFuente("holofoil", 0),
                                             PrecioFuente("reverseHolofoil", 2.5, "x", None)]),
                       fuente="tcgplayer")
    assert r.omitidos == 2
    (p,) = r.precios
    assert p["precio_mercado"] == Decimal("2.50") and p["precio_bajo"] is None


def test_fecha_invalida_omite_todos_los_precios():
    r = preparar_carta(carta_fuente(fecha_precio="ayer"), fuente="tcgplayer")
    assert r.precios == [] and r.omitidos == 1


@pytest.mark.parametrize("cambios", [{"nombre": None}, {"id_expansion": ""}, {"numero": "X" * 11}])
def test_carta_invalida(cambios):
    with pytest.raises(CartaInvalida):
        preparar_carta(carta_fuente(**cambios), fuente="tcgplayer")


# --- Cliente HTTP: reintentos sin red ni esperas reales ---

class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def cliente_con(respuestas):
    esperas = []

    def abrir(solicitud, timeout):
        r = respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return RespuestaFalsa(json.dumps(r).encode())

    return ClienteHTTP("https://ejemplo", dormir=esperas.append, abrir=abrir, reloj=lambda: 0.0,
                      aleatorio=lambda: 0.5), esperas  # 0.5 = sin jitter


def error_http(codigo, cabeceras=None):
    return urllib.error.HTTPError("https://ejemplo", codigo, "x", cabeceras or {}, None)


def test_reintenta_ante_5xx_y_luego_responde():
    cliente, esperas = cliente_con([error_http(502), error_http(500), {"ok": True}])
    assert cliente.obtener_json("cards/a") == {"ok": True}
    assert [e for e in esperas if e >= 1] == [2, 4]


def test_respeta_retry_after_en_429():
    cliente, esperas = cliente_con([error_http(429, {"Retry-After": "10"}), {"ok": True}])
    cliente.obtener_json("x")
    assert 10 in esperas


def test_agota_reintentos():
    cliente, esperas = cliente_con([error_http(503)] * 4)
    with pytest.raises(ErrorFuente):
        cliente.obtener_json("x")
    assert cliente.solicitudes == 4 and [e for e in esperas if e >= 1] == [2, 4, 8]


def test_404_no_se_reintenta():
    cliente, _ = cliente_con([error_http(404)])
    with pytest.raises(RecursoNoEncontrado):
        cliente.obtener_json("x")
    assert cliente.solicitudes == 1
