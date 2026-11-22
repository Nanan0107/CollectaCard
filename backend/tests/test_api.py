"""Pruebas de integración de la API REST contra la base de pruebas (PI-01, PI-02, PI-05, PI-06)."""
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.orm import sessionmaker

from app import create_app
from app.config import Config
from app.modelos import Carta, EjecucionETL, Expansion, HistoricoPrecio, Sesion, Usuario

HOY = datetime.now(UTC).date()


class ConfigPruebas(Config):
    TESTING = True
    COOKIE_SEGURA = False


@pytest.fixture
def fabrica_api(motor):
    def limpiar():
        with motor.begin() as c:
            c.execute(text("TRUNCATE historico_precios, coleccion_items, cartas, expansiones, ejecuciones_etl, "
                           "sesiones, usuarios RESTART IDENTITY CASCADE"))
    limpiar()
    fabrica = sessionmaker(bind=motor, expire_on_commit=False)
    with fabrica() as s, s.begin():
        s.add_all([
            Expansion(id_expansion="base1", nombre="Base Set", serie="Base", total_impreso=102, fecha_lanzamiento=date(1999, 1, 9)),
            Expansion(id_expansion="sv03.5", nombre="151", serie="Scarlet & Violet", total_impreso=165, fecha_lanzamiento=date(2023, 9, 22)),
        ])
        s.flush()
        s.add_all([
            Carta(id_carta="base1-4", id_expansion="base1", numero="4", nombre="Charizard", nombre_busqueda="charizard",
                  supertipo="Pokémon", subtipos=["Stage2"], tipos=["Fire"], rareza="Rare Holo"),
            Carta(id_carta="sv03.5-006", id_expansion="sv03.5", numero="006", nombre="Charizard ex", nombre_busqueda="charizard ex",
                  supertipo="Pokémon", subtipos=["Stage2", "ex"], tipos=["Fire"], rareza="Double rare"),
            Carta(id_carta="sv03.5-004", id_expansion="sv03.5", numero="004", nombre="Flabébé", nombre_busqueda="flabebe",
                  supertipo="Pokémon", tipos=["Fairy"], rareza="Common"),
            Carta(id_carta="sv03.5-190", id_expansion="sv03.5", numero="190", nombre="Professor's Research", nombre_busqueda="professor's research",
                  supertipo="Trainer", subtipos=["Supporter"], rareza="Uncommon"),
            Carta(id_carta="base1-99", id_expansion="base1", numero="99", nombre="Retirada", nombre_busqueda="retirada",
                  supertipo="Pokémon", activa=False),
        ])
        ejecucion = EjecucionETL(estado="exitosa", fin=datetime.now(UTC))
        s.add(ejecucion)
        s.flush()
        # Charizard: 10 días al alza (de 10 a 12); Charizard ex: un solo precio; el resto sin precio.
        for i, p in enumerate(["10", "10", "10", "10.5", "11", "11", "11.5", "12", "12", "12"]):
            s.add(HistoricoPrecio(id_carta="base1-4", variante="holofoil", fuente="tcgplayer", precio_mercado=Decimal(p),
                                  fecha_fuente=HOY - timedelta(days=9 - i), id_ejecucion=ejecucion.id_ejecucion))
        s.add(HistoricoPrecio(id_carta="base1-4", variante="1stEditionHolofoil", fuente="tcgplayer", precio_mercado=Decimal("6850"),
                              fecha_fuente=HOY - timedelta(days=40), id_ejecucion=ejecucion.id_ejecucion))
        s.add(HistoricoPrecio(id_carta="sv03.5-006", variante="holofoil", fuente="tcgplayer", precio_mercado=Decimal("8.21"),
                              fecha_fuente=HOY, id_ejecucion=ejecucion.id_ejecucion))
    yield fabrica
    limpiar()


@pytest.fixture
def cliente(fabrica_api):
    return create_app(ConfigPruebas, fabrica_sesiones=fabrica_api).test_client()


def registrar(cliente, correo="ash@example.com", contrasena="pikachu123"):
    r = cliente.post("/api/auth/registro", json={"nombre": "Ash", "correo": correo, "contrasena": contrasena, "confirmacion": contrasena})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["csrf"]


# --- Catálogo (RF-01, RF-02, RF-04, RF-05) ---

