import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { fechaCorta, fechaLarga, formatearPrecio } from '../utils/formato';

function Globo({ active, payload }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="grafica__globo">
      <span>{fechaLarga(p.fecha)}</span>
      <strong>{formatearPrecio(p.precio)}</strong>
    </div>
  );
}

/** Gráfica de historial de precios (RF-07). */
export default function GraficaPrecios({ serie, descripcion }) {
  const datos = serie.map((p) => ({ ...p, t: p.fecha.getTime() }));
  const precios = serie.map((p) => p.precio);
  const min = Math.min(...precios);
  const max = Math.max(...precios);
  const margen = Math.max((max - min) * 0.15, max * 0.02);
  const anio = serie.length ? serie[serie.length - 1].fecha.getFullYear() : '';
  // 5 marcas equidistantes en el eje de fechas, como en el mockup.
  const t0 = datos[0]?.t ?? 0;
  const t1 = datos[datos.length - 1]?.t ?? 0;
  // Con pocos días, una marca por registro para no repetir la misma fecha en el eje.
  const marcas = datos.length <= 5 ? datos.map((d) => d.t) : Array.from({ length: 5 }, (_, i) => t0 + ((t1 - t0) * i) / 4);

  return (
    <figure className="grafica" aria-label={descripcion}>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={datos} margin={{ top: 12, right: 16, bottom: 24, left: 8 }}>
          <CartesianGrid vertical={false} stroke="#d1d5db" />
          <XAxis
            dataKey="t"
            type="number"
            scale="time"
            domain={['dataMin', 'dataMax']}
            tickFormatter={(t) => fechaCorta(t)}
            tick={{ fontSize: 12, fill: '#4b5563' }}
            tickLine={false}
            axisLine={false}
            ticks={marcas}
            label={{ value: `Fecha (${anio})`, position: 'insideBottom', offset: -16, fontSize: 12, fontWeight: 700, fill: '#111' }}
          />
          <YAxis
            domain={[Math.max(0, min - margen), max + margen]}
            tickFormatter={(v) => `US$ ${v >= 100 ? Math.round(v) : v.toFixed(v < 10 ? 2 : 0)}`}
            tick={{ fontSize: 12, fill: '#4b5563' }}
            tickLine={false}
            axisLine={false}
            width={72}
            tickCount={4}
          />
          <Tooltip content={<Globo />} cursor={{ stroke: '#231f20', strokeDasharray: '3 3' }} />
          <Line
            type="linear"
            dataKey="precio"
            stroke="#1e55bb"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 5, fill: '#1e55bb', stroke: '#fff', strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
      <figcaption className="solo-lector">{descripcion}</figcaption>
    </figure>
  );
}
