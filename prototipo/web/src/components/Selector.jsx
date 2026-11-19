import { useId } from 'react';
import { IconoFlecha } from './Iconos';

/**
 * Lista desplegable nativa con el estilo v1.2.
 * estilo: 'filtro' (etiqueta encima), 'compacto' (etiqueta dentro, p. ej. «Ordenar:»),
 * 'variante' (etiqueta pequeña dentro de la caja, como en el detalle).
 */
export default function Selector({ etiqueta, opciones, valor, onChange, estilo = 'filtro', id, className = '' }) {
  const autoId = useId();
  const selectId = id || autoId;
  const select = (
    <select id={selectId} className="selector__select" value={valor} onChange={(e) => onChange(e.target.value)}>
      {opciones.map((o) => (
        <option key={o.valor} value={o.valor}>
          {o.etiqueta}
        </option>
      ))}
    </select>
  );

  if (estilo === 'filtro') {
    return (
      <div className={`selector selector--filtro ${className}`}>
        <label className="selector__etiqueta" htmlFor={selectId}>
          {etiqueta}
        </label>
        <div className="selector__caja">
          {select}
          <IconoFlecha className="selector__flecha" />
        </div>
      </div>
    );
  }
  return (
    <div className={`selector selector--${estilo} ${className}`}>
      <label className="selector__etiqueta" htmlFor={selectId}>
        {etiqueta}
      </label>
      {select}
      <IconoFlecha className="selector__flecha" />
    </div>
  );
}
