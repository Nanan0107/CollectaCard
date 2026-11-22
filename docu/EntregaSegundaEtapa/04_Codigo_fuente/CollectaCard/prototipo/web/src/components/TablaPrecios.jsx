import { fechaLarga, formatearPrecio } from '../utils/formato';

/** Historial como tabla: alternativa accesible a la gráfica (RF-07). */
export default function TablaPrecios({ serie }) {
  const filas = [...serie].reverse();
  return (
    <div className="tabla-precios" tabIndex={0} role="region" aria-label="Historial de precios en tabla">
      <table>
        <thead>
          <tr>
            <th scope="col">Fecha</th>
            <th scope="col">Precio de mercado</th>
            <th scope="col">Cambio</th>
          </tr>
        </thead>
        <tbody>
          {filas.map((p, i) => {
            const anterior = filas[i + 1];
            const cambio = anterior ? p.precio - anterior.precio : null;
            return (
              <tr key={p.fecha.toISOString()}>
                <td>{fechaLarga(p.fecha)}</td>
                <td>{formatearPrecio(p.precio)}</td>
                <td className={cambio > 0 ? 'sube' : cambio < 0 ? 'baja' : ''}>
                  {cambio == null ? '—' : `${cambio > 0 ? '+' : cambio < 0 ? '−' : ''}${formatearPrecio(Math.abs(cambio)).replace('US$ ', '')}`}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
