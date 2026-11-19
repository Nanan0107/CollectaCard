import { Link } from 'react-router-dom';
import ImagenCarta from './ImagenCarta';
import ChipTipo from './ChipTipo';
import { variantePrincipal } from '../services/catalogo';
import { fechaCorta, formatearPrecio, haceDias } from '../utils/formato';

/** Tarjeta de resultado: toda la tarjeta es un enlace al detalle. */
export default function TarjetaCarta({ carta, desde }) {
  const v = variantePrincipal(carta);
  return (
    <Link to={`/carta/${carta.id}`} state={desde ? { desde } : undefined} className="tarjeta-carta">
      <ImagenCarta carta={carta} />
      <div className="tarjeta-carta__textos">
        <ChipTipo tipo={carta.tipo} supertipo={carta.supertipo} />
        <p className="tarjeta-carta__nombre">{carta.nombre}</p>
        <p className="tarjeta-carta__meta">
          {carta.expansion} · {carta.numero} · {carta.rareza}
        </p>
        <p className="tarjeta-carta__precio">
          <span className="tarjeta-carta__monto">{v.precio == null ? 'Sin precio' : formatearPrecio(v.precio)}</span>
          {v.actualizadoHaceDias != null && (
            <span className="tarjeta-carta__fecha">{fechaCorta(haceDias(v.actualizadoHaceDias))}</span>
          )}
        </p>
      </div>
    </Link>
  );
}
