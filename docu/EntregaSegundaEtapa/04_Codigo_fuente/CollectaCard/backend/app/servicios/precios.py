"""Precios e Historial (PRE: RF-03, RF-06, RF-07, RF-13) y acceso del Agente (AGT: RF-14)."""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.agente.analista import analizar
from app.errores import ErrorApi
from app.repositorios import catalogo as repo_catalogo
from app.repositorios import precios as repo_precios

from .catalogo import hoy
from .presentacion import ETIQUETAS_VARIANTE, FUENTE, MONEDA, ORDEN_VARIANTES, clave_variante

DIAS_RANGO = {"7": 7, "30": 30, "90": 90, "todo": None}


def _resolver(sesion: Session, id_carta: str, variante: str | None) -> str:
    """Valida la carta y elige la variante: la pedida o, por defecto, la de precio más reciente (RF-03)."""
    if not repo_catalogo.por_id(sesion, id_carta):
        raise ErrorApi("NO_ENCONTRADA", "No encontramos esa carta.", 404)
    ultimos = repo_precios.ultimos_por_variante(sesion, [id_carta]).get(id_carta, [])
    disponibles = {getattr(p.variante, "value", p.variante): p for p in ultimos}
    if variante:
        clave = clave_variante(variante)
        if clave is None:
            raise ErrorApi("VARIANTE_INVALIDA", "Esa variante no existe.", 400, {"variante": ["Variante no válida."]})
        return clave
    if not disponibles:
        return "normal"
    return max(disponibles, key=lambda k: (disponibles[k].fecha_fuente, -ORDEN_VARIANTES.index(k)))


def _desde(rango: str):
    dias = DIAS_RANGO[rango]
    return None if dias is None else hoy() - timedelta(days=dias)


def historial(sesion: Session, id_carta: str, variante: str | None, rango: str) -> dict:
    clave = _resolver(sesion, id_carta, variante)
    serie = repo_precios.historial(sesion, id_carta, clave, _desde(rango))
    return {
        "variante": clave,
        "nombreVariante": ETIQUETAS_VARIANTE[clave],
        "rango": rango,
        "moneda": MONEDA,
        "fuente": FUENTE,
        "puntos": [{"fecha": f.isoformat(), "precio": float(p)} for f, p in serie],
    }


def tendencia(sesion: Session, id_carta: str, variante: str | None, rango: str) -> dict:
    clave = _resolver(sesion, id_carta, variante)
    serie = repo_precios.historial(sesion, id_carta, clave, _desde(rango))
    return {"variante": clave, "nombreVariante": ETIQUETAS_VARIANTE[clave], "rango": rango, **analizar(serie, hoy())}
