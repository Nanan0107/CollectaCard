"""Normalización de texto compartida por el ETL (al guardar) y la API (al buscar), para que coincidan."""
import unicodedata

LARGO_NOMBRE = 120


def normalizar_busqueda(texto: str) -> str:
    """Minúsculas y sin tildes: 'Pokémon Flabébé' -> 'pokemon flabebe'."""
    descompuesto = unicodedata.normalize("NFKD", texto or "")
    sin_tildes = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " ".join(sin_tildes.lower().split())[:LARGO_NOMBRE]
