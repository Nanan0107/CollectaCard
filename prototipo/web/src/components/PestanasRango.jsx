import { RANGOS } from '../services/precios';

/** Selector de rango temporal 7/30/90/Todo (RF-13). */
export default function PestanasRango({ valor, onChange }) {
  return (
    <div className="rango" role="radiogroup" aria-label="Periodo del historial">
      {RANGOS.map((r) => (
        <button
          key={r.valor}
          type="button"
          role="radio"
          aria-checked={valor === r.valor}
          className={`rango__opcion ${valor === r.valor ? 'rango__opcion--activa' : ''}`}
          onClick={() => onChange(r.valor)}
        >
          {r.etiqueta}
        </button>
      ))}
    </div>
  );
}
