"""Adaptador de TCGdex (https://api.tcgdex.net/v2/en), fuente elegida en el ADR-006.

TCGdex republica los precios de TCGplayer en USD dentro de `pricing.tcgplayer`, con una
fecha `updated`. El listado de una expansión no trae precios, así que se pide cada carta.
"""
from urllib.parse import quote

from .cliente_http import ClienteHTTP
from .fuente import CartaFuente, ExpansionFuente, PrecioFuente

URL_TCGDEX = "https://api.tcgdex.net/v2/en"

# Claves de variante de TCGdex -> valores del enum Variante (claves de TCGplayer).
# En expansiones antiguas TCGdex distingue "unlimited"; para TCGplayer es la impresión normal.
VARIANTES = {
    "normal": "normal",
    "unlimited-normal": "normal",
    "holofoil": "holofoil",
    "unlimited-holofoil": "holofoil",
    "reverse-holofoil": "reverseHolofoil",
    "1st-edition-holofoil": "1stEditionHolofoil",
    "1st-edition-normal": "1stEditionNormal",
    "1st-edition": "1stEditionNormal",
}
CLAVES_NO_VARIANTE = {"unit", "updated"}

SUPERTIPOS = {"Pokemon": "Pokémon", "Trainer": "Trainer", "Energy": "Energy"}


def _texto(valor) -> str | None:
    if valor is None:
        return None
    valor = str(valor).strip()
    return valor or None


def traducir_expansion(datos: dict) -> ExpansionFuente:
    serie = datos.get("serie") or {}
    conteo = datos.get("cardCount") or {}
    return ExpansionFuente(
        id=datos["id"],
        nombre=datos.get("name") or datos["id"],
        serie=serie.get("name") or "",
        total_impreso=conteo.get("official"),
        fecha_lanzamiento=_texto(datos.get("releaseDate")),
        ids_cartas=[c["id"] for c in datos.get("cards") or [] if c.get("id")],
    )


def traducir_carta(datos: dict) -> CartaFuente:
    imagen = _texto(datos.get("image"))
    subtipos = [s for s in (datos.get(k) for k in ("stage", "suffix", "trainerType", "energyType")) if s]
    tcgplayer = (datos.get("pricing") or {}).get("tcgplayer") or {}

    precios, desconocidas, vistas = [], [], set()
    for clave, valores in tcgplayer.items():
        if clave in CLAVES_NO_VARIANTE or not isinstance(valores, dict):
            continue
        variante = VARIANTES.get(clave)
        if variante is None:
            desconocidas.append(clave)
            continue
        if variante in vistas:  # p. ej. holofoil y unlimited-holofoil en la misma carta
            desconocidas.append(clave)
            continue
        vistas.add(variante)
        precios.append(PrecioFuente(variante=variante, mercado=valores.get("marketPrice"),
                                    bajo=valores.get("lowPrice"), alto=valores.get("highPrice")))

    return CartaFuente(
        id=_texto(datos.get("id")),
        id_expansion=_texto((datos.get("set") or {}).get("id")),
        numero=_texto(datos.get("localId")),
        nombre=_texto(datos.get("name")),
        supertipo=SUPERTIPOS.get(datos.get("category"), _texto(datos.get("category"))),
        subtipos=subtipos,
        rareza=_texto(datos.get("rarity")),
        url_imagen_peq=f"{imagen}/low.webp" if imagen else None,
        url_imagen_gde=f"{imagen}/high.webp" if imagen else None,
        fecha_precio=_texto(tcgplayer.get("updated")),
        precios=precios,
        variantes_desconocidas=desconocidas,
        tipos=[t for t in datos.get("types") or [] if isinstance(t, str) and t],
    )


class FuenteTCGdex:
    origen_precio = "tcgplayer"

    def __init__(self, cliente: ClienteHTTP | None = None):
        self.cliente = cliente or ClienteHTTP(URL_TCGDEX)

    def obtener_expansion(self, id_expansion: str) -> ExpansionFuente:
        return traducir_expansion(self.cliente.obtener_json(f"sets/{quote(id_expansion, safe='-._~%')}"))

    def obtener_carta(self, id_carta: str) -> CartaFuente:
        return traducir_carta(self.cliente.obtener_json(f"cards/{quote(id_carta, safe='-._~%')}"))
