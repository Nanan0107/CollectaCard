"""Servicio de Colección (COL): RF-15, RF-16, RF-17. Siempre opera sobre el usuario de la sesión (RNF-19)."""
from decimal import Decimal

from sqlalchemy.orm import Session

from app.errores import ErrorApi
from app.repositorios import catalogo as repo_catalogo
from app.repositorios import coleccion as repo_coleccion
from app.repositorios import precios as repo_precios

from .catalogo import hoy
from .presentacion import ETIQUETAS_VARIANTE, carta_json, clave_variante

MAXIMO = 999


def _id_elemento(id_carta: str, variante: str) -> str:
    return f"{id_carta}~{variante}"


def listar(sesion: Session, id_usuario: int) -> dict:
    """RF-16: valor de cada elemento = cantidad × último precio de su variante; el total omite los que no tienen precio."""
    items = repo_coleccion.listar(sesion, id_usuario)
    ids = list({i.id_carta for i in items})
    cartas = repo_catalogo.por_ids(sesion, ids)
    precios = repo_precios.ultimos_por_variante(sesion, ids)
    dia = hoy()

    elementos, total, sin_precio = [], Decimal("0"), 0
    for item in items:
        clave = getattr(item.variante, "value", item.variante)
        carta, expansion = cartas[item.id_carta]
        ultimo = next((p for p in precios.get(item.id_carta, []) if getattr(p.variante, "value", p.variante) == clave), None)
        valor = ultimo.precio_mercado * item.cantidad if ultimo else None
        if valor is None:
            sin_precio += item.cantidad
        else:
            total += valor
        elementos.append({
            "id": _id_elemento(item.id_carta, clave),
            "cartaId": item.id_carta,
            "variante": ETIQUETAS_VARIANTE[clave],
            "claveVariante": clave,
            "cantidad": item.cantidad,
            "carta": carta_json(carta, expansion, precios.get(item.id_carta, []), dia),
            "precio": float(ultimo.precio_mercado) if ultimo else None,
            "fecha": ultimo.fecha_fuente.isoformat() if ultimo else None,
            "antiguedadDias": (dia - ultimo.fecha_fuente).days if ultimo else None,
            "valor": float(valor) if valor is not None else None,
        })
    return {
        "elementos": elementos,
        "resumen": {
            "elementos": len(elementos),
            "cartas": sum(e["cantidad"] for e in elementos),
            "total": float(total),
            "sinPrecio": sin_precio,
            "moneda": "USD",
        },
    }


def _validar_variante(variante: str) -> str:
    clave = clave_variante(variante)
    if clave is None:
        raise ErrorApi("ENTRADA_INVALIDA", "Esa variante no existe.", 400, {"variante": ["Variante no válida."]})
    return clave


def agregar(sesion: Session, id_usuario: int, id_carta: str, variante: str, cantidad: int) -> dict:
    """RF-15: si la carta y la variante ya están, suma la cantidad (máximo 999)."""
    clave = _validar_variante(variante)
    if not repo_catalogo.por_id(sesion, id_carta):
        raise ErrorApi("NO_ENCONTRADA", "No encontramos esa carta.", 404)
    item = repo_coleccion.obtener(sesion, id_usuario, id_carta, clave)
    ya_existia = item is not None
    if ya_existia:
        if item.cantidad + cantidad > MAXIMO:
            raise ErrorApi("ENTRADA_INVALIDA", "La cantidad total no puede superar 999.", 400, {"cantidad": ["Máximo 999."]})
        item.cantidad += cantidad
    else:
        item = repo_coleccion.crear(sesion, id_usuario, id_carta, clave, cantidad)
    sesion.commit()
    return {"id": _id_elemento(id_carta, clave), "cantidad": item.cantidad, "yaExistia": ya_existia}


def _propio(sesion: Session, id_usuario: int, id_carta: str, variante: str):
    clave = clave_variante(variante)
    item = repo_coleccion.obtener(sesion, id_usuario, id_carta, clave) if clave else None
    if item is None:  # también si el elemento es de otro usuario (RF-17, RNF-19)
        raise ErrorApi("NO_ENCONTRADO", "Ese elemento no está en tu colección.", 404)
    return item


def cambiar_cantidad(sesion: Session, id_usuario: int, id_carta: str, variante: str, cantidad: int) -> dict:
    item = _propio(sesion, id_usuario, id_carta, variante)
    item.cantidad = cantidad
    sesion.commit()
    return {"id": _id_elemento(id_carta, getattr(item.variante, "value", item.variante)), "cantidad": item.cantidad}


def quitar(sesion: Session, id_usuario: int, id_carta: str, variante: str) -> None:
    repo_coleccion.quitar(sesion, _propio(sesion, id_usuario, id_carta, variante))
    sesion.commit()
