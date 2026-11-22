import { useState } from 'react';
import { IconoImagen } from './Iconos';

/**
 * Imagen oficial de la carta (proporción 63×88). Estados del componente del
 * Figma: Cargando (esqueleto), Imagen y Sin imagen (respaldo con texto).
 */
export default function ImagenCarta({ carta, tamano = 'normal', className = '' }) {
  const src = carta.imagen && (tamano === 'grande' ? carta.imagen.grande : carta.imagen.chica);
  const [estado, setEstado] = useState(src ? 'cargando' : 'error');
  const descripcion = `${carta.nombre} · ${carta.expansion} ${carta.numero}`;

  return (
    <div className={`imagen-carta imagen-carta--${tamano} imagen-carta--${estado} ${className}`}>
      {estado !== 'error' && (
        <img
          src={src}
          alt={`Carta ${carta.nombre}, ${carta.expansion} ${carta.numero}`}
          loading="lazy"
          onLoad={() => setEstado('lista')}
          onError={() => setEstado('error')}
        />
      )}
      {estado === 'error' && (
        <div className="imagen-carta__respaldo" role="img" aria-label={`Imagen no disponible: ${descripcion}`}>
          {tamano !== 'mini' && (
            <>
              <IconoImagen className="imagen-carta__icono" />
              <p className="imagen-carta__titulo">Imagen no disponible</p>
              <p className="imagen-carta__texto">{descripcion}</p>
            </>
          )}
          {tamano === 'mini' && <IconoImagen width="16" height="16" />}
        </div>
      )}
    </div>
  );
}
