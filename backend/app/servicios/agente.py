"""Servicio del Asistente (AGT-IA, RF-18): conecta el agente Gemini con los servicios existentes.

Controles: herramientas en lista blanca con argumentos validados por los mismos esquemas de la API, colección siempre
del usuario de la sesión (nunca un id que diga el modelo), sin escrituras (solo propuestas que el usuario confirma),
límite por usuario, errores de Gemini traducidos y un registro de cada consulta sin texto ni datos personales.
"""
import json
import logging
import time
from collections import defaultdict, deque

import httpx
from google.genai import errors, types
from marshmallow import ValidationError
from sqlalchemy.orm import Session

from app.agente.analista import LEYENDA
from app.agente.asistente import HERRAMIENTAS, INSTRUCCION, conversar as bucle
from app.errores import ErrorApi
from app.esquemas import AgregarElementoSchema, BusquedaSchema, RangoSchema
from app.texto import normalizar_busqueda

from . import catalogo, coleccion, precios
from .presentacion import ETIQUETAS_VARIANTE, clave_variante

log = logging.getLogger("agente")

MAX_POR_MINUTO = 6
MAX_CARTAS = 6
MAX_ELEMENTOS_COLECCION = 40
# shortcut: contador en memoria por proceso (gunicorn tiene 3 workers: el tope real es hasta 3×); si se escala, moverlo a la BD o Redis.
_mensajes: dict[int, deque] = defaultdict(deque)


def _limitar(id_usuario: int, ahora: float | None = None) -> None:
    ahora = time.monotonic() if ahora is None else ahora
    marcas = _mensajes[id_usuario]
    while marcas and ahora - marcas[0] >= 60:
        marcas.popleft()
    if len(marcas) >= MAX_POR_MINUTO:
        espera = int(60 - (ahora - marcas[0])) + 1
        raise ErrorApi("AGENTE_OCUPADO", f"Enviaste muchos mensajes seguidos. Intenta de nuevo en {espera} s.", 429,
                       cabeceras={"Retry-After": str(espera)})
    marcas.append(ahora)


def _resumen_carta(c: dict) -> dict:
    """Lo mínimo que necesita el modelo (ahorra tokens de la cuota gratuita)."""
    return {"id": c["id"], "nombre": c["nombre"], "expansion": c["expansion"], "numero": c["numero"], "rareza": c["rareza"],
            "variantes": [{k: v[k] for k in ("clave", "nombre", "precio", "fecha")} for v in c["variantes"]]}


