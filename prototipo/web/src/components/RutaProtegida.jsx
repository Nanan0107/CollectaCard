import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

/** Exige sesión activa; si no la hay, envía a /login y vuelve después (RNF-19). */
export default function RutaProtegida({ children }) {
  const { usuario } = useAuth();
  const location = useLocation();
  if (!usuario) {
    const siguiente = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?siguiente=${siguiente}`} replace state={{ aviso: 'Inicia sesión para ver tu colección.' }} />;
  }
  return children;
}
