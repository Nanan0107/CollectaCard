"""Traducción de los datos almacenados al formato JSON que consume el frontend.

Mantener esta traducción en un solo lugar evita que los controladores conozcan los modelos.
"""
from datetime import date

from app.modelos import Carta, Expansion, HistoricoPrecio

FUENTE = "TCGplayer, vía TCGdex"
MONEDA = "USD"

# Clave del enum (valor guardado) -> nombre que ve el usuario.
ETIQUETAS_VARIANTE = {
    "normal": "Normal",
    "holofoil": "Holofoil",
    "reverseHolofoil": "Reverse Holofoil",
    "1stEditionHolofoil": "1st Edition Holofoil",
    "1stEditionNormal": "1st Edition Normal",
}
ORDEN_VARIANTES = list(ETIQUETAS_VARIANTE)
_POR_ETIQUETA = {v.lower(): k for k, v in ETIQUETAS_VARIANTE.items()}
_POR_CLAVE = {k.lower(): k for k in ETIQUETAS_VARIANTE}

# Supertipo guardado (como lo publica la fuente) <-> nombre en español (RF-04).
SUPERTIPOS_ES = {"Pokémon": "Pokémon", "Trainer": "Entrenador", "Energy": "Energía"}
SUPERTIPOS_BD = {v: k for k, v in SUPERTIPOS_ES.items()}

# Tipos de energía de la fuente -> español (chips de la interfaz).
TIPOS_ES = {
    "Grass": "Planta", "Fire": "Fuego", "Water": "Agua", "Lightning": "Eléctrico", "Psychic": "Psíquico",
    "Fighting": "Lucha", "Darkness": "Oscuro", "Metal": "Metal", "Fairy": "Hada", "Dragon": "Dragón",
    "Colorless": "Incoloro",
}


def clave_variante(texto: str | None) -> str | None:
    """Acepta la clave (holofoil) o el nombre visible (Holofoil); None si no es una variante conocida."""
    if not texto:
        return None
    t = texto.strip().lower()
    return _POR_CLAVE.get(t) or _POR_ETIQUETA.get(t)


def _valor(enum_o_texto) -> str:
    return getattr(enum_o_texto, "value", enum_o_texto)


def variante_json(clave: str, precio: HistoricoPrecio | None, hoy: date) -> dict:
    return {
        "clave": clave,
        "nombre": ETIQUETAS_VARIANTE.get(clave, clave),
        "precio": float(precio.precio_mercado) if precio else None,
        "fecha": precio.fecha_fuente.isoformat() if precio else None,
        "actualizadoHaceDias": (hoy - precio.fecha_fuente).days if precio else None,
    }


def numero_visible(carta: Carta, expansion: Expansion) -> str:
    return f"{carta.numero}/{expansion.total_impreso}" if expansion.total_impreso else carta.numero


def carta_json(carta: Carta, expansion: Expansion, precios: list[HistoricoPrecio], hoy: date) -> dict:
    por_variante = {_valor(p.variante): p for p in precios}
    claves = sorted(por_variante, key=lambda k: ORDEN_VARIANTES.index(k) if k in ORDEN_VARIANTES else 99)
    # Sin ningún precio registrado: se informa una variante sin precio (escenario E2 de RF-09).
    variantes = [variante_json(k, por_variante[k], hoy) for k in claves] or [variante_json("normal", None, hoy)]
    tipos = [TIPOS_ES.get(t, t) for t in (carta.tipos or [])]
    return {
        "id": carta.id_carta,
        "nombre": carta.nombre,
        "expansion": expansion.nombre,
        "idExpansion": expansion.id_expansion,
        "serie": expansion.serie,
        "numero": numero_visible(carta, expansion),
        "rareza": carta.rareza or "Sin rareza",
        "tipo": tipos[0] if tipos else None,
        "tipos": tipos,
        "supertipo": SUPERTIPOS_ES.get(carta.supertipo, carta.supertipo),
        "subtipo": ", ".join(carta.subtipos or []),
        "lanzamiento": expansion.fecha_lanzamiento.isoformat() if expansion.fecha_lanzamiento else None,
        "imagen": {"chica": carta.url_imagen_peq, "grande": carta.url_imagen_gde},
        "activa": carta.activa,
        "variantes": variantes,
        "fuente": FUENTE,
        "moneda": MONEDA,
    }
