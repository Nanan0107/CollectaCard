import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import Buscador from './Buscador';
import { IconoMenu, IconoCerrar, IconoUsuario } from './Iconos';
import { useAuth } from '../context/AuthContext';
import logo from '../assets/logo.png';

/** Navegación superior v1.2 (una sola navegación; en móvil, menú compacto). */
export default function Encabezado() {
  const { usuario, salir } = useAuth();
  const [menuAbierto, setMenuAbierto] = useState(false);
  const botonMenu = useRef(null);

  // Escape cierra el menú móvil y devuelve el foco al botón que lo abrió (PA-01).
  useEffect(() => {
    if (!menuAbierto) return undefined;
    const alPresionar = (e) => {
      if (e.key === 'Escape') {
        setMenuAbierto(false);
        botonMenu.current?.focus();
      }
    };
    document.addEventListener('keydown', alPresionar);
    return () => document.removeEventListener('keydown', alPresionar);
  }, [menuAbierto]);
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const q = location.pathname === '/catalogo' ? params.get('q') || '' : '';

  useEffect(() => {
    setMenuAbierto(false);
  }, [location.pathname, location.search]);

  function cerrarSesion() {
    salir();
    navigate('/');
  }

  const enlaces = (
    <>
      <NavLink to="/catalogo" className="nav__enlace">
        Catálogo
      </NavLink>
      <NavLink to="/coleccion" className="nav__enlace">
        Mi colección
      </NavLink>
      <NavLink to="/asistente" className="nav__enlace">
        Asistente
      </NavLink>
    </>
  );

  return (
    <header className="encabezado">
      <div className="encabezado__fila">
        <button
          type="button"
          ref={botonMenu}
          className="encabezado__menu"
          aria-label={menuAbierto ? 'Cerrar menú' : 'Abrir menú'}
          aria-expanded={menuAbierto}
          aria-controls="menu-movil"
          onClick={() => setMenuAbierto((v) => !v)}
        >
          {menuAbierto ? <IconoCerrar width="26" height="26" /> : <IconoMenu />}
        </button>
        <Link to="/" className="encabezado__logo" aria-label="CollectaCard, ir al inicio">
          <img src={logo} alt="" width="162" height="34" />
        </Link>
        <div className="encabezado__buscador">
          <Buscador valorInicial={q} />
        </div>
        <nav className="nav" aria-label="Principal">
          {enlaces}
          {usuario ? (
            <button type="button" className="boton boton--blanco" onClick={cerrarSesion}>
              {usuario.nombre} · Salir
            </button>
          ) : (
            <Link to="/login" className="boton boton--blanco">
              Iniciar sesión
            </Link>
          )}
        </nav>
        <Link
          to={usuario ? '/coleccion' : '/login'}
          className="encabezado__usuario"
          aria-label={usuario ? `Mi colección (${usuario.nombre})` : 'Iniciar sesión'}
        >
          <IconoUsuario />
        </Link>
      </div>
      <div className="encabezado__buscador-movil">
        <Buscador valorInicial={q} placeholder="Buscar por nombre o número…" />
      </div>
      {menuAbierto && (
        <nav id="menu-movil" className="menu-movil" aria-label="Menú">
          <NavLink to="/" end className="menu-movil__enlace">
            Inicio
          </NavLink>
          <NavLink to="/catalogo" className="menu-movil__enlace">
            Catálogo
          </NavLink>
          <NavLink to="/coleccion" className="menu-movil__enlace">
            Mi colección
          </NavLink>
          <NavLink to="/asistente" className="menu-movil__enlace">
            Asistente
          </NavLink>
          {usuario ? (
            <button type="button" className="menu-movil__enlace" onClick={cerrarSesion}>
              Cerrar sesión ({usuario.nombre})
            </button>
          ) : (
            <>
              <NavLink to="/login" className="menu-movil__enlace">
                Iniciar sesión
              </NavLink>
              <NavLink to="/registro" className="menu-movil__enlace">
                Crear cuenta
              </NavLink>
            </>
          )}
        </nav>
      )}
    </header>
  );
}
