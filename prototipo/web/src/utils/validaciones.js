// Reglas de validación compartidas por los formularios (ERS: RF-01, RF-02,
// RF-10, RF-11, RF-15 y RNF-15). La API Flask aplica las mismas reglas.

export const REGEX_CORREO = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
export const REGEX_NUMERO_CARTA = /^\d{1,3}\s*\/\s*\d{1,3}$/;
export const LARGO_MAX_BUSQUEDA = 60;

export function validarBusqueda(texto) {
  const t = (texto || '').trim();
  if (!t) return 'Escribe el nombre o el número de una carta.';
  if (t.length > LARGO_MAX_BUSQUEDA) return `La búsqueda admite como máximo ${LARGO_MAX_BUSQUEDA} caracteres.`;
  if (/[<>{}]/.test(t)) return 'La búsqueda contiene caracteres no permitidos.';
  return null;
}

export function esNumeroDeCarta(texto) {
  return REGEX_NUMERO_CARTA.test((texto || '').trim());
}

export function validarCorreo(valor) {
  const v = (valor || '').trim();
  if (!v) return 'Escribe tu correo electrónico.';
  if (v.length > 254 || !REGEX_CORREO.test(v)) return 'Escribe un correo válido, por ejemplo nombre@ejemplo.com.';
  return null;
}

export function validarContrasenaLogin(valor) {
  if (!valor) return 'Escribe tu contraseña.';
  if (valor.length < 8) return 'La contraseña debe tener al menos 8 caracteres.';
  return null;
}

export function validarContrasenaNueva(valor) {
  if (!valor) return 'Crea una contraseña.';
  if (valor.length < 8) return 'La contraseña debe tener al menos 8 caracteres.';
  if (valor.length > 128) return 'La contraseña admite como máximo 128 caracteres.';
  if (!/[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(valor) || !/\d/.test(valor)) {
    return 'Incluye al menos una letra y un número.';
  }
  return null;
}

export function validarConfirmacion(contrasena, confirmacion) {
  if (!confirmacion) return 'Repite la contraseña.';
  if (contrasena !== confirmacion) return 'Las contraseñas no coinciden.';
  return null;
}

export function validarNombre(valor) {
  const v = (valor || '').trim();
  if (!v) return 'Escribe tu nombre visible.';
  if (v.length < 2 || v.length > 40) return 'El nombre debe tener entre 2 y 40 caracteres.';
  return null;
}

export const CANTIDAD_MIN = 1;
export const CANTIDAD_MAX = 999;

export function validarCantidad(valor) {
  const n = Number(valor);
  if (valor === '' || valor == null) return 'Indica una cantidad.';
  if (!Number.isInteger(n)) return 'La cantidad debe ser un número entero.';
  if (n < CANTIDAD_MIN || n > CANTIDAD_MAX) return `La cantidad debe estar entre ${CANTIDAD_MIN} y ${CANTIDAD_MAX}.`;
  return null;
}

/** Ejecuta un mapa {campo: () => error|null} y devuelve solo los errores. */
export function validarFormulario(reglas) {
  const errores = {};
  for (const [campo, regla] of Object.entries(reglas)) {
    const e = regla();
    if (e) errores[campo] = e;
  }
  return errores;
}
