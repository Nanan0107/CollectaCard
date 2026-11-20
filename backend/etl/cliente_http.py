"""Cliente HTTP con límite de tasa adaptativo y reintentos (DAS §5, etapa de extracción)."""
import json
import logging
import random
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Callable

from .fuente import ErrorFuente, RecursoNoEncontrado

log = logging.getLogger(__name__)

ESPERAS_REINTENTO = (2, 4, 8)  # segundos; espera exponencial
CODIGOS_REINTENTABLES = {429, 500, 502, 503, 504}
TOPE_RETRY_AFTER = 60  # s; una espera mayor pedida por la fuente se trata como fallo
INTERVALO_MAXIMO = 5.0  # s; techo del intervalo adaptativo
RACHA_PARA_RECUPERAR = 50  # respuestas correctas seguidas para reducir el intervalo
JITTER = 0.2  # ±20 % en las esperas de reintento
AGENTE = "CollectaCard-ETL/1.0 (+https://github.com/Nanan0107/CollectaCard)"


def segundos_retry_after(valor: str | None, ahora: Callable[[], datetime] = lambda: datetime.now(UTC)) -> float | None:
    """Interpreta Retry-After en segundos o como fecha HTTP; None si falta o no es válido."""
    if not valor:
        return None
    valor = valor.strip()
    if valor.isdigit():
        return float(valor)
    try:
        fecha = parsedate_to_datetime(valor)
    except (TypeError, ValueError):
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=UTC)
    return max(0.0, (fecha - ahora()).total_seconds())


class ClienteHTTP:
    def __init__(self, url_base: str, *, intervalo_minimo: float = 0.25, tiempo_espera: float = 30,
                 agente: str = AGENTE,
                 dormir: Callable[[float], None] = time.sleep,
                 abrir: Callable = urllib.request.urlopen, reloj: Callable[[], float] = time.monotonic,
                 aleatorio: Callable[[], float] = random.random,
                 ahora: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self.url_base = url_base.rstrip("/") + "/"
        self.intervalo_minimo = intervalo_minimo
        self.intervalo_actual = intervalo_minimo  # crece tras un 429 y vuelve a intervalo_minimo con la calma
        self.tiempo_espera = tiempo_espera
        self.agente = agente
        self._dormir, self._abrir, self._reloj = dormir, abrir, reloj
        self._aleatorio, self._ahora = aleatorio, ahora
        self._ultima_solicitud: float | None = None
        self._racha_correctas = 0
        # Métricas para el resumen de la ejecución.
        self.solicitudes = 0
        self.reintentos = 0
        self.respuestas_429 = 0

    def _respetar_intervalo(self) -> None:
        if self._ultima_solicitud is not None:
            restante = self.intervalo_actual - (self._reloj() - self._ultima_solicitud)
            if restante > 0:
                self._dormir(restante)
        self._ultima_solicitud = self._reloj()

    def _registrar_429(self) -> None:
        self.respuestas_429 += 1
        self._racha_correctas = 0
        tope = max(INTERVALO_MAXIMO, self.intervalo_minimo)
        self.intervalo_actual = min(self.intervalo_actual * 2, tope)

    def _registrar_correcta(self) -> None:
        self._racha_correctas += 1
        if self._racha_correctas >= RACHA_PARA_RECUPERAR and self.intervalo_actual > self.intervalo_minimo:
            self.intervalo_actual = max(self.intervalo_minimo, self.intervalo_actual / 2)
            self._racha_correctas = 0

    def _con_jitter(self, segundos: float) -> float:
        return segundos * (1 + (self._aleatorio() * 2 - 1) * JITTER)

    def obtener_json(self, ruta: str):
        url = self.url_base + ruta.lstrip("/")
        solicitud = urllib.request.Request(url, headers={"User-Agent": self.agente, "Accept": "application/json"})
        ultimo_error = ""
        for intento in range(len(ESPERAS_REINTENTO) + 1):
            self._respetar_intervalo()
            self.solicitudes += 1
            if intento:
                self.reintentos += 1
            retry_after = None
            try:
                with self._abrir(solicitud, timeout=self.tiempo_espera) as respuesta:
                    datos = json.load(respuesta)
                self._registrar_correcta()
                return datos
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    raise RecursoNoEncontrado(f"404 en {ruta}") from e
                if e.code not in CODIGOS_REINTENTABLES:
                    raise ErrorFuente(f"HTTP {e.code} en {ruta}") from e
                ultimo_error = f"HTTP {e.code}"
                if e.code == 429:
                    self._registrar_429()
                retry_after = segundos_retry_after(e.headers.get("Retry-After") if e.headers else None, self._ahora)
                if retry_after is not None and retry_after > TOPE_RETRY_AFTER:
                    raise ErrorFuente(
                        f"{ultimo_error} en {ruta}: la fuente pide esperar {retry_after:.0f} s (tope {TOPE_RETRY_AFTER} s)"
                    ) from e
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
                ultimo_error = type(e).__name__
            if intento == len(ESPERAS_REINTENTO):
                break
            espera = self._con_jitter(ESPERAS_REINTENTO[intento])
            if retry_after is not None:
                espera = max(espera, retry_after)  # el valor de la fuente se respeta sin jitter
            log.warning("Fallo en %s (%s); reintento %d en %.1f s", ruta, ultimo_error, intento + 1, espera)
            self._dormir(espera)
        raise ErrorFuente(f"{ultimo_error} en {ruta} tras {len(ESPERAS_REINTENTO)} reintentos")
