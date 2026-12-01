import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import ImagenCarta from '../components/ImagenCarta';
import SelectorCantidad from '../components/SelectorCantidad';
import EstadoVacio from '../components/EstadoVacio';
import Boton from '../components/Boton';
import DialogoConfirmar from '../components/DialogoConfirmar';
import { TramaPuntos } from '../components/Decoraciones';
import { IconoReloj } from '../components/Iconos';
import { useAuth } from '../context/AuthContext';
import { useAviso } from '../components/Aviso';
import { actualizarCantidad, obtenerColeccion, quitarElemento, resumir } from '../services/coleccion';
import { antiguedad, fechaLarga, formatearPrecio } from '../utils/formato';
import squirtle from '../assets/squirtle.png';

export default function Coleccion() {
  const { usuario } = useAuth();
  const avisar = useAviso();
  const [lista, setLista] = useState(null);
  const [porQuitar, setPorQuitar] = useState(null);
  const titulo = useRef(null);

  const cargar = useCallback(() => obtenerColeccion(usuario.correo).then(setLista), [usuario.correo]);

  useEffect(() => {
    document.title = 'Mi colección · CollectaCard';
    cargar();
  }, [cargar]);

  async function cambiarCantidad(elemento, cantidad) {
    // Actualización optimista: el total cambia de inmediato.
    setLista((l) =>
      l.map((e) => (e.id === elemento.id ? { ...e, cantidad, valor: e.precio == null ? null : Math.round(e.precio * cantidad * 100) / 100 } : e)),
    );
    try {
      await actualizarCantidad(usuario.correo, elemento.id, cantidad);
    } catch (err) {
      avisar(err.message, 'error');
      cargar();
    }
  }

  async function confirmarQuitar() {
    const e = porQuitar;
    setPorQuitar(null);
    await quitarElemento(usuario.correo, e.id);
    setLista((l) => l.filter((x) => x.id !== e.id));
    avisar(`${e.carta.nombre} se quitó de tu colección.`);
    titulo.current?.focus(); // el botón «Quitar» desapareció: el foco no debe perderse (PA-01)
  }

  if (!lista) {
    return (
      <div className="contenedor pagina" aria-busy="true">
        <div className="banner banner--coleccion">
          <span className="esqueleto esqueleto--titulo" />
        </div>
      </div>
    );
  }

  const r = resumir(lista);

  return (
    <div className="contenedor pagina">
      <section className="banner banner--coleccion" aria-labelledby="titulo-coleccion">
        <img src={squirtle} alt="" className="banner__mascota" width="96" height="106" />
        <div className="banner__texto">
          <h1 id="titulo-coleccion" ref={titulo} tabIndex={-1}>
            Mi colección
          </h1>
          <p>
            {r.elementos} {r.elementos === 1 ? 'elemento' : 'elementos'} · {r.cartas} {r.cartas === 1 ? 'carta' : 'cartas'} · privada
          </p>
        </div>
        <TramaPuntos className="banner__trama banner__trama--centro" />
        <div className="total" aria-live="polite">
          <p className="total__etiqueta">Valor total estimado</p>
          <p className="total__valor">{formatearPrecio(r.total)}</p>
          {r.sinPrecio > 0 && (
            <p className="total__nota">
              Excluye {r.sinPrecio} {r.sinPrecio === 1 ? 'carta' : 'cartas'} sin precio
            </p>
          )}
        </div>
      </section>

      {lista.length === 0 ? (
        <EstadoVacio titulo="Tu colección está vacía" acciones={<Boton to="/catalogo">Explorar el catálogo</Boton>}>
          <p>Busca una carta y usa «Agregar a mi colección» para empezar a calcular su valor estimado.</p>
        </EstadoVacio>
      ) : (
        <div className="tabla-coleccion">
          <table>
            <caption className="solo-lector">Cartas de tu colección con su valor estimado</caption>
            <thead>
              <tr>
                <th scope="col">Carta</th>
                <th scope="col">Cantidad</th>
                <th scope="col">Último precio</th>
                <th scope="col">Valor</th>
                <th scope="col">
                  <span className="solo-lector">Acciones</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {lista.map((e) => (
                <tr key={e.id}>
                  <td className="tabla-coleccion__celda-carta">
                    <div className="tabla-coleccion__carta">
                    <ImagenCarta carta={e.carta} tamano="mini" />
                    <div>
                      <Link to={`/carta/${e.carta.id}?variante=${encodeURIComponent(e.variante)}`} className="tabla-coleccion__nombre">
                        {e.carta.nombre}
                      </Link>
                      <p className="tabla-coleccion__meta">
                        {e.carta.expansion} · {e.carta.numero} · {e.variante}
                      </p>
                    </div>
                    </div>
                  </td>
                  <td data-etiqueta="Cantidad">
                    <SelectorCantidad valor={e.cantidad} onChange={(n) => cambiarCantidad(e, n)} etiqueta={`Cantidad de ${e.carta.nombre}`} />
                  </td>
                  <td data-etiqueta="Último precio">
                    {e.precio == null ? (
                      <div>
                        <p className="tabla-coleccion__precio tabla-coleccion__precio--sin">Sin precio</p>
                        <p className="tabla-coleccion__fecha">sin registro</p>
                      </div>
                    ) : e.antiguedadDias >= 1 ? (
                      <div className="precio-desactualizado">
                        <p className="tabla-coleccion__precio">{formatearPrecio(e.precio)}</p>
                        <p className="tabla-coleccion__fecha">
                          <IconoReloj /> {antiguedad(e.antiguedadDias)}
                        </p>
                      </div>
                    ) : (
                      <div>
                        <p className="tabla-coleccion__precio">{formatearPrecio(e.precio)}</p>
                        <p className="tabla-coleccion__fecha">{fechaLarga(e.actualizado)}</p>
                      </div>
                    )}
                  </td>
                  <td data-etiqueta="Valor" className="tabla-coleccion__valor">
                    {e.valor == null ? '—' : formatearPrecio(e.valor)}
                  </td>
                  <td>
                    <button type="button" className="enlace enlace--peligro" onClick={() => setPorQuitar(e)}>
                      Quitar<span className="solo-lector"> {e.carta.nombre}</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="nota-pie">Valor estimado = cantidad × último precio de mercado de la variante. Referencia informativa, no una tasación.</p>

      <DialogoConfirmar
        abierto={Boolean(porQuitar)}
        titulo="¿Quitar de tu colección?"
        textoConfirmar="Quitar"
        onConfirmar={confirmarQuitar}
        onCancelar={() => setPorQuitar(null)}
      >
        {porQuitar && (
          <p>
            Se quitará <strong>{porQuitar.carta.nombre}</strong> ({porQuitar.variante}, {porQuitar.cantidad}{' '}
            {porQuitar.cantidad === 1 ? 'copia' : 'copias'}) de tu colección.
          </p>
        )}
      </DialogoConfirmar>
    </div>
  );
}