class _Despachador:
    """Ejecuta las herramientas que pide el modelo y guarda las cartas y acciones que verá la interfaz."""

    def __init__(self, sesion: Session, id_usuario: int):
        self.sesion, self.id_usuario = sesion, id_usuario
        self.cartas: dict[str, dict] = {}
        self.acciones: list[dict] = []

    def __call__(self, nombre: str, args: dict) -> dict:
        try:
            return getattr(self, nombre)(args)
        except ErrorApi as e:  # el modelo recibe el error y puede explicarlo o corregir la llamada
            return {"error": e.mensaje}
        except ValidationError as e:
            return {"error": "Argumentos no válidos.", "detalle": e.messages}

    def _mostrar(self, carta: dict) -> None:
        if len(self.cartas) < MAX_CARTAS:
            self.cartas.setdefault(carta["id"], carta)

    def _carta(self, args: dict) -> dict:
        carta_id = str(args.get("carta_id", "")).strip()
        if not 1 <= len(carta_id) <= 40:
            raise ErrorApi("ENTRADA_INVALIDA", "Id de carta no válido.")
        carta = catalogo.detalle(self.sesion, carta_id)
        self._mostrar(carta)
        return carta

    def _expansion(self, nombre: str) -> str:
        """El modelo suele abreviar ("Base" por "Base Set"): se resuelve contra las expansiones reales del catálogo."""
        buscado = normalizar_busqueda(nombre)
        nombres = catalogo.filtros(self.sesion)["expansiones"]
        encontrada = next((n for n in nombres if normalizar_busqueda(n) == buscado), None) \
            or next((n for n in nombres if buscado in normalizar_busqueda(n)), None)
        if encontrada is None:
            raise ErrorApi("ENTRADA_INVALIDA", f"Expansión desconocida. Disponibles: {', '.join(nombres)}.")
        return encontrada

    def buscar_cartas(self, args: dict) -> dict:
        args = {k: args[k] for k in ("q", "expansion", "tipo", "orden") if args.get(k)}
        if "expansion" in args:
            args["expansion"] = self._expansion(str(args["expansion"]))
        filtros = BusquedaSchema().load(args)
        r = catalogo.buscar(self.sesion, **filtros)
        primeras = r["resultados"][:5]
        for c in primeras:
            self._mostrar(c)
        return {"total": r["total"], "resultados": [_resumen_carta(c) for c in primeras], "sugerencia": r["sugerencia"]}

    def detalle_carta(self, args: dict) -> dict:
        return _resumen_carta(self._carta(args))

    def tendencia_precio(self, args: dict) -> dict:
        rango = RangoSchema().load({k: args[k] for k in ("variante", "rango") if args.get(k)})
        self._carta(args)
        return {"fuente": "TCGplayer, vía TCGdex", "moneda": "USD",
                **precios.tendencia(self.sesion, args["carta_id"].strip(), **rango)}

    def resumen_coleccion(self, _args: dict) -> dict:
        datos = coleccion.listar(self.sesion, self.id_usuario)
        elementos = sorted(datos["elementos"], key=lambda e: e["valor"] or 0, reverse=True)
        return {"resumen": datos["resumen"], "elementos": [
            {"cartaId": e["cartaId"], "nombre": e["carta"]["nombre"], "expansion": e["carta"]["expansion"],
             "variante": e["claveVariante"], "cantidad": e["cantidad"], "precio": e["precio"], "fecha": e["fecha"],
             "valor": e["valor"]} for e in elementos[:MAX_ELEMENTOS_COLECCION]]}

    def proponer_agregar(self, args: dict) -> dict:
        datos = AgregarElementoSchema().load({"cartaId": args.get("carta_id"), "variante": args.get("variante"),
                                              "cantidad": args.get("cantidad", 1)})
        clave = clave_variante(datos["variante"])
        if clave is None:
            raise ErrorApi("ENTRADA_INVALIDA", f"Variante no válida. Opciones: {', '.join(ETIQUETAS_VARIANTE)}.")
        carta = self._carta({"carta_id": datos["cartaId"]})
        accion = {"tipo": "agregar", "cartaId": carta["id"], "nombre": carta["nombre"], "variante": clave,
                  "nombreVariante": ETIQUETAS_VARIANTE[clave], "cantidad": datos["cantidad"]}
        if accion not in self.acciones:
            self.acciones.append(accion)
        return {"propuesta": "Registrada. El usuario debe confirmarla con el botón que aparece en pantalla."}


def _generador(cliente, modelo: str):
    configuracion = {
        True: types.GenerateContentConfig(system_instruction=INSTRUCCION, tools=[HERRAMIENTAS], temperature=0.2,
                                          automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)),
        False: types.GenerateContentConfig(system_instruction=INSTRUCCION, temperature=0.2),
    }
    return lambda contenidos, con_herramientas: cliente.models.generate_content(
        model=modelo, contents=contenidos, config=configuracion[con_herramientas])


def conversar(sesion: Session, cliente, modelo: str, id_usuario: int, mensaje: str, historial: list[dict]) -> dict:
    if cliente is None:
        raise ErrorApi("AGENTE_NO_CONFIGURADO", "El asistente no está disponible en este momento.", 503)
    _limitar(id_usuario)
    despachar = _Despachador(sesion, id_usuario)
    inicio = time.monotonic()
    registro = {"evento": "consulta_agente", "modelo": modelo, "turnos_historial": len(historial)}
    try:
        resultado = bucle(_generador(cliente, modelo), despachar, mensaje, historial)
    except errors.APIError as e:
        registro.update(estado="error_gemini", codigo=e.code)
        if e.code == 429:
            raise ErrorApi("AGENTE_OCUPADO", "El asistente alcanzó su límite de uso gratuito. Intenta de nuevo en un minuto.",
                           429, cabeceras={"Retry-After": "60"}) from e
        raise ErrorApi("AGENTE_NO_DISPONIBLE", "El asistente no está disponible en este momento. Intenta más tarde.", 503) from e
    except httpx.HTTPError as e:  # sin red o tiempo de espera agotado
        registro.update(estado="sin_conexion")
        raise ErrorApi("AGENTE_NO_DISPONIBLE", "El asistente no está disponible en este momento. Intenta más tarde.", 503) from e
    else:
        registro.update(estado="ok", herramientas=resultado["herramientas"], rondas=resultado["rondas"],
                        tokens=resultado["tokens"], cartas=len(despachar.cartas), acciones=len(despachar.acciones))
    finally:
        registro["latencia_ms"] = int((time.monotonic() - inicio) * 1000)
        log.info(json.dumps(registro, ensure_ascii=False))
    return {
        "texto": resultado["texto"],
        "cartas": list(despachar.cartas.values()),
        "acciones": despachar.acciones,
        "herramientas": resultado["herramientas"],
        "leyenda": LEYENDA,
    }