def test_buscar_por_nombre_parcial_sin_tildes_ni_mayusculas(cliente):
    d = cliente.get("/api/cartas?q=CHARI").get_json()
    assert [c["id"] for c in d["resultados"]] == ["base1-4", "sv03.5-006"]  # nombre y fecha de lanzamiento
    assert cliente.get("/api/cartas?q=flabébé").get_json()["resultados"][0]["nombre"] == "Flabébé"


def test_las_cartas_inactivas_no_aparecen(cliente):
    assert cliente.get("/api/cartas?q=retirada").get_json()["total"] == 0


def test_formato_de_carta(cliente):
    c = cliente.get("/api/cartas?q=charizard").get_json()["resultados"][0]
    assert (c["numero"], c["expansion"], c["tipo"], c["supertipo"], c["subtipo"]) == ("4/102", "Base Set", "Fuego", "Pokémon", "Stage2")
    assert [v["clave"] for v in c["variantes"]] == ["holofoil", "1stEditionHolofoil"]
    assert c["variantes"][0] == {"clave": "holofoil", "nombre": "Holofoil", "precio": 12.0, "fecha": HOY.isoformat(), "actualizadoHaceDias": 0}
    assert c["fuente"] == "TCGplayer, vía TCGdex"


def test_buscar_por_numero(cliente):
    assert [c["id"] for c in cliente.get("/api/cartas?q=4/102").get_json()["resultados"]] == ["base1-4"]
    assert [c["id"] for c in cliente.get("/api/cartas?q=6/165").get_json()["resultados"]] == ["sv03.5-006"]  # 006 = 6


def test_numero_con_formato_invalido(cliente):
    r = cliente.get("/api/cartas?q=abc/")
    assert r.status_code == 400 and r.get_json()["error"]["codigo"] == "ENTRADA_INVALIDA"


def test_filtros(cliente):
    assert [c["id"] for c in cliente.get("/api/cartas?rareza=Double rare").get_json()["resultados"]] == ["sv03.5-006"]
    assert [c["id"] for c in cliente.get("/api/cartas?tipo=Entrenador").get_json()["resultados"]] == ["sv03.5-190"]
    assert cliente.get("/api/cartas?expansion=Base Set").get_json()["total"] == 1
    opciones = cliente.get("/api/cartas/filtros").get_json()
    assert opciones["expansiones"] == ["151", "Base Set"] and "Entrenador" in opciones["tipos"]


def test_orden_por_precio(cliente):
    ids = [c["id"] for c in cliente.get("/api/cartas?orden=precio-desc").get_json()["resultados"]]
    assert ids[:2] == ["base1-4", "sv03.5-006"]  # las cartas sin precio van al final


def test_sin_resultados_sugiere_nombre(cliente):
    d = cliente.get("/api/cartas?q=charzard").get_json()
    assert d["total"] == 0 and d["sugerencia"] == "Charizard"


def test_entrada_peligrosa_y_parametros_invalidos(cliente):
    assert cliente.get("/api/cartas?q=<script>").status_code == 400
    assert cliente.get("/api/cartas?orden=raro").status_code == 400
    assert cliente.get("/api/cartas?pagina=0").status_code == 400


def test_detalle_y_carta_sin_precio(cliente):
    assert cliente.get("/api/cartas/base1-4").get_json()["nombre"] == "Charizard"
    sin_precio = cliente.get("/api/cartas/sv03.5-190").get_json()
    assert sin_precio["supertipo"] == "Entrenador" and sin_precio["variantes"][0]["precio"] is None  # E2
    r = cliente.get("/api/cartas/no-existe")
    assert r.status_code == 404 and r.get_json()["error"]["codigo"] == "NO_ENCONTRADA"


# --- Precios y tendencia (RF-03, RF-07, RF-13, RF-14) ---

def test_historial_por_rango_y_variante(cliente):
    d = cliente.get("/api/cartas/base1-4/precios?rango=7").get_json()
    assert d["variante"] == "holofoil" and len(d["puntos"]) == 8  # hoy y los 7 días anteriores
    todo = cliente.get("/api/cartas/base1-4/precios?rango=todo&variante=1st Edition Holofoil").get_json()
    assert todo["puntos"] == [{"fecha": (HOY - timedelta(days=40)).isoformat(), "precio": 6850.0}]
    assert cliente.get("/api/cartas/base1-4/precios?rango=30&variante=1stEditionHolofoil").get_json()["puntos"] == []


def test_variante_y_rango_invalidos(cliente):
    assert cliente.get("/api/cartas/base1-4/precios?variante=dorada").status_code == 400
    assert cliente.get("/api/cartas/base1-4/precios?rango=15").status_code == 400


