// Cliente HTTP de la API REST de CollectaCard (backend/app).
// - Misma origen: en desarrollo, Vite reenvía /api y /salud al servidor Flask (vite.config.js).
// - La cookie de sesión es HttpOnly; aquí solo se maneja el token CSRF (RNF-19).
// - Los errores llegan como { error: { codigo, mensaje, campos? } } y se convierten en ErrorApi.
import { ErrorApi } from './almacen';

const CLAVE_CSRF = 'cc_csrf';
const ESPERA_MAXIMA_MS = 15000; // si la API no responde en este tiempo, se trata como no disponible (E4)
const SIN_CONEXION = 'No pudimos conectar con el servidor. Intenta de nuevo.';
let csrf = null;

function leerCsrf() {
  if (csrf) return csrf;
  try {
    csrf = sessionStorage.getItem(CLAVE_CSRF);
  } catch {
    csrf = null;
  }
  return csrf;
}

export function guardarCsrf(valor) {
  csrf = valor || null;
  try {
    if (valor) sessionStorage.setItem(CLAVE_CSRF, valor);
    else sessionStorage.removeItem(CLAVE_CSRF);
  } catch {
    /* sin almacenamiento: el token vive solo en memoria */
  }
}

/** Avisa al resto de la app que la sesión ya no es válida (cerrada, expirada o revocada). */
function sesionPerdida() {
  guardarCsrf(null);
  window.dispatchEvent(new Event('cc:sesion-perdida'));
}

export async function api(ruta, { metodo = 'GET', cuerpo, parametros, esperaMs = ESPERA_MAXIMA_MS } = {}) {
  let url = ruta;
  if (parametros) {
    const p = new URLSearchParams();
    Object.entries(parametros).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') p.set(k, v);
    });
    const qs = p.toString();
    if (qs) url += `?${qs}`;
  }
  const cabeceras = { Accept: 'application/json' };
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json';
  if (metodo !== 'GET' && leerCsrf()) cabeceras['X-CSRF-Token'] = leerCsrf();

  let respuesta;
  const control = new AbortController();
  const temporizador = setTimeout(() => control.abort(), esperaMs);
  try {
    respuesta = await fetch(url, {
      method: metodo,
      headers: cabeceras,
      credentials: 'same-origin',
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      signal: control.signal,
    });
  } catch {
    // Escenario E4 de RF-09: servidor no disponible o sin respuesta dentro del tiempo máximo.
    throw new ErrorApi('SIN_CONEXION', SIN_CONEXION);
  } finally {
    clearTimeout(temporizador);
  }

  if (respuesta.status === 204) return null;
  let datos = null;
  try {
    datos = await respuesta.json();
  } catch {
    datos = null;
  }
  if (!respuesta.ok) {
    // 502/503/504 sin cuerpo JSON: el proxy no alcanzó la API (caída o reiniciándose).
    if ([502, 503, 504].includes(respuesta.status) && !datos?.error) {
      throw new ErrorApi('SIN_CONEXION', SIN_CONEXION, { estado: respuesta.status });
    }
    const error = datos?.error || {};
    const campos = error.campos || null;
    const campo = campos ? Object.keys(campos).find((k) => k !== '_') : undefined;
    if (respuesta.status === 401 && error.codigo === 'SIN_SESION') sesionPerdida();
    throw new ErrorApi(
      error.codigo || 'ERROR_INTERNO',
      error.mensaje || 'No pudimos completar la solicitud. Intenta de nuevo.',
      { estado: respuesta.status, campos, campo },
    );
  }
  return datos;
}
