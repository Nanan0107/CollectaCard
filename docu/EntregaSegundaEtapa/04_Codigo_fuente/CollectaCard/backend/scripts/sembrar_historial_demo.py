"""Siembra historial de precios SINTÉTICO para la demostración del agente (RF-14).

    python -m scripts.sembrar_historial_demo [--dias 90] [--semilla 42]
    python -m scripts.sembrar_historial_demo --borrar

La fuente no entrega historial previo, así que para la demo se generan días anteriores al primer
precio real de cada carta y variante. Los datos se ligan a una ejecución ETL marcada «SINTÉTICO».
SOLO corre contra la rama `demo` de Neon: exige DEMO_DATABASE_URL, distinta de la base de producción.
"""
import argparse
import logging
import os
import random
import sys
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal
from urllib.parse import urlsplit

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import distinct_on

from app.config import normalizar_url_bd
from app.db import crear_fabrica_sesiones, crear_motor
from app.modelos import EjecucionETL, HistoricoPrecio
from app.repositorios import precios as repo_precios

log = logging.getLogger(__name__)

MARCA = "SINTÉTICO: historial generado para demostración"
DIAS_POR_DEFECTO = 90
SEMILLA_POR_DEFECTO = 42
# Casos conocidos, asignados a las primeras series (en orden por carta y variante), para probar el agente (PU-12).
PATRONES_CONOCIDOS = ("alza", "baja", "estable", "atipico")


class ErrorDemo(Exception):
    """La siembra se rechazó (URL no válida); no se tocó ninguna base de datos."""


def _destino(url: str) -> tuple:
    """Identifica la base (host sin '-pooler', puerto y nombre) para detectar que dos URL apuntan a la misma."""
    p = urlsplit(normalizar_url_bd(url))
    host = (p.hostname or "").replace("-pooler", "")
    return host, p.port or 5432, p.path.lstrip("/")


def url_demo(entorno=os.environ) -> str:
    """DEMO_DATABASE_URL es obligatoria y no puede apuntar a la base de DATABASE_URL ni de DATABASE_URL_DIRECTA."""
    url = entorno.get("DEMO_DATABASE_URL")
    if not url:
        raise ErrorDemo("Falta DEMO_DATABASE_URL: la siembra solo se permite sobre la rama demo de Neon.")
    for nombre in ("DATABASE_URL", "DATABASE_URL_DIRECTA"):
        otra = entorno.get(nombre)
        if otra and _destino(otra) == _destino(url):
            raise ErrorDemo(f"DEMO_DATABASE_URL apunta a la misma base que {nombre}; se rechaza la siembra.")
    return normalizar_url_bd(url)


