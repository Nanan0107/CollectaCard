import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import * as auth from '../services/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  // Se muestra el usuario recordado de inmediato y se confirma con el servidor (RF-12).
  const [usuario, setUsuario] = useState(() => auth.sesionActual());

  useEffect(() => {
    auth.verificarSesion().then(setUsuario);
  }, []);

  // Cualquier respuesta 401 de la API (sesión cerrada, revocada o expirada por inactividad) cierra la sesión aquí.
  useEffect(() => {
    const perdida = () => {
      auth.olvidarSesion();
      setUsuario(null);
    };
    window.addEventListener('cc:sesion-perdida', perdida);
    return () => window.removeEventListener('cc:sesion-perdida', perdida);
  }, []);

  const entrar = useCallback(async (datos) => {
    const u = await auth.iniciarSesion(datos);
    setUsuario(u);
    return u;
  }, []);

  const registrar = useCallback(async (datos) => {
    const u = await auth.registrarUsuario(datos);
    setUsuario(u);
    return u;
  }, []);

  const salir = useCallback(async () => {
    await auth.cerrarSesion();
    setUsuario(null);
  }, []);

  const valor = useMemo(() => ({ usuario, entrar, registrar, salir }), [usuario, entrar, registrar, salir]);
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
