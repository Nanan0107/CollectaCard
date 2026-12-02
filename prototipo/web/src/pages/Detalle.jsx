import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import ImagenCarta from '../components/ImagenCarta';
import ChipTipo from '../components/ChipTipo';
import Selector from '../components/Selector';
import Boton from '../components/Boton';
import Migas from '../components/Migas';
import PestanasRango from '../components/PestanasRango';
import GraficaPrecios from '../components/GraficaPrecios';
import TablaPrecios from '../components/TablaPrecios';
import SelectorCantidad from '../components/SelectorCantidad';
import EstadoVacio from '../components/EstadoVacio';
import { Destello, TituloSeccion, TramaPuntos } from '../components/Decoraciones';
import { IconoReloj } from '../components/Iconos';
import { useAuth } from '../context/AuthContext';
import { useAviso } from '../components/Aviso';
import { obtenerCarta } from '../services/catalogo';
import { obtenerHistorial, precioDeVariante, RANGOS } from '../services/precios';
import PanelTendencia from '../components/PanelTendencia';
import { agregarElemento } from '../services/coleccion';
import { antiguedad, fechaLarga, formatearPrecio } from '../utils/formato';

export default function Detalle() {
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { usuario } = useAuth();
  const avisar = useAviso();

  const [carta, setCarta] = useState(null);
  const [errorCarta, setErrorCarta] = useState(null);
  const [reintentoCarta, setReintentoCarta] = useState(0);
  const [historial, setHistorial] = useState({ cargando: true, serie: [], error: null });
  const [reintento, setReintento] = useState(0);
  const [verTabla, setVerTabla] = useState(false);
  const [cantidad, setCantidad] = useState(1);
  const [agregando, setAgregando] = useState(false);

  const rango = params.get('rango') || '30';
  const variante = params.get('variante') || carta?.variantes.find((v) => v.precio != null)?.nombre || carta?.variantes[0].nombre;

  useEffect(() => {
    let vigente = true;
    setCarta(null);
    setErrorCarta(null);
    obtenerCarta(id)
      .then((c) => {
        if (!vigente) return;
        setCarta(c);
        document.title = `${c.nombre} (${c.expansion} ${c.numero}) · CollectaCard`;
      })
      .catch((e) => vigente && setErrorCarta(e));
    return () => {
      vigente = false;
    };
  }, [id, reintentoCarta]);

  useEffect(() => {
    if (!carta) return undefined;
    let vigente = true;
    setHistorial((h) => ({ ...h, cargando: true, error: null }));
    obtenerHistorial(carta.id, variante, rango)
      .then((serie) => vigente && setHistorial({ cargando: false, serie, error: null }))
      .catch((error) => vigente && setHistorial({ cargando: false, serie: [], error }));
    return () => {
      vigente = false;
    };
  }, [carta, variante, rango, reintento]);

  function cambiarParam(clave, valor) {
    const nuevos = new URLSearchParams(params);
    nuevos.set(clave, valor);
    setParams(nuevos, { replace: true });
  }

  async function agregar() {
    if (!usuario) {
      navigate(`/login?siguiente=${encodeURIComponent(location.pathname + location.search)}`, {
        state: { aviso: 'Inicia sesión para agregar cartas a tu colección.' },
      });
      return;
    }
    setAgregando(true);
    try {
      const r = await agregarElemento(usuario.correo, { cartaId: carta.id, variante, cantidad });
      avisar(r.yaExistia ? `Sumaste ${cantidad} a ${carta.nombre} en tu colección.` : `${carta.nombre} se agregó a tu colección.`);
      setCantidad(1);
    } catch (e) {
      avisar(e.message, 'error');
    } finally {
      setAgregando(false);
    }
  }

  if (errorCarta && errorCarta.codigo !== 'NO_ENCONTRADA') {
    // Escenario E4 de RF-09: el servidor no respondió; la carta puede existir.
    return (
      <div className="contenedor pagina">
        <EstadoVacio
          titulo="No pudimos cargar esta carta"
          acciones={<Boton onClick={() => setReintentoCarta((n) => n + 1)}>Reintentar</Boton>}
        >
          <p role="alert">{errorCarta.message}</p>
        </EstadoVacio>
      </div>
    );
  }

  if (errorCarta) {
    return (
      <div className="contenedor pagina">
        <EstadoVacio titulo="No encontramos esa carta" acciones={<Boton to="/catalogo">Ir al catálogo</Boton>}>
          <p>Es posible que el enlace esté incompleto o que la carta no forme parte del catálogo.</p>
        </EstadoVacio>
      </div>
    );
  }

  if (!carta) {
    return (
      <div className="contenedor detalle" aria-busy="true">
        <div className="detalle__imagen">
          <div className="imagen-carta imagen-carta--grande imagen-carta--cargando" />
        </div>
        <div className="detalle__info">
          <span className="esqueleto esqueleto--titulo" />
          <span className="esqueleto" />
          <span className="esqueleto esqueleto--precio" />
        </div>
      </div>
    );
  }

  const precio = precioDeVariante(carta, variante);
  const desactualizado = precio.antiguedadDias != null && precio.antiguedadDias >= 1;
  const desde = location.state?.desde;
  const etiquetaRango = RANGOS.find((r) => r.valor === rango)?.etiqueta;
  const serie = historial.serie;
  const descripcionGrafica =
    serie.length > 1
      ? `Precio de ${carta.nombre} (${variante}) en ${etiquetaRango.toLowerCase()}: de ${formatearPrecio(serie[0].precio)} a ${formatearPrecio(serie[serie.length - 1].precio)}.`
      : '';

  return (
    <div className="contenedor">
      <Migas
        items={[
          { etiqueta: 'Catálogo', to: '/catalogo' },
          ...(desde?.q ? [{ etiqueta: `Resultados para «${desde.q}»`, to: `/catalogo?q=${encodeURIComponent(desde.q)}` }] : []),
          { etiqueta: carta.nombre },
        ]}
      />
      <Link to={desde?.q ? `/catalogo?q=${encodeURIComponent(desde.q)}` : '/catalogo'} className="migas-movil">
        ‹ {desde?.q ? 'Resultados' : 'Catálogo'}
      </Link>

      <div className="detalle">
        <div className="detalle__imagen">
          <div className="marco-carta">
            <Destello className="marco-carta__destello" />
            <ImagenCarta carta={carta} tamano="grande" />
            <TramaPuntos className="marco-carta__trama" />
          </div>
        </div>

        <div className="detalle__info">
          <div className="detalle__titulo">
            <h1>{carta.nombre}</h1>
            <ChipTipo tipo={carta.tipo} supertipo={carta.supertipo} />
          </div>
          <p className="detalle__meta">
            {carta.expansion} · {carta.numero} · {carta.rareza} · {carta.supertipo}
            {carta.subtipo ? ` (${carta.subtipo})` : ''}
          </p>

          <div className="detalle__precio-fila">
            <div className="detalle__precio">
              <p className="detalle__precio-etiqueta">Precio de mercado</p>
              <p className="detalle__precio-valor">{precio.precio == null ? 'Sin precio' : formatearPrecio(precio.precio)}</p>
            </div>
            <Selector
              estilo="variante"
              etiqueta="Variante"
              valor={variante}
              onChange={(v) => cambiarParam('variante', v)}
              opciones={carta.variantes.map((v) => ({ valor: v.nombre, etiqueta: v.nombre }))}
            />
          </div>

          {precio.precio != null ? (
            <p className="detalle__fuente">
              {precio.fuente} · actualizado el {fechaLarga(precio.actualizado)} · referencia de ventas recientes, sin distinguir
              condición física.
            </p>
          ) : (
            <p className="detalle__fuente">TCGplayer no ha publicado precios para esta variante. Prueba con otra variante.</p>
          )}
          {desactualizado && (
            <p className="etiqueta-aviso">
              <IconoReloj /> Precio de {antiguedad(precio.antiguedadDias)}
            </p>
          )}

          <div className="detalle__agregar">
            {usuario && <SelectorCantidad valor={cantidad} onChange={setCantidad} etiqueta="Cantidad a agregar" />}
            <Boton onClick={agregar} cargando={agregando}>
              Agregar a mi colección
            </Boton>
            {!usuario && <span className="detalle__nota">Requiere iniciar sesión</span>}
          </div>

          <hr className="separador" />

          <section aria-labelledby="titulo-historial" className="historial">
            <div className="historial__cabecera">
              <TituloSeccion id="titulo-historial">Historial de precios</TituloSeccion>
              <PestanasRango valor={rango} onChange={(r) => cambiarParam('rango', r)} />
            </div>

            {precio.precio == null ? (
              <div className="panel panel--vacio">
                <p>
                  <strong>Sin historial para esta variante.</strong> Cuando TCGplayer publique precios, aparecerán aquí.
                </p>
              </div>
            ) : historial.error ? (
              <div className="panel panel--vacio" role="alert">
                <p>No pudimos cargar los precios. Intenta de nuevo.</p>
                <Boton variante="contorno" onClick={() => setReintento((n) => n + 1)}>
                  Reintentar
                </Boton>
              </div>
            ) : historial.cargando && serie.length === 0 ? (
              <div className="panel panel--cargando" aria-busy="true">
                <span className="esqueleto esqueleto--grafica" />
                <p>Cargando historial…</p>
              </div>
            ) : serie.length < 2 ? (
              <div className="panel panel--vacio">
                <p>Aún no hay suficientes registros en este periodo. Prueba con un rango más amplio.</p>
              </div>
            ) : (
              <div className={`panel ${historial.cargando ? 'panel--actualizando' : ''}`}>
                {verTabla ? <TablaPrecios serie={serie} /> : <GraficaPrecios serie={serie} descripcion={descripcionGrafica} />}
              </div>
            )}
            {precio.precio != null && serie.length > 1 && (
              <button type="button" className="enlace" onClick={() => setVerTabla((v) => !v)} aria-pressed={verTabla}>
                {verTabla ? 'Ver como gráfica' : 'Ver como tabla'}
              </button>
            )}
          </section>

          <PanelTendencia cartaId={carta.id} variante={variante} rango={rango} etiquetaRango={etiquetaRango} />
          <Boton variante="contorno" to={`/asistente?carta=${encodeURIComponent(carta.id)}&nombre=${encodeURIComponent(carta.nombre)}`}>
            Preguntar al asistente por esta carta
          </Boton>
        </div>
      </div>
    </div>
  );
}
