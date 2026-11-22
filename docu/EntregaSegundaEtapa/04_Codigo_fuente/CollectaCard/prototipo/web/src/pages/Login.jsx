import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import CampoTexto from '../components/CampoTexto';
import Boton from '../components/Boton';
import { Destello, TramaPuntos } from '../components/Decoraciones';
import { useAuth } from '../context/AuthContext';
import { useAviso } from '../components/Aviso';
import { useFormulario } from './useFormulario';
import { validarContrasenaLogin, validarCorreo } from '../utils/validaciones';
import { USUARIO_DEMO } from '../services/auth';
import squirtle from '../assets/squirtle.png';

/** Ruta interna segura para volver después de iniciar sesión. */
export function destinoSeguro(valor) {
  return valor && valor.startsWith('/') && !valor.startsWith('//') ? valor : '/coleccion';
}

export default function Login() {
  const { usuario, entrar } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const avisar = useAviso();
  const siguiente = destinoSeguro(params.get('siguiente'));
  const [errorGeneral, setErrorGeneral] = useState(null);
  const [enviando, setEnviando] = useState(false);

  const { valores, props, validarTodo } = useFormulario(
    { correo: '', contrasena: '' },
    { correo: (v) => validarCorreo(v.correo), contrasena: (v) => validarContrasenaLogin(v.contrasena) },
  );

  useEffect(() => {
    document.title = 'Iniciar sesión · CollectaCard';
  }, []);

  useEffect(() => {
    if (usuario && !enviando) navigate(siguiente, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function enviar(e) {
    e.preventDefault();
    setErrorGeneral(null);
    if (!validarTodo()) return;
    setEnviando(true);
    try {
      const s = await entrar(valores);
      avisar(`¡Hola, ${s.nombre}!`);
      navigate(siguiente, { replace: true });
    } catch (err) {
      const extra = err.restantes != null && err.restantes <= 3 ? ` Te quedan ${err.restantes} intentos.` : '';
      setErrorGeneral(err.message + extra);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="pagina-formulario">
      <TramaPuntos className="pagina-formulario__trama pagina-formulario__trama--1" />
      <TramaPuntos className="pagina-formulario__trama pagina-formulario__trama--2" />
      <div className="pagina-formulario__marco">
        <Destello className="pagina-formulario__destello" />
        <form className="tarjeta-formulario" onSubmit={enviar} noValidate aria-labelledby="titulo-login">
          <h1 id="titulo-login">Iniciar sesión</h1>
          <p className="tarjeta-formulario__intro">Solo necesitas cuenta para guardar tu colección.</p>
          {location.state?.aviso && !errorGeneral && <p className="alerta alerta--info">{location.state.aviso}</p>}
          {errorGeneral && (
            <p className="alerta alerta--error" role="alert">
              {errorGeneral}
            </p>
          )}
          <CampoTexto etiqueta="Correo electrónico" type="email" autoComplete="email" placeholder="tucorreo@ejemplo.com" {...props('correo')} />
          <CampoTexto etiqueta="Contraseña" type="password" autoComplete="current-password" {...props('contrasena')} />
          <Boton type="submit" bloque cargando={enviando}>
            Entrar
          </Boton>
          <Link className="enlace" to={`/registro${params.get('siguiente') ? `?siguiente=${encodeURIComponent(siguiente)}` : ''}`}>
            ¿No tienes cuenta? Crear cuenta
          </Link>
          <p className="tarjeta-formulario__demo">
            Prototipo · cuenta de demostración: <strong>{USUARIO_DEMO.correo}</strong> / <strong>{USUARIO_DEMO.contrasena}</strong>
          </p>
        </form>
        <img src={squirtle} alt="" className="pagina-formulario__mascota" width="200" height="220" />
      </div>
    </div>
  );
}
