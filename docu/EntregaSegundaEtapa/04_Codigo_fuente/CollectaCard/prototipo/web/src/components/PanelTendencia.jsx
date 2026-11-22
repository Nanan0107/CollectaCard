import { useEffect, useState } from 'react';
import Boton from './Boton';
import { TituloSeccion } from './Decoraciones';
import { obtenerTendencia } from '../services/precios';
import { fechaDesdeISO, fechaLarga, formatearPrecio } from '../utils/formato';

const CLASIFICACION = {
  al_alza: { texto: 'Al alza', flecha: '↗', clase: 'sube' },
  a_la_baja: { texto: 'A la baja', flecha: '↘', clase: 'baja' },
  estable: { texto: 'Estable', flecha: '→', clase: 'estable' },
};

function porcentaje(valor) {
  const signo = valor > 0 ? '+' : valor < 0 ? '−' : '';
  return `${signo}${Math.abs(valor).toLocaleString('es-CR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`;
}

/** Resumen del Agente Analista de Tendencias (RF-14). Descriptivo: no recomienda comprar ni vender. */
export default function PanelTendencia({ cartaId, variante, rango, etiquetaRango }) {
  const [estado, setEstado] = useState({ cargando: true, datos: null, error: null });
  const [reintento, setReintento] = useState(0);

  useEffect(() => {
    let vigente = true;
    setEstado((e) => ({ ...e, cargando: true, error: null }));
    obtenerTendencia(cartaId, variante, rango)
      .then((datos) => vigente && setEstado({ cargando: false, datos, error: null }))
      .catch((error) => vigente && setEstado({ cargando: false, datos: null, error }));
    return () => {
      vigente = false;
    };
  }, [cartaId, variante, rango, reintento]);

  const { cargando, datos, error } = estado;
  let contenido;
  if (error) {
    contenido = (
      <div role="alert">
        <p>No pudimos calcular la tendencia. Intenta de nuevo.</p>
        <Boton variante="contorno" onClick={() => setReintento((n) => n + 1)}>
          Reintentar
        </Boton>
      </div>
    );
  } else if (cargando && !datos) {
    contenido = <p aria-busy="true">Analizando el historial…</p>;
  } else if (datos.estado !== 'suficiente') {
    contenido = <p>{datos.mensaje}</p>;
  } else {
    const c = CLASIFICACION[datos.clasificacion];
    contenido = (
      <>
        <p className={`tendencia__titular tendencia__titular--${c.clase}`}>
          <span className="tendencia__flecha" aria-hidden="true">
            {c.flecha}
          </span>
          <strong>
            {c.texto}: {porcentaje(datos.variacion_pct)}
          </strong>{' '}
          en {etiquetaRango?.toLowerCase() === 'todo' ? 'todo el historial' : etiquetaRango?.toLowerCase()}
        </p>
        <p>
          De {formatearPrecio(datos.precio_inicial)} a {formatearPrecio(datos.precio_final)} ({datos.n_usados} registros
          {datos.n_atipicos ? `; ${datos.n_atipicos} atípicos excluidos` : ''}, del {fechaLarga(fechaDesdeISO(datos.desde))} al{' '}
          {fechaLarga(fechaDesdeISO(datos.hasta))}).
        </p>
        <dl className="tendencia__datos">
          <div>
            <dt>Mínimo</dt>
            <dd>
              {formatearPrecio(datos.minimo.precio)} <small>({fechaLarga(fechaDesdeISO(datos.minimo.fecha))})</small>
            </dd>
          </div>
          <div>
            <dt>Máximo</dt>
            <dd>
              {formatearPrecio(datos.maximo.precio)} <small>({fechaLarga(fechaDesdeISO(datos.maximo.fecha))})</small>
            </dd>
          </div>
          <div>
            <dt>Volatilidad</dt>
            <dd>{datos.volatilidad_pct.toLocaleString('es-CR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %</dd>
          </div>
        </dl>
      </>
    );
  }

  return (
    <section aria-labelledby="titulo-tendencia" className={`tendencia ${cargando && datos ? 'panel--actualizando' : ''}`}>
      <TituloSeccion id="titulo-tendencia">Tendencia del precio</TituloSeccion>
      <div className="panel tendencia__panel" aria-live="polite">
        {contenido}
        <p className="tendencia__leyenda">{datos?.leyenda || 'Indicador descriptivo; no es una recomendación de compra o venta.'}</p>
      </div>
    </section>
  );
}
