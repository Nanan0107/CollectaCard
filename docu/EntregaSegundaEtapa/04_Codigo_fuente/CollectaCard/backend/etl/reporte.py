"""Reporte del ETL: python -m etl.reporte >> $GITHUB_STEP_SUMMARY

Imprime en Markdown la última ejecución, la última exitosa, la frescura de precios (RNF-17) y el
conteo de filas. Si la frescura es menor que 95 % emite una advertencia de GitHub Actions; nunca
hace fallar el job por eso.
"""
import sys
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.config import url_bd
from app.db import crear_fabrica_sesiones, crear_motor
from app.modelos import Carta, EjecucionETL, Expansion, HistoricoPrecio
from app.repositorios import ejecuciones, precios

from .actualizar import esperar_bd

UMBRAL_FRESCURA = 95.0  # RNF-17


def _linea_ejecucion(titulo: str, e: EjecucionETL | None) -> str:
    if e is None:
        return f"- **{titulo}:** ninguna"
    fin = e.fin.strftime("%Y-%m-%d %H:%M UTC") if e.fin else "en curso"
    detalle = f"; {e.mensaje_error}" if e.mensaje_error else ""
    return (f"- **{titulo}:** #{e.id_ejecucion}, {e.estado}, fin {fin} — {e.procesadas} procesadas, "
            f"{e.insertadas} precios nuevos, {e.omitidas} omitidos, {e.fallidas} fallidas{detalle}")


def construir_reporte(sesion, ahora: datetime) -> tuple[str, float | None]:
    ultima = sesion.scalars(select(EjecucionETL).order_by(EjecucionETL.id_ejecucion.desc()).limit(1)).first()
    exitosa = ejecuciones.ultima_exitosa(sesion)
    fresca = precios.frescura(sesion, ahora)
    conteos = {nombre: sesion.scalar(select(func.count()).select_from(modelo))
               for nombre, modelo in (("Expansiones", Expansion), ("Cartas", Carta), ("Precios", HistoricoPrecio))}
    texto = "\n".join([
        "## Reporte del ETL",
        _linea_ejecucion("Última ejecución", ultima),
        _linea_ejecucion("Última exitosa", exitosa),
        f"- **Frescura de precios (≤ 48 h):** {'sin datos' if fresca is None else f'{fresca} %'} (meta RNF-17: ≥ {UMBRAL_FRESCURA:.0f} %)",
        "",
        "| Tabla | Filas |", "|---|---|",
        *[f"| {n} | {c} |" for n, c in conteos.items()],
    ])
    return texto, fresca


def main() -> int:
    motor = crear_motor(url_bd())
    if not esperar_bd(motor):
        return 1
    fabrica = crear_fabrica_sesiones(motor)
    ahora = datetime.now(UTC)
    with fabrica() as s:
        texto, fresca = construir_reporte(s, ahora)
    print(texto)
    if fresca is not None and fresca < UMBRAL_FRESCURA:
        print(f"::warning title=Frescura de precios::{fresca} % de las cartas tiene precio de 48 h o menos "
              f"(meta {UMBRAL_FRESCURA:.0f} %)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
