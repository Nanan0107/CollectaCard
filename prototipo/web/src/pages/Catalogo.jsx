import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import Selector from '../components/Selector';
import TarjetaCarta from '../components/TarjetaCarta';
import EstadoVacio from '../components/EstadoVacio';
import Boton from '../components/Boton';
import { TituloSeccion, TramaPuntos } from '../components/Decoraciones';
import { IconoCerrar } from '../components/Iconos';
import { buscarCartas, obtenerFiltros, ORDENES } from '../services/catalogo';

const SIN_OPCIONES = { expansiones: [], rarezas: [], tipos: ['Pokémon', 'Entrenador', 'Energía'] };

function definirFiltros(opciones) {
  return [
    { clave: 'expansion', etiqueta: 'Expansión', opciones: opciones.expansiones, todas: 'Todas' },
    { clave: 'rareza', etiqueta: 'Rareza', opciones: opciones.rarezas, todas: 'Todas' },
    { clave: 'tipo', etiqueta: 'Tipo', opciones: opciones.tipos, todas: 'Todos' },
  ];
}

export default function Catalogo() {
  const [params, setParams] = useSearchParams();
  const q = params.get('q') || '';
  const filtros = { expansion: params.get('expansion') || '', rareza: params.get('rareza') || '', tipo: params.get('tipo') || '' };
  const orden = params.get('orden') || 'nombre-asc';
  const pagina = Number(params.get('pagina')) || 1;

  const [estado, setEstado] = useState({ cargando: true, datos: null, error: null });
  const [panelAbierto, setPanelAbierto] = useState(false);
  const botonFiltros = useRef(null);
  const botonCerrarFiltros = useRef(null);

  // Panel de filtros en móvil (PA-01): al abrir, el foco entra al panel; Escape o «Cerrar» lo cierran
  // y el foco vuelve al botón «Filtros».
  useEffect(() => {
    if (!panelAbierto) return undefined;
    botonCerrarFiltros.current?.focus();
    const alPresionar = (e) => {
      if (e.key === 'Escape') cerrarPanel();
    };
    document.addEventListener('keydown', alPresionar);
    return () => document.removeEventListener('keydown', alPresionar);
  }, [panelAbierto]);

  function cerrarPanel() {
    setPanelAbierto(false);
    botonFiltros.current?.focus();
  }
  const [opciones, setOpciones] = useState(SIN_OPCIONES);
  const [reintento, setReintento] = useState(0);
  const FILTROS = definirFiltros(opciones);

  useEffect(() => {
    obtenerFiltros().then(setOpciones).catch(() => setOpciones(SIN_OPCIONES));
  }, []);

  useEffect(() => {
    let vigente = true;
    setEstado((e) => ({ ...e, cargando: true, error: null }));
    buscarCartas({ q, ...filtros, supertipo: filtros.tipo, orden, pagina })
      .then((datos) => vigente && setEstado({ cargando: false, datos, error: null }))
      .catch((error) => vigente && setEstado({ cargando: false, datos: null, error }));
    document.title = q ? `Resultados para «${q}» · CollectaCard` : 'Catálogo · CollectaCard';
    return () => {
      vigente = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.toString(), reintento]);

  function cambiar(clave, valor) {
    const nuevos = new URLSearchParams(params);
    if (valor) nuevos.set(clave, valor);
    else nuevos.delete(clave);
    if (clave !== 'pagina') nuevos.delete('pagina');
    setParams(nuevos);
  }

  function limpiarFiltros() {
    const nuevos = new URLSearchParams();
    if (q) nuevos.set('q', q);
    if (orden !== 'nombre-asc') nuevos.set('orden', orden);
    setParams(nuevos);
  }

  const activos = FILTROS.filter((f) => filtros[f.clave]);
  const { datos, cargando, error } = estado;
  const total = datos?.total ?? 0;
  const resumen = [
    `${total} ${total === 1 ? 'carta' : 'cartas'}`,
    ...activos.map((f) => filtros[f.clave]),
    'precio de mercado TCGplayer (USD)',
  ].join(' · ');
  const sugerencia = datos && total === 0 ? datos.sugerencia : null;

  return (
    <div className="contenedor catalogo">
      <aside className={`filtros ${panelAbierto ? 'filtros--abierto' : ''}`} aria-label="Filtros" id="panel-filtros">
        <div className="filtros__cabecera">
          <TituloSeccion>Filtros</TituloSeccion>
          <button
            ref={botonCerrarFiltros}
            type="button"
            className="filtros__cerrar"
            onClick={cerrarPanel}
            aria-label="Cerrar filtros"
          >
            <IconoCerrar width="22" height="22" />
          </button>
        </div>
        {FILTROS.map((f) => (
          <Selector
            key={f.clave}
            etiqueta={f.etiqueta}
            valor={filtros[f.clave]}
            onChange={(v) => cambiar(f.clave, v)}
            opciones={[{ valor: '', etiqueta: f.todas }, ...f.opciones.map((o) => ({ valor: o, etiqueta: o }))]}
          />
        ))}
        <button type="button" className="enlace" onClick={limpiarFiltros} disabled={!activos.length}>
          Limpiar filtros
        </button>
        <Boton className="filtros__aplicar" bloque onClick={() => setPanelAbierto(false)}>
          Ver {total} {total === 1 ? 'carta' : 'cartas'}
        </Boton>
      </aside>

      <section className="catalogo__resultados" aria-labelledby="titulo-resultados" aria-busy={cargando}>
        <div className="banner">
          <TramaPuntos className="banner__trama" />
          <h1 id="titulo-resultados">{q ? `Resultados para «${q}»` : 'Catálogo de cartas'}</h1>
          <p>{cargando && !datos ? 'Buscando…' : resumen}</p>
        </div>

        <div className="catalogo__barra">
          <button
            ref={botonFiltros}
            type="button"
            className="boton boton--amarillo catalogo__boton-filtros"
            aria-expanded={panelAbierto}
            aria-controls="panel-filtros"
            onClick={() => setPanelAbierto(true)}
          >
            Filtros{activos.length ? ` (${activos.length})` : ''}
          </button>
          {activos.map((f) => (
            <button key={f.clave} type="button" className="chip-filtro" onClick={() => cambiar(f.clave, '')}>
              {filtros[f.clave]} <IconoCerrar width="12" height="12" />
              <span className="solo-lector">Quitar filtro {f.etiqueta}</span>
            </button>
          ))}
          <Selector
            estilo="compacto"
            etiqueta="Ordenar:"
            valor={orden}
            onChange={(v) => cambiar('orden', v === 'nombre-asc' ? '' : v)}
            opciones={Object.entries(ORDENES).map(([valor, etiqueta]) => ({ valor, etiqueta }))}
            className="catalogo__orden"
          />
        </div>

        {error && (
          <div className="alerta alerta--error" role="alert">
            <p>{error.mensaje || error.message}</p>
            {error.codigo !== 'ENTRADA_INVALIDA' && (
              <Boton variante="contorno" onClick={() => setReintento((n) => n + 1)}>
                Reintentar
              </Boton>
            )}
          </div>
        )}

        {cargando && !datos && !error && (
          <div className="cuadricula" aria-hidden="true">
            {Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="tarjeta-carta tarjeta-carta--esqueleto">
                <div className="imagen-carta imagen-carta--cargando" />
                <div className="tarjeta-carta__textos">
                  <span className="esqueleto esqueleto--chip" />
                  <span className="esqueleto" />
                  <span className="esqueleto esqueleto--corto" />
                </div>
              </div>
            ))}
          </div>
        )}

        {datos && total === 0 && (
          <EstadoVacio
            titulo="Psyduck buscó por todas partes…"
            acciones={
              <>
                {sugerencia && <Boton to={`/catalogo?q=${encodeURIComponent(sugerencia)}`}>Buscar «{sugerencia}»</Boton>}
                {activos.length > 0 && (
                  <Boton variante="amarillo" onClick={limpiarFiltros}>
                    Limpiar filtros
                  </Boton>
                )}
                {!sugerencia && !activos.length && <Boton to="/catalogo">Ver todo el catálogo</Boton>}
              </>
            }
          >
            <p>
              …pero no encontró cartas{q ? ` para «${q}»` : ' con esos filtros'}.{' '}
              {sugerencia ? `Revisa la ortografía (¿quisiste decir «${sugerencia}»?)` : 'Revisa la ortografía'}
              {activos.length ? ' o quita algún filtro' : ''}. Tu búsqueda se conserva.
            </p>
          </EstadoVacio>
        )}

        {datos && total > 0 && (
          <>
            <div className={`cuadricula ${cargando ? 'cuadricula--actualizando' : ''}`}>
              {datos.resultados.map((c) => (
                <TarjetaCarta key={c.id} carta={c} desde={q ? { q } : null} />
              ))}
            </div>
            <div className="paginacion">
              <p>
                Mostrando {(datos.pagina - 1) * datos.porPagina + 1}–{Math.min(datos.pagina * datos.porPagina, total)} de {total}
              </p>
              {datos.paginas > 1 && (
                <nav aria-label="Páginas de resultados" className="paginacion__nav">
                  <button type="button" className="boton boton--contorno" disabled={datos.pagina <= 1} onClick={() => cambiar('pagina', String(datos.pagina - 1))}>
                    Anterior
                  </button>
                  <span>
                    Página {datos.pagina} de {datos.paginas}
                  </span>
                  <button
                    type="button"
                    className="boton boton--contorno"
                    disabled={datos.pagina >= datos.paginas}
                    onClick={() => cambiar('pagina', String(datos.pagina + 1))}
                  >
                    Siguiente
                  </button>
                </nav>
              )}
            </div>
          </>
        )}
      </section>
      {panelAbierto && <div className="velo" onClick={cerrarPanel} aria-hidden="true" />}
    </div>
  );
}
