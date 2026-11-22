// Autenticación contra la API (RF-10, RF-11, RF-12). La contraseña se valida y se guarda como hash
// Argon2id en el servidor; la sesión vive en el servidor (cookie HttpOnly) y aquí solo se recuerda
// el nombre del usuario para pintar el encabezado mientras se confirma la sesión.
import { api, guardarCsrf } from './cliente';
import { leer, guardar, borrar } from './almacen';

const CLAVE_USUARIO = 'cc_usuario';

export const MINUTOS_INACTIVIDAD = 30;

// Cuenta de demostración que crea `python -m scripts.crear_usuario_demo` en el backend.
export const USUARIO_DEMO = { nombre: 'Jafeth', correo: 'demo@collectacard.test', contrasena: 'demo1234' };

function recordar({ usuario, csrf }) {
  guardarCsrf(csrf);
  guardar(CLAVE_USUARIO, usuario);
  return usuario;
}

export async function iniciarSesion({ correo, contrasena }) {
  return recordar(await api('/api/auth/login', { metodo: 'POST', cuerpo: { correo: correo.trim(), contrasena } }));
}

export async function registrarUsuario({ nombre, correo, contrasena, confirmacion }) {
  return recordar(
    await api('/api/auth/registro', { metodo: 'POST', cuerpo: { nombre: nombre.trim(), correo: correo.trim(), contrasena, confirmacion } }),
  );
}

export function olvidarSesion() {
  guardarCsrf(null);
  borrar(CLAVE_USUARIO);
}

export async function cerrarSesion() {
  try {
    await api('/api/auth/logout', { metodo: 'POST' });
  } catch {
    /* si la sesión ya había expirado, igual se olvida en el navegador */
  } finally {
    olvidarSesion();
  }
}

/** Usuario recordado en este navegador (puede estar vencido; ver verificarSesion). */
export function sesionActual() {
  return leer(CLAVE_USUARIO, null);
}

/** Confirma con el servidor que la sesión sigue vigente y obtiene un token CSRF nuevo. */
export async function verificarSesion() {
  try {
    return recordar(await api('/api/auth/sesion'));
  } catch {
    olvidarSesion();
    return null;
  }
}

/**
 * El servidor responde 409 si el correo ya existe al enviar el registro; no se expone un endpoint
 * para consultar correos (evita enumerar cuentas), así que aquí no se bloquea el formulario.
 */
export async function correoDisponible() {
  return true;
}