def test_tendencia_con_datos_suficientes(cliente):
    d = cliente.get("/api/cartas/base1-4/tendencia?rango=30").get_json()
    assert (d["estado"], d["clasificacion"], d["variacion_pct"], d["volatilidad_pct"]) == ("suficiente", "al_alza", 20.0, 7.7)


def test_tendencia_con_datos_insuficientes(cliente):
    d = cliente.get("/api/cartas/sv03.5-006/tendencia").get_json()
    assert d["estado"] == "insuficiente" and "hay 1" in d["mensaje"]


# --- Autenticación (RF-10, RF-11, RF-12) ---

def test_registro_guarda_solo_el_hash(cliente, fabrica_api):
    registrar(cliente)
    with fabrica_api() as s:
        u = s.scalar(select(Usuario))
        assert u.password_hash.startswith("$argon2id$") and "pikachu123" not in u.password_hash


def test_registro_rechaza_duplicado_y_datos_invalidos(cliente):
    registrar(cliente)
    r = cliente.post("/api/auth/registro", json={"nombre": "Otro", "correo": "ASH@example.com", "contrasena": "pikachu123", "confirmacion": "pikachu123"})
    assert r.status_code == 409 and "correo" in r.get_json()["error"]["campos"]
    for cambio in ({"contrasena": "corta1", "confirmacion": "corta1"}, {"confirmacion": "distinta1"}, {"correo": "no-es-correo"}):
        datos = {"nombre": "Misty", "correo": "misty@example.com", "contrasena": "starmie123", "confirmacion": "starmie123", **cambio}
        assert cliente.post("/api/auth/registro", json=datos).status_code == 400


def test_login_y_mensaje_generico(cliente):
    registrar(cliente)
    cliente.post("/api/auth/logout", headers={"X-CSRF-Token": "x"})  # sin CSRF válido no cierra, pero no importa
    ok = cliente.post("/api/auth/login", json={"correo": "Ash@Example.com", "contrasena": "pikachu123"})
    assert ok.status_code == 200 and ok.get_json()["usuario"]["nombre"] == "Ash"
    for correo in ("ash@example.com", "nadie@example.com"):
        r = cliente.post("/api/auth/login", json={"correo": correo, "contrasena": "incorrecta1"})
        assert r.status_code == 401 and r.get_json()["error"]["mensaje"] == "Correo o contraseña incorrectos."


def test_bloqueo_tras_cinco_intentos(cliente):
    registrar(cliente)
    for _ in range(4):
        assert cliente.post("/api/auth/login", json={"correo": "ash@example.com", "contrasena": "incorrecta1"}).status_code == 401
    assert cliente.post("/api/auth/login", json={"correo": "ash@example.com", "contrasena": "incorrecta1"}).status_code == 429
    r = cliente.post("/api/auth/login", json={"correo": "ash@example.com", "contrasena": "pikachu123"})
    assert r.status_code == 429 and "15 minutos" in r.get_json()["error"]["mensaje"]


def test_cerrar_sesion_invalida_la_cookie(cliente):
    csrf = registrar(cliente)
    assert cliente.get("/api/coleccion").status_code == 200
    assert cliente.post("/api/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    assert cliente.get("/api/coleccion").status_code == 401


def test_sesion_expira_por_inactividad(cliente, fabrica_api):
    registrar(cliente)
    with fabrica_api() as s, s.begin():
        s.execute(update(Sesion).values(ultimo_uso=datetime.now(UTC) - timedelta(minutes=31)))
    assert cliente.get("/api/coleccion").status_code == 401


def test_sesion_actual_renueva_csrf(cliente):
    registrar(cliente)
    d = cliente.get("/api/auth/sesion").get_json()
    assert d["usuario"]["correo"] == "ash@example.com"
    r = cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil"}, headers={"X-CSRF-Token": d["csrf"]})
    assert r.status_code == 201


# --- Colección (RF-15, RF-16, RF-17, RNF-19) ---

def test_coleccion_requiere_sesion_y_csrf(cliente):
    assert cliente.get("/api/coleccion").status_code == 401
    registrar(cliente)
    r = cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil"})
    assert r.status_code == 403 and r.get_json()["error"]["codigo"] == "CSRF_INVALIDO"


def test_coleccion_completa(cliente):
    csrf = registrar(cliente)
    h = {"X-CSRF-Token": csrf}
    assert cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "Holofoil", "cantidad": 2}, headers=h).status_code == 201
    r = cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil", "cantidad": 1}, headers=h)
    assert r.status_code == 200 and r.get_json() == {"id": "base1-4~holofoil", "cantidad": 3, "yaExistia": True}
    cliente.post("/api/coleccion", json={"cartaId": "sv03.5-190", "variante": "normal", "cantidad": 4}, headers=h)

    d = cliente.get("/api/coleccion").get_json()
    assert len(d["elementos"]) == 2
    assert d["resumen"] == {"elementos": 2, "cartas": 7, "total": 36.0, "sinPrecio": 4, "moneda": "USD"}  # 3 × 12

    assert cliente.patch("/api/coleccion/base1-4/holofoil", json={"cantidad": 5}, headers=h).get_json()["cantidad"] == 5
    assert cliente.get("/api/coleccion").get_json()["resumen"]["total"] == 60.0
    assert cliente.delete("/api/coleccion/sv03.5-190/normal", headers=h).status_code == 204
    assert len(cliente.get("/api/coleccion").get_json()["elementos"]) == 1


