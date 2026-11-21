"""Agente Analista de Tendencias (AGT, RF-14). Implementa las fórmulas de la sección 6 del DAS.

Es descriptivo: resume cómo cambió el precio en el periodo; no predice ni recomienda comprar o vender.
La función `analizar` es pura (sin base de datos) para poder verificarla con series calculadas a mano (PU-12).
"""
import statistics
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

MIN_REGISTROS = 5
MAX_ANTIGUEDAD_DIAS = 7
UMBRAL_PCT = Decimal("5")
FACTOR_IQR = Decimal("3")
LEYENDA = "Indicador descriptivo; no es una recomendación de compra o venta."
LIMITACIONES = ("Describe el pasado; usa un único mercado (TCGplayer, USD) sin distinguir condición física; "
                "el historial comienza cuando CollectaCard empezó a capturar precios.")

_DOS = Decimal("0.01")
_UNO = Decimal("0.1")


@dataclass(frozen=True)
class Punto:
    fecha: date
    precio: Decimal


def _cuartiles(precios: list[Decimal]) -> tuple[Decimal, Decimal]:
    # Método "inclusive" (interpolación lineal entre posiciones, como la función CUARTIL de las hojas de cálculo).
    q1, _, q3 = statistics.quantiles(precios, n=4, method="inclusive")
    return q1, q3


def _redondear(valor: Decimal, paso: Decimal = _DOS) -> Decimal:
    return valor.quantize(paso, rounding=ROUND_HALF_EVEN)


def analizar(serie: list[tuple[date, Decimal]], hoy: date) -> dict:
    """Calcula la tendencia de una serie (fecha, precio) del rango pedido. Ver DAS §6."""
    puntos = sorted((Punto(f, Decimal(p)) for f, p in serie), key=lambda p: p.fecha)
    n_total = len(puntos)
    base = {"n_registros": n_total, "necesarios": MIN_REGISTROS, "leyenda": LEYENDA, "limitaciones": LIMITACIONES}

    if n_total < MIN_REGISTROS:
        return {**base, "estado": "insuficiente", "motivo": "pocos_registros",
                "mensaje": f"No hay suficientes datos para calcular la tendencia (se necesitan {MIN_REGISTROS} registros; hay {n_total})."}

    antiguedad = (hoy - puntos[-1].fecha).days
    if antiguedad > MAX_ANTIGUEDAD_DIAS:
        return {**base, "estado": "insuficiente", "motivo": "desactualizado", "antiguedad_dias": antiguedad,
                "mensaje": f"El último precio tiene {antiguedad} días; la tendencia requiere un precio de los últimos {MAX_ANTIGUEDAD_DIAS} días."}

    # 1. Valores atípicos: fuera de [Q1 - 3·IQR, Q3 + 3·IQR].
    q1, q3 = _cuartiles([p.precio for p in puntos])
    iqr = q3 - q1
    bajo, alto = q1 - FACTOR_IQR * iqr, q3 + FACTOR_IQR * iqr
    validos = [p for p in puntos if bajo <= p.precio <= alto]
    n_atipicos = n_total - len(validos)
    if len(validos) < MIN_REGISTROS:
        return {**base, "estado": "insuficiente", "motivo": "pocos_registros", "n_atipicos": n_atipicos,
                "mensaje": (f"No hay suficientes datos para calcular la tendencia (se necesitan {MIN_REGISTROS} registros; "
                            f"hay {len(validos)} tras excluir {n_atipicos} atípicos).")}

    precios = [p.precio for p in validos]
    # 2. Precio inicial y final: medianas de los tres primeros y los tres últimos.
    p_ini = statistics.median(precios[:3])
    p_fin = statistics.median(precios[-3:])
    # 3. Variación porcentual.
    variacion = (p_fin - p_ini) / p_ini * 100
    # 4. Clasificación con umbral de 5 %.
    if variacion >= UMBRAL_PCT:
        clasificacion = "al_alza"
    elif variacion <= -UMBRAL_PCT:
        clasificacion = "a_la_baja"
    else:
        clasificacion = "estable"
    # 5. Mínimo y máximo con sus fechas (el primero, si se repite).
    minimo = min(validos, key=lambda p: p.precio)
    maximo = max(validos, key=lambda p: p.precio)
    # 6. Volatilidad: coeficiente de variación con desviación estándar muestral.
    media = statistics.mean(precios)
    volatilidad = statistics.stdev(precios) / media * 100

    return {
        **base,
        "estado": "suficiente",
        "motivo": None,
        "clasificacion": clasificacion,
        "variacion_pct": float(_redondear(variacion, _UNO)),
        "precio_inicial": float(_redondear(p_ini)),
        "precio_final": float(_redondear(p_fin)),
        "minimo": {"precio": float(_redondear(minimo.precio)), "fecha": minimo.fecha.isoformat()},
        "maximo": {"precio": float(_redondear(maximo.precio)), "fecha": maximo.fecha.isoformat()},
        "volatilidad_pct": float(_redondear(volatilidad, _UNO)),
        "n_atipicos": n_atipicos,
        "n_usados": len(validos),
        "desde": validos[0].fecha.isoformat(),
        "hasta": validos[-1].fecha.isoformat(),
    }
