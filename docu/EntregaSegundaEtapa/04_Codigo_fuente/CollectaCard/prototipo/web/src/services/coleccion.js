// Servicio de colección: /api/coleccion (RF-15, RF-16, RF-17). La API filtra por el usuario de la sesión (RNF-19).
import { api } from './cliente';
import { diasDesde, fechaDesdeISO } from '../utils/formato';

function adaptar(e) {
  return { ...e, actualizado: e.fecha ? fechaDesdeISO(e.fecha) : null, antiguedadDias: diasDesde(e.fecha) };
}

function ruta(id) {
  const [cartaId, variante] = id.split('~');
  return `/api/coleccion/${encodeURIComponent(cartaId)}/${encodeURIComponent(variante)}`;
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

// El primer parámetro (correo) se conserva por compatibilidad con las páginas; la API usa la sesión.
export async function obtenerColeccion() {
  const datos = await api('/api/coleccion');
  return datos.elementos.map(adaptar);
}

export async function agregarElemento(_correo, { cartaId, variante, cantidad }) {
  return api('/api/coleccion', { metodo: 'POST', cuerpo: { cartaId, variante, cantidad: Number(cantidad) } });
}

export async function actualizarCantidad(_correo, id, cantidad) {
  return api(ruta(id), { metodo: 'PATCH', cuerpo: { cantidad: Number(cantidad) } });
}

export async function quitarElemento(_correo, id) {
  return api(ruta(id), { metodo: 'DELETE' });
}
