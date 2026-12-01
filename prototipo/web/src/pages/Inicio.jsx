import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Buscador from '../components/Buscador';
import TarjetaCarta from '../components/TarjetaCarta';
import { TituloSeccion, TramaPuntos } from '../components/Decoraciones';
import { buscarCartas, obtenerRecientes } from '../services/catalogo';
import squirtle from '../assets/squirtle.png';

const SUGERENCIAS = ['Charizard', 'Pikachu', 'Mew', '4/102'];
const DESTACADAS = 8;

export default function Inicio() {
  const recientes = obtenerRecientes();
  // Cartas más valiosas del catálogo: se muestran sin necesidad de buscar.
  const [valiosas, setValiosas] = useState({ cargando: true, cartas: [], error: false });
  const [reintento, setReintento] = useState(0);

  useEffect(() => {
    document.title = 'CollectaCard · Precios de cartas Pokémon';
    let vigente = true;
    setValiosas((v) => ({ ...v, cargando: true, error: false }));
    buscarCartas({ orden: 'precio-desc' })
      .then((d) => vigente && setValiosas({ cargando: false, cartas: d.resultados.slice(0, DESTACADAS), error: false }))
      .catch(() => vigente && setValiosas({ cargando: false, cartas: [], error: true }));
    return () => {
      vigente = false;
    };
  }, [reintento]);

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

      <section className="contenedor seccion-recientes" aria-labelledby="titulo-valiosas" aria-busy={valiosas.cargando}>
        <div className="seccion-inicio__cabecera">
          <TituloSeccion id="titulo-valiosas">Cartas más valiosas</TituloSeccion>
          <Link className="enlace" to="/catalogo?orden=precio-desc">
            Ver todas
          </Link>
        </div>
        {valiosas.error ? (
          <div className="seccion-inicio__aviso" role="alert">
            <p>No pudimos cargar las cartas destacadas. Intenta de nuevo o usa el buscador.</p>
            <button type="button" className="boton boton--contorno" onClick={() => setReintento((n) => n + 1)}>
              Reintentar
            </button>
          </div>
        ) : (
          <div className="cuadricula">
            {valiosas.cargando
              ? Array.from({ length: DESTACADAS }, (_, i) => <div key={i} className="imagen-carta imagen-carta--cargando" />)
              : valiosas.cartas.map((c) => <TarjetaCarta key={c.id} carta={c} />)}
          </div>
        )}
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
