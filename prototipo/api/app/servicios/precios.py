"""Precios e Historial (PRE): RF-03, RF-06, RF-07, RF-13.

TODO: leer el historial real desde RepositorioPrecios. Mientras tanto se genera
una serie determinista de ejemplo que termina en el último precio.
"""
import random
from datetime import date, timedelta

DIAS = {"7": 7, "30": 30, "90": 90, "todo": 365}


def historial(carta: dict, variante: str | None, rango: str) -> dict | None:
    v = next((x for x in carta["variantes"] if x["nombre"] == variante), carta["variantes"][0]) if variante else carta["variantes"][0]
    if variante and v["nombre"] != variante:
        return None
    if v["precio"] is None:
        return {"variante": v["nombre"], "moneda": "USD", "puntos": []}
    rnd = random.Random(f"{carta['id']}|{v['nombre']}")
    precio = float(v["precio"])
    hoy = date.today()
    puntos = []
    for i in range(DIAS[rango]):
        puntos.append({"fecha": (hoy - timedelta(days=i)).isoformat(), "precio": round(precio, 2)})
        precio = max(0.1, precio / (1 + (rnd.random() - 0.45) * 0.04))
    puntos.reverse()
    return {"variante": v["nombre"], "moneda": "USD", "fuente": "TCGplayer vía Pokémon TCG API", "puntos": puntos}
