"""Cliente HTTP: Retry-After, límite de tasa adaptativo, jitter y métricas (sin red ni esperas reales)."""
import io
import json
import urllib.error
from datetime import UTC, datetime

import pytest

from etl.cliente_http import (
    AGENTE, INTERVALO_MAXIMO, RACHA_PARA_RECUPERAR, TOPE_RETRY_AFTER, ClienteHTTP, segundos_retry_after,
)
from etl.fuente import ErrorFuente

AHORA = datetime(2026, 11, 20, 12, 0, 0, tzinfo=UTC)


class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def cliente_con(respuestas, aleatorio=lambda: 0.5):
    """Cliente con reloj fijo en 0 (cada solicitud espera el intervalo completo) y jitter nulo por defecto."""
    esperas = []

    def abrir(solicitud, timeout):
        r = respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return RespuestaFalsa(json.dumps(r).encode())

    cliente = ClienteHTTP("https://ejemplo", dormir=esperas.append, abrir=abrir, reloj=lambda: 0.0,
                          aleatorio=aleatorio, ahora=lambda: AHORA)
    return cliente, esperas


def error_http(codigo, cabeceras=None):
    return urllib.error.HTTPError("https://ejemplo", codigo, "x", cabeceras or {}, None)


def reintentos(esperas):
    """Esperas de reintento (se descartan las de intervalo entre solicitudes, menores que 1 s)."""
    return [e for e in esperas if e >= 1]


# --- Retry-After ---

def test_retry_after_en_segundos():
    assert segundos_retry_after("10", lambda: AHORA) == 10


def test_retry_after_en_fecha_http():
    assert segundos_retry_after("Fri, 20 Nov 2026 12:00:10 GMT", lambda: AHORA) == 10


def test_retry_after_con_fecha_pasada_es_cero():
    assert segundos_retry_after("Fri, 20 Nov 2026 11:00:00 GMT", lambda: AHORA) == 0


@pytest.mark.parametrize("valor", [None, "", "pronto", "-5"])
def test_retry_after_invalido_se_ignora(valor):
    assert segundos_retry_after(valor, lambda: AHORA) is None


def test_el_cliente_respeta_retry_after_en_fecha_http():
    cliente, esperas = cliente_con([error_http(429, {"Retry-After": "Fri, 20 Nov 2026 12:00:07 GMT"}), {"ok": 1}])
    assert cliente.obtener_json("x") == {"ok": 1}
    assert reintentos(esperas) == [7]


def test_retry_after_igual_al_tope_se_acepta():
    cliente, esperas = cliente_con([error_http(429, {"Retry-After": str(TOPE_RETRY_AFTER)}), {"ok": 1}])
    cliente.obtener_json("x")
    assert 60 in esperas


def test_retry_after_sobre_el_tope_es_fallo_sin_mas_reintentos():
    cliente, esperas = cliente_con([error_http(429, {"Retry-After": str(TOPE_RETRY_AFTER + 1)}), {"ok": 1}])
    with pytest.raises(ErrorFuente, match="tope"):
        cliente.obtener_json("x")
    assert cliente.solicitudes == 1 and reintentos(esperas) == []


# --- Intervalo adaptativo ---

def test_un_429_duplica_el_intervalo():
    cliente, _ = cliente_con([error_http(429), {"ok": 1}])
    cliente.obtener_json("x")
    assert cliente.intervalo_actual == 0.5 and cliente.respuestas_429 == 1


def test_el_intervalo_tiene_techo():
    cliente, _ = cliente_con([error_http(429), {"ok": 1}])
    cliente.intervalo_actual = 4.0
    cliente.obtener_json("x")
    assert cliente.intervalo_actual == INTERVALO_MAXIMO


def test_el_intervalo_adaptado_se_usa_en_la_siguiente_solicitud():
    cliente, esperas = cliente_con([error_http(429), {"ok": 1}, {"ok": 2}])
    cliente.obtener_json("x")
    esperas.clear()
    cliente.obtener_json("y")
    assert esperas == [0.5]


def test_tras_50_respuestas_correctas_el_intervalo_baja_gradualmente():
    cliente, _ = cliente_con([{"ok": i} for i in range(3 * RACHA_PARA_RECUPERAR)])
    cliente.intervalo_actual = 1.0
    for _ in range(RACHA_PARA_RECUPERAR):
        cliente.obtener_json("x")
    assert cliente.intervalo_actual == 0.5  # mitad, no vuelta inmediata al mínimo
    for _ in range(RACHA_PARA_RECUPERAR):
        cliente.obtener_json("x")
    assert cliente.intervalo_actual == 0.25
    for _ in range(RACHA_PARA_RECUPERAR):
        cliente.obtener_json("x")
    assert cliente.intervalo_actual == 0.25  # nunca por debajo del mínimo


def test_un_429_reinicia_la_racha_de_recuperacion():
    cliente, _ = cliente_con([{"ok": 1}] * 40 + [error_http(429)] + [{"ok": 1}] * 60)
    cliente.intervalo_actual = 1.0
    for _ in range(40):
        cliente.obtener_json("x")
    cliente.obtener_json("x")  # 429 y luego respuesta correcta: el intervalo pasa a 2,0
    assert cliente.intervalo_actual == 2.0
    for _ in range(48):
        cliente.obtener_json("x")
    assert cliente.intervalo_actual == 2.0  # la racha cuenta desde el 429
    cliente.obtener_json("x")
    assert cliente.intervalo_actual == 1.0


# --- Jitter y métricas ---

@pytest.mark.parametrize("aleatorio, esperado", [(0.0, 1.6), (0.5, 2.0), (1.0, 2.4)])
def test_jitter_acotado_a_20_por_ciento(aleatorio, esperado):
    cliente, esperas = cliente_con([error_http(502), {"ok": 1}], aleatorio=lambda: aleatorio)
    cliente.obtener_json("x")
    assert reintentos(esperas) == [pytest.approx(esperado)]


def test_retry_after_no_lleva_jitter():
    cliente, esperas = cliente_con([error_http(429, {"Retry-After": "10"}), {"ok": 1}], aleatorio=lambda: 1.0)
    cliente.obtener_json("x")
    assert reintentos(esperas) == [10]


def test_metricas_de_solicitudes_reintentos_y_429():
    cliente, _ = cliente_con([error_http(429), error_http(503), {"ok": 1}, {"ok": 2}])
    cliente.obtener_json("x")
    cliente.obtener_json("y")
    assert (cliente.solicitudes, cliente.reintentos, cliente.respuestas_429) == (4, 2, 1)


def test_agente_identifica_el_proyecto_sin_datos_personales():
    assert "CollectaCard" in AGENTE and "github.com" in AGENTE and "@" not in AGENTE
