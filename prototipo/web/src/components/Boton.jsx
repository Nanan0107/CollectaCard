import { Link } from 'react-router-dom';

/**
 * Botón v1.2. variante: 'primario' (azul), 'amarillo', 'blanco', 'contorno'.
 * Si recibe `to` se renderiza como enlace de React Router.
 */
export default function Boton({ variante = 'primario', to, cargando = false, bloque = false, className = '', children, ...props }) {
  const clases = `boton boton--${variante} ${bloque ? 'boton--bloque' : ''} ${className}`.trim();
  if (to) {
    return (
      <Link to={to} className={clases} {...props}>
        {children}
      </Link>
    );
  }
  return (
    <button
      className={clases}
      aria-busy={cargando || undefined}
      aria-disabled={props.disabled || cargando || undefined}
      {...props}
      disabled={props.disabled || cargando}
    >
      {cargando && <span className="boton__spinner" aria-hidden="true" />}
      {children}
    </button>
  );
}
