import { useEffect, useRef } from 'react';
import Boton from './Boton';

/**
 * Diálogo modal de confirmación basado en <dialog> nativo: atrapa el foco, Escape cancela y el foco
 * inicial va a «Cancelar» (la opción no destructiva). Quien lo usa decide adónde va el foco al confirmar.
 */
export default function DialogoConfirmar({ abierto, titulo, children, textoConfirmar = 'Confirmar', onConfirmar, onCancelar }) {
  const ref = useRef(null);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (abierto && !d.open) d.showModal();
    if (!abierto && d.open) d.close();
  }, [abierto]);

  return (
    <dialog ref={ref} className="dialogo" onCancel={onCancelar} aria-labelledby="dialogo-titulo">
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
