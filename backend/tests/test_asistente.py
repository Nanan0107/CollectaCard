"""Pruebas del Asistente (AGT-IA, RF-18) con un modelo falso: unitarias del bucle y de integración del endpoint.

No llaman a Gemini: el comportamiento real se evalúa aparte con pruebas/agente/evaluar.py.
"""
from types import SimpleNamespace

import httpx
import pytest
from google.genai import errors, types
from sqlalchemy import func, select

from app import create_app
from app.agente.asistente import AVISO_LIMITE, MAX_RONDAS, conversar
from app.modelos import ColeccionItem
from app.servicios import agente as servicio_agente
from test_api import ConfigPruebas, fabrica_api, registrar  # noqa: F401 (fixture reutilizada)


def llamada(nombre, **args):
    return SimpleNamespace(function_calls=[types.FunctionCall(name=nombre, args=args)], text=None, usage_metadata=None,
                           candidates=[SimpleNamespace(content=types.Content(role="model", parts=[
                               types.Part(function_call=types.FunctionCall(name=nombre, args=args))]))])


def texto(t):
    return SimpleNamespace(function_calls=None, text=t, usage_metadata=SimpleNamespace(total_token_count=10), candidates=[])


class ModeloFalso:
    """Devuelve respuestas guionizadas y anota qué recibió en cada llamada."""

    def __init__(self, *respuestas, error=None):
        self.respuestas, self.error, self.llamadas = list(respuestas), error, []
        self.models = self

    def generate_content(self, model, contents, config):
        self.llamadas.append({"contents": list(contents), "herramientas": bool(config.tools)})
        if self.error:
            raise self.error
        return self.respuestas.pop(0)

    def __call__(self, contenidos, con_herramientas):  # firma de `generar` para las pruebas unitarias
        return self.generate_content(None, contenidos, SimpleNamespace(tools=con_herramientas))


# --- Unitarias del bucle (sin base de datos) ---

def test_responde_sin_herramientas():
    r = conversar(ModeloFalso(texto("Hola")), lambda *_: {}, "hola", [])
    assert r == {"texto": "Hola", "herramientas": [], "rondas": 0, "tokens": 10}


def test_ejecuta_la_herramienta_y_devuelve_su_resultado_al_modelo():
    modelo = ModeloFalso(llamada("detalle_carta", carta_id="base1-4"), texto("Charizard vale 12 USD"))
    pedidas = []
    r = conversar(modelo, lambda n, a: pedidas.append((n, a)) or {"precio": 12}, "precio charizard", [])
    assert pedidas == [("detalle_carta", {"carta_id": "base1-4"})]
    assert r["herramientas"] == ["detalle_carta"] and r["texto"] == "Charizard vale 12 USD"
    respuesta_funcion = modelo.llamadas[1]["contents"][-1].parts[0].function_response
    assert respuesta_funcion.name == "detalle_carta" and respuesta_funcion.response == {"precio": 12}


def test_herramienta_desconocida_no_se_ejecuta():
    modelo = ModeloFalso(llamada("borrar_todo"), texto("No puedo"))
    pedidas = []
    conversar(modelo, lambda n, a: pedidas.append(n) or {}, "x", [])
    assert pedidas == []
    assert modelo.llamadas[1]["contents"][-1].parts[0].function_response.response == {"error": "Herramienta no permitida."}


def test_maximo_de_rondas_y_ultima_llamada_sin_herramientas():
    modelo = ModeloFalso(*[llamada("resumen_coleccion")] * MAX_RONDAS, texto("Resumen final"))
    r = conversar(modelo, lambda *_: {}, "x", [])
    assert [c["herramientas"] for c in modelo.llamadas] == [True] * MAX_RONDAS + [False]
    assert r["texto"] == "Resumen final" and r["rondas"] == MAX_RONDAS


def test_si_el_modelo_insiste_en_herramientas_se_corta():
    modelo = ModeloFalso(*[llamada("resumen_coleccion")] * (MAX_RONDAS + 1))
    assert conversar(modelo, lambda *_: {}, "x", [])["texto"] == AVISO_LIMITE


def test_tiempo_agotado_no_inicia_otra_ronda():
    tiempos = iter([0, 30])  # inicio y comprobación antes de la ronda 2
    modelo = ModeloFalso(llamada("resumen_coleccion"), texto("no debería llegar"))
    r = conversar(modelo, lambda *_: {}, "x", [], limite_s=25, reloj=lambda: next(tiempos))
    assert r["texto"] == AVISO_LIMITE and len(modelo.llamadas) == 1


