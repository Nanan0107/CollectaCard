import { useEffect, useRef } from 'react';
import Boton from './Boton';

/**
 * Diálogo modal de confirmación basado en <dialog> nativo: atrapa el foco, Escape cancela y el foco
 * inicial va a «Cancelar» (la opción no destructiva). Quien lo usa decide adónde va el foco al confirmar.
 */
export default function DialogoConfirmar({ abierto, titulo, children, textoConfirmar = 'Confirmar', onConfirmar, onCancelar }) {
  const ref = useRef(null);
  const estado = useRef({ abierto, onCancelar });
  estado.current = { abierto, onCancelar };

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (abierto && !d.open) d.showModal();
    if (!abierto && d.open) d.close();
  }, [abierto]);

  // El navegador puede cerrar el <dialog> por su cuenta (Escape con el foco fuera de sus botones, por
  // ejemplo) sin que React reciba «cancel». Se escucha «close» para que el estado no quede desfasado
  // y el diálogo se pueda volver a abrir (PA-01).
  useEffect(() => {
    const d = ref.current;
    if (!d) return undefined;
    const alCerrar = () => {
      if (estado.current.abierto) estado.current.onCancelar?.();
    };
    d.addEventListener('close', alCerrar);
    return () => d.removeEventListener('close', alCerrar);
  }, []);

  return (
    <dialog ref={ref} className="dialogo" aria-labelledby="dialogo-titulo">
      <h2 id="dialogo-titulo">{titulo}</h2>
      <div className="dialogo__cuerpo">{children}</div>
      <div className="dialogo__acciones">
        <Boton variante="contorno" type="button" onClick={onCancelar} autoFocus>
          Cancelar
        </Boton>
        <Boton variante="peligro" type="button" onClick={onConfirmar}>
          {textoConfirmar}
        </Boton>
      </div>
    </dialog>
  );
}
