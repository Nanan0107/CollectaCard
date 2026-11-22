import { useRef, useState } from 'react';

/**
 * Manejo de formularios con validación al perder el foco y al enviar.
 * reglas: { campo: (valores) => mensaje | null }
 */
export function useFormulario(inicial, reglas) {
  const [valores, setValores] = useState(inicial);
  const [errores, setErrores] = useState({});
  const [tocados, setTocados] = useState({});
  const refs = useRef({});

  const validarCampo = (campo, vals = valores) => reglas[campo]?.(vals) || null;

  function props(campo) {
    return {
      name: campo,
      value: valores[campo],
      ref: (el) => (refs.current[campo] = el),
      error: tocados[campo] ? errores[campo] : null,
      onChange: (e) => {
        const nuevos = { ...valores, [campo]: e.target.value };
        setValores(nuevos);
        // Si ya se mostró un error, se revalida mientras escribe para quitarlo en cuanto se corrige.
        if (tocados[campo]) setErrores((er) => ({ ...er, [campo]: validarCampo(campo, nuevos) }));
      },
      onBlur: () => {
        if (!valores[campo]) return; // no regañar por un campo vacío que solo se recorrió
        setTocados((t) => ({ ...t, [campo]: true }));
        setErrores((er) => ({ ...er, [campo]: validarCampo(campo) }));
      },
    };
  }

  /** Valida todo; si hay errores enfoca el primero y devuelve false. */
  function validarTodo() {
    const nuevos = {};
    for (const campo of Object.keys(reglas)) {
      const e = validarCampo(campo);
      if (e) nuevos[campo] = e;
    }
    setErrores(nuevos);
    setTocados(Object.fromEntries(Object.keys(reglas).map((c) => [c, true])));
    const primero = Object.keys(reglas).find((c) => nuevos[c]);
    if (primero) refs.current[primero]?.focus();
    return !primero;
  }

  function fijarError(campo, mensaje) {
    setTocados((t) => ({ ...t, [campo]: true }));
    setErrores((er) => ({ ...er, [campo]: mensaje }));
    refs.current[campo]?.focus();
  }

  return { valores, props, validarTodo, fijarError };
}