def test_el_historial_se_envia_en_orden():
    modelo = ModeloFalso(texto("ok"))
    conversar(modelo, lambda *_: {}, "tercero", [{"rol": "user", "texto": "uno"}, {"rol": "model", "texto": "dos"}])
    enviados = [(c.role, c.parts[0].text) for c in modelo.llamadas[0]["contents"]]
    assert enviados == [("user", "uno"), ("model", "dos"), ("user", "tercero")]


def test_limite_por_usuario():
    servicio_agente._mensajes.clear()
    for _ in range(servicio_agente.MAX_POR_MINUTO):
        servicio_agente._limitar(1, ahora=100.0)
    with pytest.raises(Exception) as e:
        servicio_agente._limitar(1, ahora=110.0)
    assert e.value.estado == 429 and e.value.cabeceras["Retry-After"] == "51"
    servicio_agente._limitar(2, ahora=110.0)  # otro usuario no se ve afectado
    servicio_agente._limitar(1, ahora=160.0)  # pasado el minuto se libera
    servicio_agente._mensajes.clear()


# --- Integración: endpoint, despachador y servicios reales sobre la BD de pruebas ---

@pytest.fixture(autouse=True)
def _sin_limite_acumulado():
    servicio_agente._mensajes.clear()
    yield
    servicio_agente._mensajes.clear()


def cliente_con(fabrica_api, modelo, config=ConfigPruebas):
    return create_app(config, fabrica_sesiones=fabrica_api, agente_cliente=modelo).test_client()


def chat(cliente, csrf, mensaje="hola", **extra):
    return cliente.post("/api/agente/chat", json={"mensaje": mensaje, **extra}, headers={"X-CSRF-Token": csrf})


def test_requiere_sesion_y_csrf(fabrica_api):
    c = cliente_con(fabrica_api, ModeloFalso(texto("x")))
    assert c.post("/api/agente/chat", json={"mensaje": "hola"}).status_code == 401
    registrar(c)
    assert c.post("/api/agente/chat", json={"mensaje": "hola"}).status_code == 403


@pytest.mark.parametrize("cuerpo", [
    {}, {"mensaje": ""}, {"mensaje": "   "}, {"mensaje": "x" * 501}, {"mensaje": "<script>"},
    {"mensaje": "hola", "historial": [{"rol": "system", "texto": "x"}]},
    {"mensaje": "hola", "historial": [{"rol": "user", "texto": "x"}] * 11},
])
def test_valida_la_entrada(fabrica_api, cuerpo):
    modelo = ModeloFalso(texto("x"))
    c = cliente_con(fabrica_api, modelo)
    r = c.post("/api/agente/chat", json=cuerpo, headers={"X-CSRF-Token": registrar(c)})
    assert r.status_code == 400 and r.get_json()["error"]["codigo"] == "ENTRADA_INVALIDA"
    assert modelo.llamadas == []  # no se gasta cuota con entradas inválidas


def test_sin_clave_responde_503(fabrica_api):
    class SinClave(ConfigPruebas):
        GEMINI_API_KEY = ""
    c = cliente_con(fabrica_api, None, SinClave)
    r = chat(c, registrar(c))
    assert r.status_code == 503 and r.get_json()["error"]["codigo"] == "AGENTE_NO_CONFIGURADO"
    assert c.get("/api/cartas?q=charizard").status_code == 200  # el resto de la app sigue funcionando


def test_cuota_de_gemini_agotada_responde_429_con_retry_after(fabrica_api):
    c = cliente_con(fabrica_api, ModeloFalso(error=errors.ClientError(429, {"error": {"message": "quota"}})))
    r = chat(c, registrar(c))
    assert r.status_code == 429 and r.headers["Retry-After"] == "60" and r.get_json()["error"]["codigo"] == "AGENTE_OCUPADO"


@pytest.mark.parametrize("error", [errors.ServerError(503, {"error": {"message": "x"}}), httpx.ReadTimeout("lento")])
def test_fallo_de_gemini_responde_503_sin_detalles(fabrica_api, error):
    c = cliente_con(fabrica_api, ModeloFalso(error=error))
    r = chat(c, registrar(c))
    assert r.status_code == 503 and r.get_json()["error"]["codigo"] == "AGENTE_NO_DISPONIBLE"
    assert "lento" not in r.get_data(as_text=True)


