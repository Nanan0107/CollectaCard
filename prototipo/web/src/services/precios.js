// Servicio de precios simulado. Equivale a GET /api/cartas/{id}/precios?variante=&rango=
import { generarHistorial } from '../data/historial';
import { obtenerCartaSync } from './catalogo';
import { esperar, ErrorApi } from './almacen';
import { haceDias } from '../utils/formato';

export const RANGOS = [
  { valor: '7', etiqueta: '7 días', dias: 7 },
  { valor: '30', etiqueta: '30 días', dias: 30 },
  { valor: '90', etiqueta: '90 días', dias: 90 },
  { valor: 'todo', etiqueta: 'Todo', dias: Infinity },
];

export function precioDeVariante(carta, nombreVariante) {
  const v = carta.variantes.find((x) => x.nombre === nombreVariante) || carta.variantes[0];
  return {
    variante: v.nombre,
    precio: v.precio,
    actualizado: v.actualizadoHaceDias == null ? null : haceDias(v.actualizadoHaceDias),
    antiguedadDias: v.actualizadoHaceDias,
    fuente: 'TCGplayer vía Pokémon TCG API',
  };
}

export async function obtenerHistorial(cartaId, variante, rango = '30') {
  await esperar(350);
  const carta = obtenerCartaSync(cartaId);
  if (!carta) throw new ErrorApi('NO_ENCONTRADA', 'No encontramos esa carta.');
  const v = carta.variantes.find((x) => x.nombre === variante) || carta.variantes[0];
  const r = RANGOS.find((x) => x.valor === rango) || RANGOS[1];
  const serie = generarHistorial(carta.id, v.nombre, v.precio, v.actualizadoHaceDias || 0);
  const limite = haceDias(r.dias === Infinity ? 100000 : r.dias);
  return serie.filter((p) => p.fecha >= limite);
}
