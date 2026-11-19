import { useEffect, useState } from 'react';
import { CANTIDAD_MAX, CANTIDAD_MIN } from '../utils/validaciones';

/** Selector de cantidad −/+ con límites 1–999 (RF-15, RF-17). */
export default function SelectorCantidad({ valor, onChange, etiqueta = 'Cantidad', deshabilitado = false }) {
  const [texto, setTexto] = useState(String(valor));
  useEffect(() => {
    setTexto(String(valor));
  }, [valor]);

  function confirmar(n) {
    const limitado = Math.min(CANTIDAD_MAX, Math.max(CANTIDAD_MIN, Math.round(n)));
    setTexto(String(limitado));
    if (limitado !== valor) onChange(limitado);
  }

  return (
    <div className="cantidad" role="group" aria-label={etiqueta}>
      <button
        type="button"
        className="cantidad__boton"
        onClick={() => confirmar(valor - 1)}
        disabled={deshabilitado || valor <= CANTIDAD_MIN}
        aria-label="Disminuir cantidad"
      >
        −
      </button>
      <input
        className="cantidad__input"
        inputMode="numeric"
        aria-label={etiqueta}
        value={texto}
        disabled={deshabilitado}
        onChange={(e) => setTexto(e.target.value.replace(/\D/g, '').slice(0, 3))}
        onBlur={() => confirmar(Number(texto) || CANTIDAD_MIN)}
        onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
      />
      <button
        type="button"
        className="cantidad__boton"
        onClick={() => confirmar(valor + 1)}
        disabled={deshabilitado || valor >= CANTIDAD_MAX}
        aria-label="Aumentar cantidad"
      >
        +
      </button>
    </div>
  );
}