@pytest.mark.parametrize("cuerpo, estado", [
    ({"cartaId": "base1-4", "variante": "holofoil", "cantidad": 0}, 400),
    ({"cartaId": "base1-4", "variante": "holofoil", "cantidad": 1000}, 400),
    ({"cartaId": "base1-4", "variante": "dorada"}, 400),
    ({"cartaId": "no-existe", "variante": "holofoil"}, 404),
])
def test_coleccion_valida_entrada(cliente, cuerpo, estado):
    csrf = registrar(cliente)
    assert cliente.post("/api/coleccion", json=cuerpo, headers={"X-CSRF-Token": csrf}).status_code == estado


def test_tope_de_999_al_sumar(cliente):
    h = {"X-CSRF-Token": registrar(cliente)}
    cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil", "cantidad": 999}, headers=h)
    assert cliente.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil", "cantidad": 1}, headers=h).status_code == 400


def test_un_usuario_no_ve_ni_modifica_la_coleccion_de_otro(fabrica_api):
    app = create_app(ConfigPruebas, fabrica_sesiones=fabrica_api)
    ash, misty = app.test_client(), app.test_client()
    h_ash = {"X-CSRF-Token": registrar(ash)}
    h_misty = {"X-CSRF-Token": registrar(misty, correo="misty@example.com")}
    ash.post("/api/coleccion", json={"cartaId": "base1-4", "variante": "holofoil"}, headers=h_ash)
    assert misty.get("/api/coleccion").get_json()["elementos"] == []
    assert misty.patch("/api/coleccion/base1-4/holofoil", json={"cantidad": 9}, headers=h_misty).status_code == 404
    assert misty.delete("/api/coleccion/base1-4/holofoil", headers=h_misty).status_code == 404


# --- Salud y errores (RNF-07, RF-09) ---

def test_salud(cliente):
    d = cliente.get("/salud").get_json()
    assert d["estado"] == "ok" and d["bd"] == "ok" and d["ultimaActualizacion"] is not None


def test_ruta_inexistente_responde_json(cliente):
    r = cliente.get("/api/nada")
    assert r.status_code == 404 and r.get_json()["error"]["codigo"] == "NO_ENCONTRADO"


@pytest.mark.parametrize("ruta", [
    "/api/cartas/%00",
    "/api/cartas?q=a%00b",
    "/api/cartas?expansion=%00",
    "/api/cartas/base1-4/precios?variante=holo%00",
    "/api/cartas/base1-4/tendencia?rango=30%00",
])
def test_caracter_nulo_en_ruta_o_parametros_responde_400(cliente, ruta):
    """RNF-15: el carácter nulo no llega a PostgreSQL (antes provocaba un error 500)."""
    r = cliente.get(ruta)
    assert r.status_code == 400 and r.get_json()["error"]["codigo"] == "ENTRADA_INVALIDA"


def test_caracter_nulo_en_el_cuerpo_responde_400(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "ash@example.com", "contrasena": "pika\u0000chu123"})
    assert r.status_code == 400 and r.get_json()["error"]["codigo"] == "ENTRADA_INVALIDA"
    r = cliente.post("/api/auth/login", data=b'{"correo": "a\x00@b.com", "contrasena": "x"}', content_type="application/json")
    assert r.status_code == 400
