"""Cliente HTTP con límite de tasa y reintentos (DAS §5, etapa de extracción)."""
import json
import logging
import time
import urllib.error
import urllib.request
from typing import Callable

from .fuente import ErrorFuente, RecursoNoEncontrado

log = logging.getLogger(__name__)

ESPERAS_REINTENTO = (2, 4, 8)  # segundos; espera exponencial
CODIGOS_REINTENTABLES = {429, 500, 502, 503, 504}


class ClienteHTTP:
    def __init__(self, url_base: str, *, intervalo_minimo: float = 0.25, tiempo_espera: float = 30,
                 agente: str = "CollectaCard/0.1 (proyecto universitario TEC)",
                 dormir: Callable[[float], None] = time.sleep,
                 abrir: Callable = urllib.request.urlopen, reloj: Callable[[], float] = time.monotonic):
        self.url_base = url_base.rstrip("/") + "/"
        self.intervalo_minimo = intervalo_minimo
        self.tiempo_espera = tiempo_espera
        self.agente = agente
        self._dormir, self._abrir, self._reloj = dormir, abrir, reloj
        self._ultima_solicitud: float | None = None
        self.solicitudes = 0

    def _respetar_intervalo(self) -> None:
        if self._ultima_solicitud is not None:
            restante = self.intervalo_minimo - (self._reloj() - self._ultima_solicitud)
            if restante > 0:
                self._dormir(restante)
        self._ultima_solicitud = self._reloj()

    def obtener_json(self, ruta: str):
        url = self.url_base + ruta.lstrip("/")
        solicitud = urllib.request.Request(url, headers={"User-Agent": self.agente, "Accept": "application/json"})
        ultimo_error = ""
        for intento in range(len(ESPERAS_REINTENTO) + 1):
            self._respetar_intervalo()
            self.solicitudes += 1
            try:
                with self._abrir(solicitud, timeout=self.tiempo_espera) as respuesta:
                    return json.load(respuesta)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    raise RecursoNoEncontrado(f"404 en {ruta}") from e
                if e.code not in CODIGOS_REINTENTABLES:
                    raise ErrorFuente(f"HTTP {e.code} en {ruta}") from e
                ultimo_error = f"HTTP {e.code}"
                retry_after = e.headers.get("Retry-After") if e.headers else None
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
                ultimo_error = type(e).__name__
                retry_after = None
            if intento == len(ESPERAS_REINTENTO):
                break
            espera = ESPERAS_REINTENTO[intento]
            if retry_after and retry_after.isdigit():
                espera = max(espera, int(retry_after))
            log.warning("Fallo en %s (%s); reintento %d en %d s", ruta, ultimo_error, intento + 1, espera)
            self._dormir(espera)
        raise ErrorFuente(f"{ultimo_error} en {ruta} tras {len(ESPERAS_REINTENTO)} reintentos")
