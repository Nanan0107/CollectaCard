// Envoltura de localStorage tolerante a errores (modo privado, almacenamiento bloqueado).
export function leer(clave, porDefecto) {
  try {
    const v = localStorage.getItem(clave);
    return v == null ? porDefecto : JSON.parse(v);
  } catch {
    return porDefecto;
  }
}

export function guardar(clave, valor) {
  try {
    localStorage.setItem(clave, JSON.stringify(valor));
  } catch {
    /* sin persistencia: el prototipo sigue funcionando en memoria */
  }
}

export function borrar(clave) {
  try {
    localStorage.removeItem(clave);
  } catch {
    /* ignorar */
  }
}

/** Simula la latencia de red de la API. */
export function esperar(ms = 250) {
  return new Promise((r) => setTimeout(r, ms));
}

/** Error con el formato de la API: { codigo, mensaje }. */
export class ErrorApi extends Error {
  constructor(codigo, mensaje, extra = {}) {
    super(mensaje);
    this.codigo = codigo;
    Object.assign(this, extra);
  }
}
