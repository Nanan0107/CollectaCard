import { haceDias } from '../utils/formato';

// Generador determinista de historial de precios: la misma carta y variante
// producen siempre la misma serie, que termina en el precio actual.

function semilla(texto) {
  let h = 2166136261;
  for (let i = 0; i < texto.length; i++) {
    h ^= texto.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function aleatorio(seed) {
  let s = seed;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const DIAS_HISTORIAL = 365;

/** Devuelve [{fecha: Date, precio: number}] ordenado del más antiguo al más reciente. */
export function generarHistorial(cartaId, variante, precioActual, diasAntiguedad = 0) {
  if (precioActual == null) return [];
  const rnd = aleatorio(semilla(`${cartaId}|${variante}`));
  const tendencia = (rnd() - 0.35) * 0.004; // leve sesgo al alza
  const puntos = [];
  let precio = precioActual;
  for (let i = diasAntiguedad; i < DIAS_HISTORIAL + diasAntiguedad; i++) {
    puntos.push({ fecha: haceDias(i), precio: Math.round(precio * 100) / 100 });
    const ruido = (rnd() - 0.5) * 0.045;
    const caida = rnd() < 0.03 ? -0.08 : 0; // caídas puntuales como en el mockup
    precio = Math.max(0.1, precio / (1 + tendencia + ruido + caida));
  }
  return puntos.reverse();
}
