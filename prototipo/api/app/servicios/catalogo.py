"""Servicio de Catálogo (CAT): RF-01, RF-02, RF-04, RF-05."""
import re

from ..repositorios.memoria import RepositorioCartasMemoria, normalizar
from ..datos_ejemplo import imagenes

POR_PAGINA = 12
_repo = RepositorioCartasMemoria()


def _precio_principal(carta: dict) -> float:
    v = next((v for v in carta["variantes"] if v["precio"] is not None), None)
    return float(v["precio"]) if v else -1.0


def buscar(q: str, expansion: str, rareza: str, tipo: str, orden: str, pagina: int) -> dict:
    cartas = _repo.todas()
    q = q.strip()
    if q:
        if re.fullmatch(r"\d{1,3}\s*/\s*\d{1,3}", q):
            objetivo = q.replace(" ", "")
            cartas = [c for c in cartas if c["numero"] == objetivo or c["numero"].split("/")[0] == objetivo.split("/")[0]]
        else:
            nq = normalizar(q)
            cartas = [c for c in cartas if nq in normalizar(c["nombre"]) or nq in normalizar(c["rareza"])]
    if expansion:
        cartas = [c for c in cartas if c["expansion"] == expansion]
    if rareza:
        cartas = [c for c in cartas if c["rareza"] == rareza]
    if tipo:
        cartas = [c for c in cartas if c["supertipo"] == tipo]

    claves = {
        "nombre-asc": (lambda c: (normalizar(c["nombre"]), c["lanzamiento"]), False),
        "nombre-desc": (lambda c: normalizar(c["nombre"]), True),
        "precio-asc": (_precio_principal, False),
        "precio-desc": (_precio_principal, True),
        "lanzamiento-desc": (lambda c: c["lanzamiento"], True),
    }
    clave, inverso = claves[orden]
    cartas.sort(key=clave, reverse=inverso)

    total = len(cartas)
    inicio = (pagina - 1) * POR_PAGINA
    return {
        "resultados": [resumen(c) for c in cartas[inicio : inicio + POR_PAGINA]],
        "total": total,
        "pagina": pagina,
        "por_pagina": POR_PAGINA,
    }


def resumen(carta: dict) -> dict:
    return {**carta, "imagenes": imagenes(carta["id"])}


def detalle(carta_id: str) -> dict | None:
    carta = _repo.por_id(carta_id)
    return resumen(carta) if carta else None
