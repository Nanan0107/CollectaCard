"""Verifica que el esquema aplica las restricciones del diccionario de datos (DAS v1.1, sección 4)."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.modelos import (
    Carta, ColeccionItem, EjecucionETL, Expansion, HistoricoPrecio, Sesion, Usuario, Variante,
)


@pytest.fixture
def carta(sesion):
    sesion.add(Expansion(id_expansion="base1", nombre="Base", serie="Base", total_impreso=102))
    sesion.flush()  # sin relationship(), el orden de inserción entre tablas no está garantizado
    c = Carta(id_carta="base1-4", id_expansion="base1", numero="4", nombre="Charizard",
              nombre_busqueda="charizard", supertipo="Pokémon", subtipos=["Stage 2"], rareza="Rare Holo")
    sesion.add(c)
    sesion.flush()
    return c


@pytest.fixture
def ejecucion(sesion):
    e = EjecucionETL()
    sesion.add(e)
    sesion.flush()
    return e


@pytest.fixture
def usuario(sesion):
    u = Usuario(nombre="Ash", correo="ash@example.com", password_hash="$argon2id$...")
    sesion.add(u)
    sesion.flush()
    return u


def precio(carta, ejecucion, **cambios):
    datos = dict(id_carta=carta.id_carta, variante=Variante.HOLOFOIL, fuente="tcgplayer",
                 precio_mercado=Decimal("350.00"), fecha_fuente=date(2026, 11, 18),
                 id_ejecucion=ejecucion.id_ejecucion)
    datos.update(cambios)
    return HistoricoPrecio(**datos)


def debe_fallar(sesion, objeto):
    with pytest.raises(IntegrityError):
        with sesion.begin_nested():
            sesion.add(objeto)
            sesion.flush()


def test_valores_por_defecto(sesion, carta, ejecucion, usuario):
    sesion.add(precio(carta, ejecucion))
    sesion.flush()
    sesion.refresh(carta); sesion.refresh(ejecucion); sesion.refresh(usuario)
    assert carta.activa is True
    assert ejecucion.estado == "en_curso" and ejecucion.procesadas == 0
    assert usuario.intentos_fallidos == 0 and usuario.creado_en is not None
    guardado = sesion.scalars(select(HistoricoPrecio)).one()
    assert guardado.moneda == "USD"
    assert guardado.precio_mercado == Decimal("350.00")
    assert guardado.variante is Variante.HOLOFOIL


def test_precio_duplicado_se_rechaza(sesion, carta, ejecucion):
    """UNIQUE(id_carta, variante, fuente, fecha_fuente): hace idempotente el ETL."""
    sesion.add(precio(carta, ejecucion))
    sesion.flush()
    debe_fallar(sesion, precio(carta, ejecucion, precio_mercado=Decimal("360.00")))
    # Otra fecha u otra variante sí se aceptan.
    sesion.add(precio(carta, ejecucion, fecha_fuente=date(2026, 11, 19)))
    sesion.add(precio(carta, ejecucion, variante=Variante.NORMAL))
    sesion.flush()


def test_on_conflict_do_nothing_no_duplica(sesion, carta, ejecucion):
    """La sentencia que usará el ETL no falla ni duplica al repetir una página."""
    sql = text(
        "INSERT INTO historico_precios (id_carta, variante, fuente, precio_mercado, fecha_fuente, id_ejecucion) "
        "VALUES (:c, 'holofoil', 'tcgplayer', 350, '2026-11-18', :e) "
        "ON CONFLICT (id_carta, variante, fuente, fecha_fuente) DO NOTHING"
    )
    for _ in range(2):
        sesion.execute(sql, {"c": carta.id_carta, "e": ejecucion.id_ejecucion})
    assert sesion.scalar(text("SELECT count(*) FROM historico_precios")) == 1


@pytest.mark.parametrize("cambios", [
    {"precio_mercado": Decimal("0")},
    {"precio_mercado": Decimal("-1.00")},
    {"moneda": "CRC"},
])
def test_checks_de_precio(sesion, carta, ejecucion, cambios):
    debe_fallar(sesion, precio(carta, ejecucion, **cambios))


def test_variante_invalida_se_rechaza(sesion, carta, ejecucion):
    with pytest.raises(Exception):
        with sesion.begin_nested():
            sesion.execute(text(
                "INSERT INTO historico_precios (id_carta, variante, fuente, precio_mercado, fecha_fuente, id_ejecucion) "
                "VALUES (:c, 'foil', 'tcgplayer', 1, '2026-11-18', :e)"
            ), {"c": carta.id_carta, "e": ejecucion.id_ejecucion})


def test_carta_unica_por_expansion_y_numero(sesion, carta):
    debe_fallar(sesion, Carta(id_carta="base1-4b", id_expansion="base1", numero="4", nombre="Otra",
                              nombre_busqueda="otra", supertipo="Pokémon"))


def test_carta_requiere_expansion_existente(sesion):
    debe_fallar(sesion, Carta(id_carta="xx-1", id_expansion="xx", numero="1", nombre="X",
                              nombre_busqueda="x", supertipo="Pokémon"))


def test_no_se_borra_carta_con_historial(sesion, carta, ejecucion):
    """ON DELETE RESTRICT: el historial se conserva."""
    sesion.add(precio(carta, ejecucion))
    sesion.flush()
    with pytest.raises(IntegrityError):
        with sesion.begin_nested():
            sesion.execute(text("DELETE FROM cartas WHERE id_carta = :c"), {"c": carta.id_carta})


def test_correo_unico_sin_distinguir_mayusculas(sesion, usuario):
    debe_fallar(sesion, Usuario(nombre="Otro", correo="ASH@Example.com", password_hash="x"))


def test_nombre_de_usuario_entre_2_y_40(sesion):
    debe_fallar(sesion, Usuario(nombre="A", correo="a@example.com", password_hash="x"))


def test_borrar_usuario_borra_sesiones_y_coleccion(sesion, usuario, carta):
    sesion.add(Sesion(id_usuario=usuario.id_usuario, token_hash="a" * 64, csrf_hash="b" * 64))
    sesion.add(ColeccionItem(id_usuario=usuario.id_usuario, id_carta=carta.id_carta,
                             variante=Variante.HOLOFOIL, cantidad=2))
    sesion.flush()
    sesion.execute(text("DELETE FROM usuarios WHERE id_usuario = :u"), {"u": usuario.id_usuario})
    assert sesion.scalar(text("SELECT count(*) FROM sesiones")) == 0
    assert sesion.scalar(text("SELECT count(*) FROM coleccion_items")) == 0


def test_coleccion_un_item_por_carta_y_variante(sesion, usuario, carta):
    sesion.add(ColeccionItem(id_usuario=usuario.id_usuario, id_carta=carta.id_carta,
                             variante=Variante.HOLOFOIL, cantidad=1))
    sesion.flush()
    debe_fallar(sesion, ColeccionItem(id_usuario=usuario.id_usuario, id_carta=carta.id_carta,
                                      variante=Variante.HOLOFOIL, cantidad=3))
    sesion.add(ColeccionItem(id_usuario=usuario.id_usuario, id_carta=carta.id_carta,
                             variante=Variante.REVERSE_HOLOFOIL, cantidad=1))
    sesion.flush()


@pytest.mark.parametrize("cantidad", [0, 1000])
def test_cantidad_entre_1_y_999(sesion, usuario, carta, cantidad):
    debe_fallar(sesion, ColeccionItem(id_usuario=usuario.id_usuario, id_carta=carta.id_carta,
                                      variante=Variante.NORMAL, cantidad=cantidad))


def test_estado_de_ejecucion_valido(sesion):
    debe_fallar(sesion, EjecucionETL(estado="pausada"))


def test_busqueda_trigram_usa_pg_trgm(sesion, carta):
    encontrada = sesion.scalar(text(
        "SELECT id_carta FROM cartas WHERE nombre_busqueda % 'charizrd'"
    ))
    assert encontrada == "base1-4"


def test_carta_tiene_actualizada_en_con_valor_por_defecto(sesion, carta):
    sesion.refresh(carta)
    assert carta.actualizada_en is not None and carta.actualizada_en.tzinfo is not None


def test_migracion_de_actualizada_en_sube_y_baja(motor):
    """Bajar hasta antes de c3a7e1f04b52 quita la columna; upgrade head la vuelve a crear con NOT NULL y rellena las filas existentes."""
    from pathlib import Path

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect

    cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    cfg.attributes["url"] = motor.url.render_as_string(hide_password=False)

    def columna():
        return {c["name"]: c for c in inspect(motor).get_columns("cartas")}.get("actualizada_en")

    assert columna() is not None
    try:
        command.downgrade(cfg, "c3a7e1f04b52-1")  # justo antes de la migración que agrega la columna
        assert columna() is None
    finally:
        command.upgrade(cfg, "head")
    c = columna()
    assert c is not None and c["nullable"] is False