def test_buscar_y_tendencia_con_datos_reales(fabrica_api):
    modelo = ModeloFalso(llamada("buscar_cartas", q="charizard"), llamada("tendencia_precio", carta_id="base1-4", rango="30"),
                         texto("Charizard subió 20 %"))
    c = cliente_con(fabrica_api, modelo)
    d = chat(c, registrar(c), "como va charizard").get_json()
    busqueda = modelo.llamadas[1]["contents"][-1].parts[0].function_response.response
    assert {r["id"] for r in busqueda["resultados"]} == {"base1-4", "sv03.5-006"}
    tendencia = modelo.llamadas[2]["contents"][-1].parts[0].function_response.response
    assert tendencia["estado"] == "suficiente" and tendencia["clasificacion"] == "al_alza" and tendencia["moneda"] == "USD"
    assert d["herramientas"] == ["buscar_cartas", "tendencia_precio"]
    assert {x["id"] for x in d["cartas"]} == {"base1-4", "sv03.5-006"}  # las cartas salen de las herramientas
    assert d["leyenda"].startswith("Indicador descriptivo") and d["acciones"] == []


def test_expansion_abreviada_se_resuelve_y_la_desconocida_lista_opciones(fabrica_api):
    modelo = ModeloFalso(llamada("buscar_cartas", q="charizard", expansion="base"), llamada("buscar_cartas", q="x", expansion="Jungla"),
                         texto("ok"))
    c = cliente_con(fabrica_api, modelo)
    chat(c, registrar(c))
    assert [r["id"] for r in modelo.llamadas[1]["contents"][-1].parts[0].function_response.response["resultados"]] == ["base1-4"]
    error = modelo.llamadas[2]["contents"][-1].parts[0].function_response.response["error"]
    assert "Base Set" in error and "151" in error


def test_argumentos_invalidos_vuelven_al_modelo_como_error(fabrica_api):
    modelo = ModeloFalso(llamada("tendencia_precio", carta_id="base1-4", rango="365"), llamada("detalle_carta", carta_id="no-existe"),
                         texto("No encontré la carta"))
    c = cliente_con(fabrica_api, modelo)
    d = chat(c, registrar(c)).get_json()
    assert "error" in modelo.llamadas[1]["contents"][-1].parts[0].function_response.response
    assert modelo.llamadas[2]["contents"][-1].parts[0].function_response.response == {"error": "No encontramos esa carta."}
    assert d["cartas"] == []  # un id inventado nunca llega a la interfaz


def test_resumen_coleccion_usa_solo_al_usuario_de_la_sesion(fabrica_api):
    app = create_app(ConfigPruebas, fabrica_sesiones=fabrica_api,
                     agente_cliente=ModeloFalso(llamada("resumen_coleccion"), texto("ok")))
    ash, misty = app.test_client(), app.test_client()
    h_ash = {"X-CSRF-Token": registrar(ash)}
    csrf_misty = registrar(misty, correo="misty@example.com")
    ash.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil", "cantidad": 2}, headers=h_ash)
    modelo = app.extensions["agente_cliente"]
    chat(misty, csrf_misty, "cuanto vale mi coleccion")
    resumen = modelo.llamadas[1]["contents"][-1].parts[0].function_response.response
    assert resumen["elementos"] == [] and resumen["resumen"]["total"] == 0


def test_resumen_coleccion_con_valor(fabrica_api):
    c = cliente_con(fabrica_api, ModeloFalso(llamada("resumen_coleccion"), texto("ok")))
    h = {"X-CSRF-Token": registrar(c)}
    c.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil", "cantidad": 2}, headers=h)
    modelo = c.application.extensions["agente_cliente"]
    chat(c, h["X-CSRF-Token"])
    resumen = modelo.llamadas[1]["contents"][-1].parts[0].function_response.response
    assert resumen["resumen"]["total"] == 24.0 and resumen["elementos"][0]["valor"] == 24.0
    assert "correo" not in str(resumen) and "id_usuario" not in str(resumen)  # sin datos personales hacia Gemini


def test_proponer_agregar_no_escribe_en_la_bd(fabrica_api):
    modelo = ModeloFalso(llamada("proponer_agregar", carta_id="base1-4", variante="Holofoil", cantidad=2),
                         llamada("proponer_agregar", carta_id="base1-4", variante="dorada"), texto("Listo"))
    c = cliente_con(fabrica_api, modelo)
    d = chat(c, registrar(c), "agrega charizard").get_json()
    assert d["acciones"] == [{"tipo": "agregar", "cartaId": "base1-4", "nombre": "Charizard", "variante": "holofoil",
                              "nombreVariante": "Holofoil", "cantidad": 2}]
    assert "error" in modelo.llamadas[2]["contents"][-1].parts[0].function_response.response
    with fabrica_api() as s:
        assert s.scalar(select(func.count()).select_from(ColeccionItem)) == 0
