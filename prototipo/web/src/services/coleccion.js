// Colección simulada (RF-15, RF-16, RF-17). Equivale a /api/coleccion.
// Cada usuario solo ve su propia colección (RNF-19): la clave incluye su correo.
import { esperar, leer, guardar, ErrorApi } from './almacen';
import { obtenerCartaSync } from './catalogo';
import { precioDeVariante } from './precios';
import { validarCantidad } from '../utils/validaciones';
import { USUARIO_DEMO } from './auth';

const claveDe = (correo) => `cc_coleccion_${correo.trim().toLowerCase()}`;

const SEMILLA_DEMO = [
  { id: 'e1', cartaId: 'base1-63', variante: '1st Edition Normal', cantidad: 2 },
  { id: 'e2', cartaId: 'sv3pt5-151', variante: 'Holofoil', cantidad: 1 },
  { id: 'e3', cartaId: 'fossil-2', variante: 'Unlimited Holofoil', cantidad: 1 },
  { id: 'e4', cartaId: 'neo1-56', variante: 'Unlimited Normal', cantidad: 3 },
  { id: 'e5', cartaId: 'bw3-41', variante: 'Reverse Holofoil', cantidad: 1 },
];

function elementos(correo) {
  const lista = leer(claveDe(correo), null);
  if (lista) return lista;
  const inicial = correo.toLowerCase() === USUARIO_DEMO.correo ? SEMILLA_DEMO : [];
  guardar(claveDe(correo), inicial);
  return inicial;
}

function enriquecer(e) {
  const carta = obtenerCartaSync(e.cartaId);
  const precio = precioDeVariante(carta, e.variante);
  return {
    ...e,
    carta,
    precio: precio.precio,
    actualizado: precio.actualizado,
    antiguedadDias: precio.antiguedadDias,
    valor: precio.precio == null ? null : Math.round(precio.precio * e.cantidad * 100) / 100,
  };
}

export function resumir(lista) {
  const conPrecio = lista.filter((e) => e.valor != null);
  return {
    elementos: lista.length,
    cartas: lista.reduce((s, e) => s + e.cantidad, 0),
    total: Math.round(conPrecio.reduce((s, e) => s + e.valor, 0) * 100) / 100,
    sinPrecio: lista.filter((e) => e.valor == null).reduce((s, e) => s + e.cantidad, 0),
  };
}

export async function obtenerColeccion(correo) {
  await esperar(300);
  return elementos(correo).map(enriquecer);
}

export async function agregarElemento(correo, { cartaId, variante, cantidad }) {
  await esperar(300);
  const error = validarCantidad(cantidad);
  if (error) throw new ErrorApi('ENTRADA_INVALIDA', error);
  const lista = elementos(correo);
  const existente = lista.find((e) => e.cartaId === cartaId && e.variante === variante);
  if (existente) {
    const nueva = existente.cantidad + Number(cantidad);
    if (validarCantidad(nueva)) throw new ErrorApi('ENTRADA_INVALIDA', 'La cantidad total no puede superar 999.');
    existente.cantidad = nueva;
  } else {
    lista.push({ id: `e${Date.now()}`, cartaId, variante, cantidad: Number(cantidad) });
  }
  guardar(claveDe(correo), lista);
  return { yaExistia: Boolean(existente) };
}

export async function actualizarCantidad(correo, id, cantidad) {
  await esperar(150);
  const error = validarCantidad(cantidad);
  if (error) throw new ErrorApi('ENTRADA_INVALIDA', error);
  const lista = elementos(correo).map((e) => (e.id === id ? { ...e, cantidad: Number(cantidad) } : e));
  guardar(claveDe(correo), lista);
}

export async function quitarElemento(correo, id) {
  await esperar(150);
  guardar(claveDe(correo), elementos(correo).filter((e) => e.id !== id));
}
