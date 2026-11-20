// Servicio de catálogo simulado. Equivale a GET /api/cartas y GET /api/cartas/{id}.
import { CARTAS } from '../data/cartas';
import { normalizar } from '../utils/formato';
import { esNumeroDeCarta, validarBusqueda } from '../utils/validaciones';
import { esperar, leer, guardar, ErrorApi } from './almacen';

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

function distancia(a, b) {
  const m = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) m[0][j] = j;
  for (let i = 1; i <= a.length; i++)
    for (let j = 1; j <= b.length; j++)
      m[i][j] = Math.min(m[i - 1][j] + 1, m[i][j - 1] + 1, m[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return m[a.length][b.length];
}

/** Sugerencia «¿quisiste decir…?» para búsquedas sin resultados. */
export function sugerirNombre(q) {
  const nq = normalizar(q);
  if (!nq || esNumeroDeCarta(q)) return null;
  const nombres = [...new Set(CARTAS.map((c) => c.nombre))];
  let mejor = null;
  let mejorD = Infinity;
  for (const n of nombres) {
    const d = distancia(nq, normalizar(n));
    if (d < mejorD) {
      mejorD = d;
      mejor = n;
    }
  }
  return mejorD > 0 && mejorD <= 3 ? mejor : null;
}

export async function buscarCartas({ q = '', expansion = '', rareza = '', supertipo = '', orden = 'nombre-asc', pagina = 1 } = {}) {
  await esperar(300);
  let lista = CARTAS;

  if (q) {
    const error = validarBusqueda(q);
    if (error) throw new ErrorApi('ENTRADA_INVALIDA', error);
    if (esNumeroDeCarta(q)) {
      const [num] = q.replace(/\s/g, '').split('/');
      const objetivo = q.replace(/\s/g, '');
      lista = lista.filter((c) => c.numero === objetivo || c.numero.split('/')[0] === num);
    } else {
      const nq = normalizar(q);
      lista = lista.filter(
        (c) => normalizar(c.nombre).includes(nq) || normalizar(c.rareza).includes(nq) || normalizar(c.expansion) === nq,
      );
    }
  }
  if (expansion) lista = lista.filter((c) => c.expansion === expansion);
  if (rareza) lista = lista.filter((c) => c.rareza === rareza);
  if (supertipo) lista = lista.filter((c) => c.supertipo === supertipo);

  const precio = (c) => variantePrincipal(c).precio ?? -1;
  const comparadores = {
    'nombre-asc': (a, b) => a.nombre.localeCompare(b.nombre, 'es') || a.lanzamiento.localeCompare(b.lanzamiento),
    'nombre-desc': (a, b) => b.nombre.localeCompare(a.nombre, 'es'),
    'precio-desc': (a, b) => precio(b) - precio(a),
    'precio-asc': (a, b) => precio(a) - precio(b),
    'lanzamiento-desc': (a, b) => b.lanzamiento.localeCompare(a.lanzamiento) || a.nombre.localeCompare(b.nombre, 'es'),
  };
  lista = [...lista].sort(comparadores[orden] || comparadores['nombre-asc']);

  const total = lista.length;
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA));
  const p = Math.min(Math.max(1, Number(pagina) || 1), paginas);
  return {
    resultados: lista.slice((p - 1) * POR_PAGINA, p * POR_PAGINA),
    total,
    pagina: p,
    paginas,
    porPagina: POR_PAGINA,
  };
}

export async function obtenerCarta(id) {
  await esperar(250);
  const carta = CARTAS.find((c) => c.id === id);
  if (!carta) throw new ErrorApi('NO_ENCONTRADA', 'No encontramos esa carta.');
  registrarReciente(id);
  return carta;
}

export function obtenerCartaSync(id) {
  return CARTAS.find((c) => c.id === id) || null;
}

// --- Consultadas recientemente (solo en este navegador) ---
const CLAVE_RECIENTES = 'cc_recientes';
const RECIENTES_POR_DEFECTO = ['base1-2', 'base1-4', 'fossil-5', 'sv3pt5-151'];

function registrarReciente(id) {
  const lista = leer(CLAVE_RECIENTES, []).filter((x) => x !== id);
  guardar(CLAVE_RECIENTES, [id, ...lista].slice(0, 4));
}

export function obtenerRecientes() {
  const ids = leer(CLAVE_RECIENTES, []);
  const completos = [...ids, ...RECIENTES_POR_DEFECTO.filter((x) => !ids.includes(x))].slice(0, 4);
  return completos.map(obtenerCartaSync).filter(Boolean);
}
