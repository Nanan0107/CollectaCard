import psyduck from '../assets/psyduck.png';

/** Estado «sin resultados» (E1) con mascota decorativa. */
export default function EstadoVacio({ titulo, children, acciones }) {
  return (
    <section className="estado-vacio" role="status">
      <img src={psyduck} alt="" className="estado-vacio__mascota" width="140" height="180" />
      <div className="estado-vacio__texto">
        <h2>{titulo}</h2>
        <div className="estado-vacio__cuerpo">{children}</div>
        {acciones && <div className="estado-vacio__acciones">{acciones}</div>}
      </div>
    </section>
  );
}
