import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import Boton from '../components/Boton';
import TarjetaCarta from '../components/TarjetaCarta';
import { useAuth } from '../context/AuthContext';
import { useAviso } from '../components/Aviso';
import { agregarElemento } from '../services/coleccion';
import {
  LARGO_MAX_MENSAJE,
  enviarMensaje,
  guardarConversacion,
  leerConversacion,
  validarMensaje,
} from '../services/agente';

const SUGERENCIAS = [
  '¿Cuánto vale mi colección y cuáles son mis cartas más valiosas?',
  '¿Cómo ha variado el precio del Charizard de Base Set en 30 días?',
  'Compara Charizard ex de 151 con el Charizard de Base Set.',
  'Busca a Pikachu y dime cuál es la variante más cara.',
];

/** Asistente CollectaCard (RF-18): chat con el agente Gemini, que consulta los datos de la app con herramientas. */
export default function Asistente() {
  const { usuario } = useAuth();
  const avisar = useAviso();
  const [params] = useSearchParams();
  const [turnos, setTurnos] = useState(() => leerConversacion(usuario.correo));
  const [texto, setTexto] = useState(() => {
    const nombre = params.get('nombre');
    return nombre ? `¿Cómo ha variado el precio de ${nombre} (${params.get('carta')}) en los últimos 30 días?` : '';
  });
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [agregadas, setAgregadas] = useState({});
  const campo = useRef(null);
  const final = useRef(null);

  useEffect(() => {
    document.title = 'Asistente · CollectaCard';
  }, []);

  useEffect(() => {
    guardarConversacion(usuario.correo, turnos);
    final.current?.scrollIntoView?.({ block: 'nearest' });
  }, [turnos, usuario.correo]);

  async function enviar(mensaje) {
    const problema = validarMensaje(mensaje);
    if (problema) {
      setError({ mensaje: problema, validacion: true });
      campo.current?.focus();
      return;
    }
    setError(null);
    setEnviando(true);
    try {
      const r = await enviarMensaje(mensaje, turnos);
      setTurnos((t) => [
        ...t,
        { rol: 'user', texto: mensaje.trim() },
        { rol: 'model', texto: r.texto, cartas: r.cartas, acciones: r.acciones, leyenda: r.leyenda },
      ]);
      setTexto('');
    } catch (e) {
      // El texto (también el de una sugerencia) queda en el campo para reintentar sin volver a escribirlo.
      setTexto(mensaje);
      setError({ mensaje: e.message, codigo: e.codigo, campos: e.campos });
    } finally {
      setEnviando(false);
      campo.current?.focus();
    }
  }

  async function confirmarAgregar(accion) {
    const clave = `${accion.cartaId}~${accion.variante}`;
    try {
      await agregarElemento(usuario.correo, accion);
      setAgregadas((a) => ({ ...a, [clave]: true }));
      avisar(`${accion.nombre} (${accion.nombreVariante}) se agregó a tu colección.`);
    } catch (e) {
      avisar(e.message, 'error');
    }
  }

  function nuevaConversacion() {
    setTurnos([]);
    setError(null);
    setAgregadas({});
    campo.current?.focus();
  }

  const restante = LARGO_MAX_MENSAJE - texto.length;

  return (
    <div className="contenedor pagina asistente">
      <div className="asistente__cabecera">
        <div>
          <h1>Asistente</h1>
          <p className="asistente__intro">
            Pregunta por cartas, precios y tu colección. Responde con los datos de CollectaCard (TCGplayer vía TCGdex, USD);
            no da recomendaciones de compra o venta. Funciona con Google Gemini: tus preguntas se envían a Google sin tu
            nombre ni tu correo, así que no escribas datos personales.
          </p>
        </div>
        {turnos.length > 0 && (
          <Boton variante="contorno" type="button" onClick={nuevaConversacion}>
            Nueva conversación
          </Boton>
        )}
      </div>

      <section className="asistente__conversacion" aria-label="Conversación" aria-busy={enviando}>
        {turnos.length === 0 && !enviando && (
          <div className="asistente__sugerencias">
            <p>Prueba con:</p>
            <ul>
              {SUGERENCIAS.map((s) => (
                <li key={s}>
                  <button type="button" className="asistente__sugerencia" onClick={() => enviar(s)}>
                    {s}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* role="log" en un contenedor (no en la lista, que perdería su semántica): se anuncian solo los mensajes nuevos (PA-01). */}
        <div role="log" aria-live="polite" aria-relevant="additions">
          <ol className="asistente__mensajes">
            {turnos.map((t, i) => (
              <li key={i} className={`mensaje mensaje--${t.rol === 'user' ? 'usuario' : 'asistente'}`}>
                <p className="mensaje__autor">{t.rol === 'user' ? 'Tú' : 'Asistente'}</p>
                {/* Texto plano: nunca se interpreta HTML que venga del modelo. */}
                <p className="mensaje__texto">{t.texto}</p>
                {t.acciones?.map((a) => {
                  const hecha = agregadas[`${a.cartaId}~${a.variante}`];
                  return (
                    <div key={`${a.cartaId}~${a.variante}`} className="mensaje__accion">
                      <p>
                        Propuesta: agregar {a.cantidad} × {a.nombre} ({a.nombreVariante}) a tu colección.
                      </p>
                      <Boton type="button" onClick={() => confirmarAgregar(a)} disabled={hecha}>
                        {hecha ? 'Agregada' : 'Confirmar y agregar'}
                      </Boton>
                    </div>
                  );
                })}
                {t.cartas?.length > 0 && (
                  <div className="cuadricula mensaje__cartas">
                    {t.cartas.map((c) => (
                      <TarjetaCarta key={c.id} carta={c} />
                    ))}
                  </div>
                )}
                {t.leyenda && <p className="mensaje__leyenda">{t.leyenda}</p>}
              </li>
            ))}
          </ol>
        </div>
        {enviando && (
          <p className="asistente__pensando" role="status">
            El asistente está consultando los datos…
          </p>
        )}
        <div ref={final} />
      </section>

      {error && (
        <div className="alerta alerta--error asistente__error" role="alert">
          <p>{error.mensaje}</p>
          {!error.validacion && error.codigo !== 'ENTRADA_INVALIDA' && error.codigo !== 'AGENTE_NO_CONFIGURADO' && (
            <Boton variante="contorno" type="button" onClick={() => enviar(texto)} disabled={enviando}>
              Reintentar
            </Boton>
          )}
        </div>
      )}

      <form
        className="asistente__formulario"
        onSubmit={(e) => {
          e.preventDefault();
          enviar(texto);
        }}
      >
        <label htmlFor="mensaje-asistente" className="campo__etiqueta">
          Tu pregunta
        </label>
        <textarea
          id="mensaje-asistente"
          ref={campo}
          className="campo__input asistente__campo"
          rows={2}
          maxLength={LARGO_MAX_MENSAJE}
          value={texto}
          onChange={(e) => {
            setTexto(e.target.value);
            if (error?.validacion) setError(null); // el aviso de validación se retira al corregir
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              enviar(texto);
            }
          }}
          aria-describedby="ayuda-mensaje"
          aria-invalid={error?.validacion || undefined}
        />
        <p id="ayuda-mensaje" className="campo__ayuda">
          Enter envía, Mayús+Enter agrega una línea. Quedan {restante} caracteres.
        </p>
        <Boton type="submit" cargando={enviando} disabled={enviando}>
          Enviar
        </Boton>
      </form>
    </div>
  );
}
