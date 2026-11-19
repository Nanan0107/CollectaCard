import { Link } from 'react-router-dom';

/** Migas de pan: [{etiqueta, to}] — el último elemento es la página actual. */
export default function Migas({ items }) {
  return (
    <nav className="migas" aria-label="Ruta de navegación">
      <ol>
        {items.map((it, i) => (
          <li key={i}>
            {it.to && i < items.length - 1 ? (
              <Link to={it.to}>{it.etiqueta}</Link>
            ) : (
              <span aria-current="page">{it.etiqueta}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
