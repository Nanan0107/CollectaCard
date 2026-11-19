// Autenticación simulada (RF-10, RF-11, RF-12). En la API real la contraseña se
// guarda como hash Argon2id y la sesión vive en el servidor con cookie HttpOnly;
// aquí todo queda en localStorage solo para poder recorrer el prototipo.
import { esperar, leer, guardar, borrar, ErrorApi } from './almacen';
import { validarCorreo, validarContrasenaLogin, validarContrasenaNueva, validarNombre, validarConfirmacion } from '../utils/validaciones';

const CLAVE_USUARIOS = 'cc_usuarios';
const CLAVE_SESION = 'cc_sesion';
const CLAVE_INTENTOS = 'cc_intentos';

export const MAX_INTENTOS = 5;
export const MINUTOS_BLOQUEO = 15;
export const MINUTOS_INACTIVIDAD = 30;

// Usuario de demostración (también documentado en el README del prototipo).
export const USUARIO_DEMO = { nombre: 'Jafeth', correo: 'demo@collectacard.test', contrasena: 'demo1234' };

function usuarios() {
  const lista = leer(CLAVE_USUARIOS, null);
  if (lista) return lista;
  guardar(CLAVE_USUARIOS, [USUARIO_DEMO]);
  return [USUARIO_DEMO];
}

const clave = (correo) => correo.trim().toLowerCase();

export async function iniciarSesion({ correo, contrasena }) {
  await esperar(400);
  if (validarCorreo(correo) || validarContrasenaLogin(contrasena)) {
    throw new ErrorApi('ENTRADA_INVALIDA', 'Revisa los campos marcados.');
  }
  const c = clave(correo);
  const intentos = leer(CLAVE_INTENTOS, {});
  const registro = intentos[c] || { fallidos: 0, bloqueadoHasta: 0 };

  if (registro.bloqueadoHasta > Date.now()) {
    const min = Math.ceil((registro.bloqueadoHasta - Date.now()) / 60000);
    throw new ErrorApi('CUENTA_BLOQUEADA', `Demasiados intentos fallidos. Intenta de nuevo en ${min} min.`);
  }

  const usuario = usuarios().find((u) => clave(u.correo) === c);
  if (!usuario || usuario.contrasena !== contrasena) {
    registro.fallidos += 1;
    if (registro.fallidos >= MAX_INTENTOS) {
      registro.bloqueadoHasta = Date.now() + MINUTOS_BLOQUEO * 60000;
      registro.fallidos = 0;
    }
    intentos[c] = registro;
    guardar(CLAVE_INTENTOS, intentos);
    if (registro.bloqueadoHasta > Date.now()) {
      throw new ErrorApi('CUENTA_BLOQUEADA', `Demasiados intentos fallidos. Intenta de nuevo en ${MINUTOS_BLOQUEO} min.`);
    }
    const restantes = MAX_INTENTOS - registro.fallidos;
    // Mensaje genérico: no revela si el correo existe.
    throw new ErrorApi('CREDENCIALES', 'El correo o la contraseña no son correctos.', { restantes });
  }

  delete intentos[c];
  guardar(CLAVE_INTENTOS, intentos);
  const sesion = { nombre: usuario.nombre, correo: usuario.correo, ultimaActividad: Date.now() };
  guardar(CLAVE_SESION, sesion);
  return sesion;
}

export async function registrarUsuario({ nombre, correo, contrasena, confirmacion }) {
  await esperar(450);
  const invalido =
    validarNombre(nombre) || validarCorreo(correo) || validarContrasenaNueva(contrasena) || validarConfirmacion(contrasena, confirmacion);
  if (invalido) throw new ErrorApi('ENTRADA_INVALIDA', 'Revisa los campos marcados.');
  const lista = usuarios();
  if (lista.some((u) => clave(u.correo) === clave(correo))) {
    throw new ErrorApi('CORREO_REGISTRADO', 'Ya existe una cuenta con ese correo.', { campo: 'correo' });
  }
  const nuevo = { nombre: nombre.trim(), correo: correo.trim(), contrasena };
  guardar(CLAVE_USUARIOS, [...lista, nuevo]);
  const sesion = { nombre: nuevo.nombre, correo: nuevo.correo, ultimaActividad: Date.now() };
  guardar(CLAVE_SESION, sesion);
  return sesion;
}

export function cerrarSesion() {
  borrar(CLAVE_SESION);
}

/** Sesión vigente o null si no existe o expiró por inactividad (RF-12). */
export function sesionActual() {
  const s = leer(CLAVE_SESION, null);
  if (!s) return null;
  if (Date.now() - s.ultimaActividad > MINUTOS_INACTIVIDAD * 60000) {
    borrar(CLAVE_SESION);
    return null;
  }
  return s;
}

export function registrarActividad() {
  const s = leer(CLAVE_SESION, null);
  if (s) guardar(CLAVE_SESION, { ...s, ultimaActividad: Date.now() });
}

export async function correoDisponible(correo) {
  await esperar(150);
  return !usuarios().some((u) => clave(u.correo) === clave(correo));
}
