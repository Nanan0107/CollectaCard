"""Validador y normalizador (DAS §5, etapas de transformación y validación).

Convierte las estructuras neutras de la fuente en registros listos para cargar. No accede a la red
ni a la base de datos, por lo que se prueba de forma aislada.
"""
import logging
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from app.modelos import Variante

from .fuente import CartaFuente, ExpansionFuente

log = logging.getLogger(__name__)

PRECIO_MAXIMO = Decimal("100000")
CENTAVO = Decimal("0.01")
VARIANTES_VALIDAS = {v.value for v in Variante}

# Longitudes del diccionario de datos.
LARGO = {"id_carta": 40, "id_expansion": 20, "numero": 10, "nombre": 120, "supertipo": 20, "rareza": 40}


class CartaInvalida(ValueError):
    """La carta no puede guardarse (falta un dato obligatorio o excede un largo); cuenta como fallida."""


def normalizar_busqueda(texto: str) -> str:
    """Minúsculas y sin tildes: 'Pokémon Flabébé' -> 'pokemon flabebe'."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_tildes = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " ".join(sin_tildes.lower().split())[: LARGO["nombre"]]


def convertir_fecha(texto: str | None) -> date | None:
    """Acepta 'AAAA-MM-DD', 'AAAA/MM/DD' e ISO 8601 con hora (se toma la fecha en UTC)."""
    if not texto:
        return None
    texto = texto.strip().replace("/", "-")
    try:
        if len(texto) == 10:
            return date.fromisoformat(texto)
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def convertir_precio(valor) -> Decimal | None:
    """Decimal con 2 decimales (redondeo bancario), o None si el valor no es un precio válido."""
    if valor is None or isinstance(valor, bool):
        return None
    try:
        precio = Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_EVEN)
    except (InvalidOperation, ValueError):
        return None
    if not precio.is_finite() or precio <= 0 or precio > PRECIO_MAXIMO:
        return None
    return precio


def _precio_opcional(valor) -> Decimal | None:
    # low/high son informativos: si no son válidos se guardan como nulos, sin omitir el registro.
    return convertir_precio(valor)


@dataclass
class ResultadoCarta:
    carta: dict
    precios: list[dict] = field(default_factory=list)
    omitidos: int = 0


def preparar_expansion(exp: ExpansionFuente) -> dict:
    return {
        "id_expansion": exp.id[: LARGO["id_expansion"]],
        "nombre": exp.nombre[:80],
        "serie": (exp.serie or exp.nombre)[:80],
        "total_impreso": exp.total_impreso if isinstance(exp.total_impreso, int) and 0 <= exp.total_impreso <= 32767 else None,
        "fecha_lanzamiento": convertir_fecha(exp.fecha_lanzamiento),
    }


def preparar_carta(c: CartaFuente, *, fuente: str) -> ResultadoCarta:
    """Valida una carta y sus precios. Lanza CartaInvalida si la carta no puede guardarse."""
    for campo in ("id", "nombre", "id_expansion", "numero", "supertipo"):
        if not getattr(c, campo):
            raise CartaInvalida(f"falta {campo}")
    for campo, valor in (("id_carta", c.id), ("id_expansion", c.id_expansion), ("numero", c.numero),
                         ("nombre", c.nombre), ("supertipo", c.supertipo), ("rareza", c.rareza)):
        if valor and len(valor) > LARGO[campo]:
            raise CartaInvalida(f"{campo} excede {LARGO[campo]} caracteres")

    resultado = ResultadoCarta(carta={
        "id_carta": c.id,
        "id_expansion": c.id_expansion,
        "numero": c.numero,
        "nombre": c.nombre,
        "nombre_busqueda": normalizar_busqueda(c.nombre),
        "supertipo": c.supertipo,
        "subtipos": c.subtipos or None,
        "rareza": c.rareza,
        "url_imagen_peq": c.url_imagen_peq,
        "url_imagen_gde": c.url_imagen_gde,
        "activa": True,
    })

    for clave in c.variantes_desconocidas:
        log.warning("Carta %s: variante %r no reconocida; se omite", c.id, clave)
        resultado.omitidos += 1

    if not c.precios:
        return resultado
    fecha = convertir_fecha(c.fecha_precio)
    if fecha is None:
        log.warning("Carta %s: fecha de precio inválida (%r); se omiten %d precios", c.id, c.fecha_precio, len(c.precios))
        resultado.omitidos += len(c.precios)
        return resultado

    for p in c.precios:
        mercado = convertir_precio(p.mercado)
        if p.variante not in VARIANTES_VALIDAS or mercado is None:
            log.warning("Carta %s/%s: precio de mercado inválido (%r); se omite", c.id, p.variante, p.mercado)
            resultado.omitidos += 1
            continue
        resultado.precios.append({
            "id_carta": c.id,
            "variante": p.variante,
            "fuente": fuente,
            "precio_mercado": mercado,
            "precio_bajo": _precio_opcional(p.bajo),
            "precio_alto": _precio_opcional(p.alto),
            "moneda": "USD",
            "fecha_fuente": fecha,
        })
    return resultado
