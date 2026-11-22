// Servicio de catálogo: GET /api/cartas, /api/cartas/filtros y /api/cartas/{id} (RF-01 a RF-05).
import { api } from './cliente';
import { leer, guardar, ErrorApi } from './almacen';
import { validarBusqueda } from '../utils/validaciones';

export const ORDENES = {
  'nombre-asc': 'Nombre (A–Z)',
  'nombre-desc': 'Nombre (Z–A)',
  'precio-desc': 'Precio (mayor a menor)',
  'precio-asc': 'Precio (menor a mayor)',
  'lanzamiento-desc': 'Más recientes',
};

export const POR_PAGINA = 12;

/** Variante principal de una carta: la primera con precio. */
export function variantePrincipal(carta) {
  return carta.variantes.find((v) => v.precio != null) || carta.variantes[0];
}

export async function buscarCartas({ q = '', expansion = '', rareza = '', supertipo = '', orden = 'nombre-asc', pagina = 1 } = {}) {
  if (q) {
    const error = validarBusqueda(q);
    if (error) throw new ErrorApi('ENTRADA_INVALIDA', error);
  }
  return api('/api/cartas', { parametros: { q: q.trim(), expansion, rareza, tipo: supertipo, orden, pagina } });
}

let filtrosEnCache = null;

/** Opciones de los filtros (expansiones, rarezas y tipos presentes en el catálogo). */
export async function obtenerFiltros() {
  if (!filtrosEnCache) filtrosEnCache = api('/api/cartas/filtros').catch((e) => {
    filtrosEnCache = null;
    throw e;
  });
  return filtrosEnCache;
}

export async function obtenerCarta(id) {
  const carta = await api(`/api/cartas/${encodeURIComponent(id)}`);
  registrarReciente(carta);
  return carta;
}

// --- Consultadas recientemente (solo en este navegador) ---
const CLAVE_RECIENTES = 'cc_recientes_v2';

function registrarReciente(carta) {
  const lista = leer(CLAVE_RECIENTES, []).filter((c) => c.id !== carta.id);
  guardar(CLAVE_RECIENTES, [carta, ...lista].slice(0, 4));
}

/** Últimas cartas abiertas en este navegador (con el precio que tenían al consultarlas). */
export function obtenerRecientes() {
  return leer(CLAVE_RECIENTES, []);
}
