import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import * as auth from '../services/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(() => auth.sesionActual());

  // Renueva la actividad con la interacción y revisa la expiración cada minuto (RF-12).
  useEffect(() => {
    if (!usuario) return undefined;
    const actividad = () => auth.registrarActividad();
    const eventos = ['click', 'keydown'];
    eventos.forEach((e) => window.addEventListener(e, actividad));
    const intervalo = setInterval(() => {
      if (!auth.sesionActual()) setUsuario(null);
    }, 60000);
    return () => {
      eventos.forEach((e) => window.removeEventListener(e, actividad));
      clearInterval(intervalo);
    };
  }, [usuario]);

  const entrar = useCallback(async (datos) => {
    const s = await auth.iniciarSesion(datos);
    setUsuario(s);
    return s;
  }, []);

  const registrar = useCallback(async (datos) => {
    const s = await auth.registrarUsuario(datos);
    setUsuario(s);
    return s;
  }, []);

  const salir = useCallback(() => {
    auth.cerrarSesion();
    setUsuario(null);
  }, []);

  const valor = useMemo(() => ({ usuario, entrar, registrar, salir }), [usuario, entrar, registrar, salir]);
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