def _centavos(valor: float | Decimal) -> Decimal:
    return max(Decimal("0.01"), Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def generar_serie(rng: random.Random, precio_ancla: Decimal, dias: int, patron: str) -> list[Decimal]:
    """Precios de los `dias` días anteriores al ancla, del más reciente (k=1) al más antiguo (k=dias).

    Se camina hacia atrás desde el precio real: p(k) = p(k-1) / (1 + r), con r el cambio diario hacia adelante.
    """
    precios, actual = [], float(precio_ancla)
    for k in range(1, dias + 1):
        if patron == "alza":
            r = rng.uniform(-0.005, 0.02)    # hacia adelante sube en promedio: antes era más barata
        elif patron == "baja":
            r = rng.uniform(-0.02, 0.005)
        elif patron in ("estable", "atipico"):
            r = rng.uniform(-0.004, 0.004)
        else:
            r = rng.uniform(-0.03, 0.03)
        actual = max(0.01, actual / (1 + r))
        valor = actual * 4 if patron == "atipico" and k == dias // 2 else actual  # un único día atípico
        precios.append(_centavos(valor))
    return precios


def _ids_sinteticos(sesion) -> list[int]:
    return list(sesion.scalars(select(EjecucionETL.id_ejecucion).where(EjecucionETL.mensaje_error == MARCA)))


def sembrar(fabrica, dias: int = DIAS_POR_DEFECTO, semilla: int = SEMILLA_POR_DEFECTO,
            ahora: datetime | None = None) -> dict:
    """Crea (o reutiliza) la ejecución sintética e inserta el historial. Es idempotente."""
    ahora = ahora or datetime.now(UTC)
    with fabrica() as s, s.begin():
        sinteticos = _ids_sinteticos(s)
        # Primer precio real de cada carta, variante y fuente: el historial sintético termina el día anterior.
        reales = s.execute(
            select(HistoricoPrecio.id_carta, HistoricoPrecio.variante, HistoricoPrecio.fuente,
                   HistoricoPrecio.precio_mercado, HistoricoPrecio.fecha_fuente)
            .where(HistoricoPrecio.id_ejecucion.not_in(sinteticos))
            .ext(distinct_on(HistoricoPrecio.id_carta, HistoricoPrecio.variante, HistoricoPrecio.fuente))
            .order_by(HistoricoPrecio.id_carta, HistoricoPrecio.variante, HistoricoPrecio.fuente,
                      HistoricoPrecio.fecha_fuente)
        ).all()
        if not reales:
            raise ErrorDemo("No hay precios reales: ejecute primero el ETL en la rama demo.")
        if sinteticos:
            id_ejecucion = sinteticos[0]
        else:
            e = EjecucionETL(inicio=ahora, fin=ahora, estado="exitosa", mensaje_error=MARCA)
            s.add(e)
            s.flush()
            id_ejecucion = e.id_ejecucion

        filas = []
        for i, (id_carta, variante, fuente, precio, primera) in enumerate(reales):
            patron = PATRONES_CONOCIDOS[i] if i < len(PATRONES_CONOCIDOS) else "aleatoria"
            rng = random.Random(f"{semilla}:{id_carta}:{getattr(variante, 'value', variante)}")
            for k, valor in enumerate(generar_serie(rng, precio, dias, patron), start=1):
                filas.append({
                    "id_carta": id_carta, "variante": variante, "fuente": fuente, "moneda": "USD",
                    "precio_mercado": valor, "precio_bajo": _centavos(valor * Decimal("0.9")),
                    "precio_alto": _centavos(valor * Decimal("1.1")), "fecha_fuente": primera - timedelta(days=k),
                })
        insertadas = repo_precios.insertar_precios(s, filas, id_ejecucion)
    return {"id_ejecucion": id_ejecucion, "series": len(reales), "insertadas": insertadas}


def borrar(fabrica) -> dict:
    """Elimina los precios sintéticos y luego sus ejecuciones; no toca nada real."""
    with fabrica() as s, s.begin():
        ids = _ids_sinteticos(s)
        if not ids:
            return {"precios": 0, "ejecuciones": 0}
        precios = s.execute(delete(HistoricoPrecio).where(HistoricoPrecio.id_ejecucion.in_(ids))).rowcount
        ejecuciones = s.execute(delete(EjecucionETL).where(EjecucionETL.id_ejecucion.in_(ids))).rowcount
    return {"precios": precios, "ejecuciones": ejecuciones}


def main(argv=None, entorno=os.environ) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Siembra historial sintético en la rama demo de Neon.")
    parser.add_argument("--dias", type=int, default=DIAS_POR_DEFECTO, help="Días hacia atrás (90 por defecto).")
    parser.add_argument("--semilla", type=int, default=SEMILLA_POR_DEFECTO)
    parser.add_argument("--borrar", action="store_true", help="Elimina el historial sintético y su ejecución.")
    args = parser.parse_args(argv)
    if args.dias < 1:
        parser.error("--dias debe ser al menos 1")
    try:
        url = url_demo(entorno)
        fabrica = crear_fabrica_sesiones(crear_motor(url))
        resultado = borrar(fabrica) if args.borrar else sembrar(fabrica, args.dias, args.semilla)
    except ErrorDemo as e:
        log.error("%s", e)
        return 1
    log.info("Listo: %s", resultado)
    return 0


if __name__ == "__main__":
    sys.exit(main())
