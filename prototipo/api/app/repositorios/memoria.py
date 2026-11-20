"""Repositorio en memoria sobre datos_ejemplo. Se reemplazará por SQLAlchemy."""
import unicodedata

from ..datos_ejemplo import CARTAS


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower().strip()


class RepositorioCartasMemoria:
    def todas(self) -> list[dict]:
        return list(CARTAS)

    def por_id(self, carta_id: str) -> dict | None:
        return next((c for c in CARTAS if c["id"] == carta_id), None)
