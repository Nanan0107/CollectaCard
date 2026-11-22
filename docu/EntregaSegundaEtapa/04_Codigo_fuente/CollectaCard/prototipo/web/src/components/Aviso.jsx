import { createContext, useCallback, useContext, useRef, useState } from 'react';
import { IconoCheck } from './Iconos';

const AvisoContext = createContext(() => {});

/** Notificación breve (toast) anunciada con role="status". */
export function AvisoProvider({ children }) {
  const [aviso, setAviso] = useState(null);
  const temporizador = useRef();

  const mostrar = useCallback((texto, tipo = 'exito') => {
    clearTimeout(temporizador.current);
    setAviso({ texto, tipo, id: Date.now() });
    temporizador.current = setTimeout(() => setAviso(null), 3500);
  }, []);

  return (
    <AvisoContext.Provider value={mostrar}>
      {children}
      <div className="aviso-zona" role="status" aria-live="polite">
        {aviso && (
          <div key={aviso.id} className={`aviso aviso--${aviso.tipo}`}>
            {aviso.tipo === 'exito' && <IconoCheck />}
            {aviso.texto}
          </div>
        )}
      </div>
    </AvisoContext.Provider>
  );
}

export const useAviso = () => useContext(AvisoContext);
