import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import Buscador from '../components/Buscador';
import TarjetaCarta from '../components/TarjetaCarta';
import { TituloSeccion, TramaPuntos } from '../components/Decoraciones';
import { obtenerRecientes } from '../services/catalogo';
import squirtle from '../assets/squirtle.png';

const SUGERENCIAS = ['Charizard', 'Pikachu', 'Mew', '4/102'];

export default function Inicio() {
  const recientes = obtenerRecientes();
  useEffect(() => {
    document.title = 'CollectaCard · Precios de cartas Pokémon';
  }, []);

  return (
    <>
      <section className="portada">
        <TramaPuntos className="portada__trama portada__trama--1" />
        <TramaPuntos className="portada__trama portada__trama--2" />
        <div className="portada__mensaje">
          <h1>¿Cuánto vale tu carta Pokémon?</h1>
          <p>Consulta el precio de mercado actual y cómo ha cambiado, con datos de TCGplayer en USD.</p>
          <Buscador estilo="portada" placeholder="Nombre o número de carta (ej. Charizard, 4/102)" />
          <div className="sugerencias">
            <span>Prueba:</span>
            {SUGERENCIAS.map((s) => (
              <Link key={s} className="sugerencia" to={`/catalogo?q=${encodeURIComponent(s)}`}>
                {s}
              </Link>
            ))}
          </div>
        </div>
        <img src={squirtle} alt="" className="portada__mascota" width="200" height="220" />
      </section>

      {recientes.length > 0 && (
        <section className="contenedor seccion-recientes" aria-labelledby="titulo-recientes">
          <TituloSeccion id="titulo-recientes">Consultadas recientemente</TituloSeccion>
          <div className="cuadricula">
            {recientes.map((c) => (
              <TarjetaCarta key={c.id} carta={c} />
            ))}
          </div>
        </section>
      )}
    </>
  );
}
