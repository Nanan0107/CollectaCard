import { useEffect, useId, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { IconoBuscar } from './Iconos';
import Boton from './Boton';
import { LARGO_MAX_BUSQUEDA, validarBusqueda } from '../utils/validaciones';

/**
 * Buscador por nombre o número (RF-01, RF-02).
 * estilo: 'barra' (navegación superior) o 'portada' (inicio, con botón «Buscar»).
 */
export default function Buscador({ estilo = 'barra', valorInicial = '', placeholder, autoFocus = false }) {
  const [texto, setTexto] = useState(valorInicial);
  const [error, setError] = useState(null);
  const navigate = useNavigate();
  const id = useId();

  useEffect(() => {
    setTexto(valorInicial);
  }, [valorInicial]);

  function enviar(e) {
    e.preventDefault();
    const err = validarBusqueda(texto);
    setError(err);
    if (err) return;
    navigate(`/catalogo?q=${encodeURIComponent(texto.trim())}`);
  }

  return (
    <form role="search" className={`buscador buscador--${estilo}`} onSubmit={enviar} noValidate>
      <label htmlFor={id} className="solo-lector">
        Buscar cartas por nombre o número
      </label>
      <div className={`buscador__caja ${error ? 'buscador__caja--error' : ''}`}>
        <input
          id={id}
          type="search"
          value={texto}
          maxLength={LARGO_MAX_BUSQUEDA + 10}
          onChange={(e) => {
            setTexto(e.target.value);
            if (error) setError(null);
          }}
          placeholder={placeholder || 'Buscar por nombre o número de carta (ej. 4/102)'}
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
          autoFocus={autoFocus}
          autoComplete="off"
        />
        {estilo === 'portada' ? (
          <Boton type="submit">Buscar</Boton>
        ) : (
          <button type="submit" className="buscador__icono" aria-label="Buscar">
            <IconoBuscar />
          </button>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className="buscador__error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
