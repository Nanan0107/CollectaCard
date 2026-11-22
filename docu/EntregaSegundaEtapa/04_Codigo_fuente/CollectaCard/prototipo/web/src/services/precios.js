// Servicio de precios: GET /api/cartas/{id}/precios y /tendencia (RF-06, RF-07, RF-13, RF-14).
import { api } from './cliente';
import { diasDesde, fechaDesdeISO } from '../utils/formato';

export const RANGOS = [
  { valor: '7', etiqueta: '7 días', dias: 7 },
  { valor: '30', etiqueta: '30 días', dias: 30 },
  { valor: '90', etiqueta: '90 días', dias: 90 },
  { valor: 'todo', etiqueta: 'Todo', dias: Infinity },
];

/** Último precio de una variante (ya viene en el detalle de la carta). */
export function precioDeVariante(carta, nombreVariante) {
  const v = carta.variantes.find((x) => x.nombre === nombreVariante) || carta.variantes[0];
  return {
    variante: v.nombre,
    clave: v.clave,
    precio: v.precio,
    actualizado: v.fecha ? fechaDesdeISO(v.fecha) : null,
    antiguedadDias: diasDesde(v.fecha),
    fuente: carta.fuente || 'TCGplayer, vía TCGdex',
  };
}

/** Serie [{fecha: Date, precio}] de la variante en el rango, de la más antigua a la más reciente. */
export async function obtenerHistorial(cartaId, variante, rango = '30') {
  const datos = await api(`/api/cartas/${encodeURIComponent(cartaId)}/precios`, { parametros: { variante, rango } });
  return datos.puntos.map((p) => ({ fecha: fechaDesdeISO(p.fecha), precio: p.precio }));
}

/** Resumen del Agente Analista de Tendencias para la variante y el rango. */
export async function obtenerTendencia(cartaId, variante, rango = '30') {
  return api(`/api/cartas/${encodeURIComponent(cartaId)}/tendencia`, { parametros: { variante, rango } });
}
