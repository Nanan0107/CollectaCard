"""Servicio de Catálogo (CAT): RF-01, RF-02, RF-04, RF-05. Lee solo el catálogo local (nunca la fuente)."""
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.errores import ErrorApi
from app.esquemas import REGEX_NUMERO, SUPERTIPOS
from app.repositorios import catalogo as repo_catalogo
from app.repositorios import precios as repo_precios
from app.texto import normalizar_busqueda

from .presentacion import SUPERTIPOS_BD, carta_json

POR_PAGINA = 12


def hoy():
    return datetime.now(UTC).date()


def buscar(sesion: Session, *, q: str, expansion: str, rareza: str, tipo: str, orden: str, pagina: int) -> dict:
    q = q.strip()
    numero = total = None
    texto = ""
    coincidencia = REGEX_NUMERO.match(q)
    if coincidencia:  # RF-02: 4/102
        numero, total = coincidencia.group(1), int(coincidencia.group(2))
    elif q:  # RF-01: nombre total o parcial, sin distinguir mayúsculas ni tildes
        texto = normalizar_busqueda(q)

    filtros = dict(texto=texto, numero=numero, total_impreso=total, expansion=expansion, rareza=rareza,
                   supertipo=SUPERTIPOS_BD.get(tipo, "") if tipo in SUPERTIPOS else "", orden=orden)
    filas, total_resultados = repo_catalogo.buscar(sesion, **filtros, limite=POR_PAGINA, desplazamiento=(pagina - 1) * POR_PAGINA)
    paginas = max(1, -(-total_resultados // POR_PAGINA))
    if pagina > paginas:  # página fuera de rango: se devuelve la última
        pagina = paginas
        filas, _ = repo_catalogo.buscar(sesion, **filtros, limite=POR_PAGINA, desplazamiento=(pagina - 1) * POR_PAGINA)

    precios = repo_precios.ultimos_por_variante(sesion, [c.id_carta for c, _ in filas])
    dia = hoy()
    respuesta = {
        "resultados": [carta_json(c, e, precios.get(c.id_carta, []), dia) for c, e in filas],
        "total": total_resultados,
        "pagina": pagina,
        "paginas": paginas,
        "porPagina": POR_PAGINA,
        "sugerencia": None,
    }
    if total_resultados == 0 and texto:  # E1 de RF-09: «¿quisiste decir…?»
        sugerencia = repo_catalogo.sugerir_nombre(sesion, texto)
        respuesta["sugerencia"] = sugerencia if sugerencia and normalizar_busqueda(sugerencia) != texto else None
    return respuesta


def detalle(sesion: Session, id_carta: str) -> dict:
    encontrada = repo_catalogo.por_id(sesion, id_carta)
    if not encontrada:
        raise ErrorApi("NO_ENCONTRADA", "No encontramos esa carta.", 404)
    carta, expansion = encontrada
    precios = repo_precios.ultimos_por_variante(sesion, [id_carta]).get(id_carta, [])
    return carta_json(carta, expansion, precios, hoy())


def filtros(sesion: Session) -> dict:
    opciones = repo_catalogo.opciones_filtro(sesion)
    return {**opciones, "tipos": list(SUPERTIPOS)}
