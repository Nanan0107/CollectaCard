import { useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { AvisoProvider } from './components/Aviso';
import Encabezado from './components/Encabezado';
import Pie from './components/Pie';
import RutaProtegida from './components/RutaProtegida';
import Inicio from './pages/Inicio';
import Catalogo from './pages/Catalogo';
import Detalle from './pages/Detalle';
import Login from './pages/Login';
import Registro from './pages/Registro';
import Coleccion from './pages/Coleccion';
import NoEncontrado from './pages/NoEncontrado';
import Asistente from './pages/Asistente';

function AlCambiarRuta() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <AuthProvider>
      <AvisoProvider>
        <AlCambiarRuta />
        <a href="#contenido" className="saltar">
          Saltar al contenido
        </a>
        <Encabezado />
        <main id="contenido" tabIndex={-1}>
          <Routes>
            <Route path="/" element={<Inicio />} />
            <Route path="/catalogo" element={<Catalogo />} />
            <Route path="/carta/:id" element={<Detalle />} />
            <Route path="/login" element={<Login />} />
            <Route path="/registro" element={<Registro />} />
            <Route
              path="/coleccion"
              element={
                <RutaProtegida>
                  <Coleccion />
                </RutaProtegida>
              }
            />
            <Route
              path="/asistente"
              element={
                <RutaProtegida>
                  <Asistente />
                </RutaProtegida>
              }
            />
            <Route path="*" element={<NoEncontrado />} />
          </Routes>
        </main>
        <Pie />
      </AvisoProvider>
    </AuthProvider>
  );
}
