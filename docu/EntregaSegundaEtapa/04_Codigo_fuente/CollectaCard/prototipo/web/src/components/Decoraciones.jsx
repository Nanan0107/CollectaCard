import trama from '../assets/trama-puntos.svg';
import destello from '../assets/destello.svg';

/** Trama de puntos (semitono). Siempre con opacidad baja y aria-hidden. */
export function TramaPuntos({ className = '' }) {
  return <img src={trama} alt="" aria-hidden="true" className={`trama-puntos ${className}`} />;
}

export function Destello({ className = '' }) {
  return <img src={destello} alt="" aria-hidden="true" className={`destello ${className}`} />;
}

export function TituloSeccion({ children, nivel = 2, id }) {
  const Etiqueta = `h${nivel}`;
  return (
    <div className="titulo-seccion">
      <Etiqueta id={id}>{children}</Etiqueta>
      <span className="titulo-seccion__barra" aria-hidden="true" />
    </div>
  );
}
