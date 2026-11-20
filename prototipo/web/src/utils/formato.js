const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

/** Formato de precio de RNF-12: «US$ 1,234.50». */
export function formatearPrecio(valor) {
  if (valor == null) return '—';
  return `US$ ${valor.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/** «15 nov» */
export function fechaCorta(fecha) {
  const d = new Date(fecha);
  return `${d.getDate()} ${MESES[d.getMonth()]}`;
}

/** «15 nov 2026» */
export function fechaLarga(fecha) {
  const d = new Date(fecha);
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}`;
}

/** Fecha (Date) de hace n días, a medianoche. */
export function haceDias(n) {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() - n);
  return d;
}

/** «hace 3 días» */
export function antiguedad(dias) {
  if (dias == null) return 'sin registro';
  if (dias === 0) return 'hoy';
  if (dias === 1) return 'ayer';
  return `hace ${dias} días`;
}

/** Quita tildes y pasa a minúsculas para comparar textos (RF-01). */
export function normalizar(texto) {
  return (texto || '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim();
}
