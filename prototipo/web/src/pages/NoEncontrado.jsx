import EstadoVacio from '../components/EstadoVacio';
import Boton from '../components/Boton';

export default function NoEncontrado() {
  return (
    <div className="contenedor pagina">
      <EstadoVacio titulo="Esta página no existe" acciones={<Boton to="/">Ir al inicio</Boton>}>
        <p>Psyduck buscó por todas partes, pero la dirección que abriste no corresponde a ninguna página de CollectaCard.</p>
      </EstadoVacio>
    </div>
  );
}
