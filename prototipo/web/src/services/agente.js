// Servicio del Asistente: POST /api/agente/chat (RF-18). El historial vive en el navegador (sessionStorage).
import { api } from './cliente';

export const LARGO_MAX_MENSAJE = 500;
export const TURNOS_HISTORIAL = 10; // el servidor rechaza más (cuida la cuota gratuita de Gemini)

/** Mismas reglas que ChatSchema en el backend. Devuelve el mensaje de error o null. */
export function validarMensaje(texto) {
  const t = texto.trim();
  if (!t) return 'Escribe un mensaje.';
  if (t.length > LARGO_MAX_MENSAJE) return `El mensaje admite como máximo ${LARGO_MAX_MENSAJE} caracteres.`;
  if (/[<>{}]/.test(t)) return 'El mensaje contiene caracteres no permitidos.';
  return null;
}

export function enviarMensaje(mensaje, turnos) {
  const historial = turnos.slice(-TURNOS_HISTORIAL).map(({ rol, texto }) => ({ rol, texto }));
  // El agente puede encadenar varias llamadas a Gemini (tope del servidor ~40 s).
  return api('/api/agente/chat', { metodo: 'POST', cuerpo: { mensaje: mensaje.trim(), historial }, esperaMs: 45000 });
}

const clave = (correo) => `cc_asistente:${correo}`;

export function leerConversacion(correo) {
  try {
    return JSON.parse(sessionStorage.getItem(clave(correo))) || [];
  } catch {
    return [];
  }
}

export function guardarConversacion(correo, turnos) {
  try {
    sessionStorage.setItem(clave(correo), JSON.stringify(turnos));
  } catch {
    /* sin almacenamiento: la conversación vive solo en memoria */
  }
}
