import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import CampoTexto from '../components/CampoTexto';
import Boton from '../components/Boton';
import { Destello, TramaPuntos } from '../components/Decoraciones';
import { useAuth } from '../context/AuthContext';
import { useAviso } from '../components/Aviso';
import { useFormulario } from './useFormulario';
import { destinoSeguro } from './Login';
import { validarConfirmacion, validarContrasenaNueva, validarCorreo, validarNombre } from '../utils/validaciones';
import { correoDisponible } from '../services/auth';
import squirtle from '../assets/squirtle.png';

export default function Registro() {
  const { registrar } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const avisar = useAviso();
  const siguiente = destinoSeguro(params.get('siguiente'));
  const [enviando, setEnviando] = useState(false);
  const [errorGeneral, setErrorGeneral] = useState(null);

  const { valores, props, validarTodo, fijarError } = useFormulario(
    { nombre: '', correo: '', contrasena: '', confirmacion: '' },
    {
      nombre: (v) => validarNombre(v.nombre),
      correo: (v) => validarCorreo(v.correo),
      contrasena: (v) => validarContrasenaNueva(v.contrasena),
      confirmacion: (v) => validarConfirmacion(v.contrasena, v.confirmacion),
    },
  );

  useEffect(() => {
    document.title = 'Crear cuenta · CollectaCard';
  }, []);

  // Comprobación asíncrona del correo al salir del campo.
  const propsCorreo = props('correo');
  const onBlurCorreo = async () => {
    propsCorreo.onBlur();
    if (!validarCorreo(valores.correo) && !(await correoDisponible(valores.correo))) {
      fijarError('correo', 'Ya existe una cuenta con ese correo. ¿Quieres iniciar sesión?');
    }
  };

  async function enviar(e) {
    e.preventDefault();
    setErrorGeneral(null);
    if (!validarTodo()) return;
    setEnviando(true);
    try {
      const s = await registrar(valores);
      avisar(`Cuenta creada. ¡Bienvenido, ${s.nombre}!`);
      navigate(siguiente, { replace: true });
    } catch (err) {
      if (err.campo) fijarError(err.campo, err.message);
      else setErrorGeneral(err.message);
    } finally {
      setEnviando(false);
    }
  }

  const fuerza = nivelContrasena(valores.contrasena);

  return (
    <div className="pagina-formulario">
      <TramaPuntos className="pagina-formulario__trama pagina-formulario__trama--1" />
      <TramaPuntos className="pagina-formulario__trama pagina-formulario__trama--2" />
      <div className="pagina-formulario__marco">
        <Destello className="pagina-formulario__destello" />
        <form className="tarjeta-formulario" onSubmit={enviar} noValidate aria-labelledby="titulo-registro">
          <h1 id="titulo-registro">Crear cuenta</h1>
          <p className="tarjeta-formulario__intro">Guarda tu colección y consulta su valor estimado.</p>
          {errorGeneral && (
            <p className="alerta alerta--error" role="alert">
              {errorGeneral}
            </p>
          )}
          <CampoTexto etiqueta="Nombre visible" autoComplete="nickname" placeholder="Tu nombre (2 a 40 caracteres)" maxLength={40} {...props('nombre')} />
          <CampoTexto
            etiqueta="Correo electrónico"
            type="email"
            autoComplete="email"
            placeholder="tucorreo@ejemplo.com"
            {...propsCorreo}
            onBlur={onBlurCorreo}
          />
          <CampoTexto
            etiqueta="Contraseña"
            type="password"
            autoComplete="new-password"
            placeholder="Mínimo 8 caracteres"
            ayuda="Usa al menos 8 caracteres, con letras y números."
            {...props('contrasena')}
          />
          {valores.contrasena && (
            <div className={`fuerza fuerza--${fuerza.nivel}`} aria-live="polite">
              <span className="fuerza__barra" aria-hidden="true">
                <span />
              </span>
              <span className="fuerza__texto">Seguridad: {fuerza.texto}</span>
            </div>
          )}
          <CampoTexto etiqueta="Confirmar contraseña" type="password" autoComplete="new-password" placeholder="Repite la contraseña" {...props('confirmacion')} />
          <Boton type="submit" bloque cargando={enviando}>
            Crear cuenta
          </Boton>
          <Link className="enlace" to="/login">
            ¿Ya tienes cuenta? Iniciar sesión
          </Link>
          <p className="tarjeta-formulario__nota">Tu contraseña se guarda como hash (Argon2id), nunca en texto plano.</p>
        </form>
        <img src={squirtle} alt="" className="pagina-formulario__mascota pagina-formulario__mascota--baja" width="200" height="220" />
      </div>
    </div>
  );
}

function nivelContrasena(c) {
  let puntos = 0;
  if (c.length >= 8) puntos++;
  if (c.length >= 12) puntos++;
  if (/[a-z]/.test(c) && /[A-Z]/.test(c)) puntos++;
  if (/\d/.test(c)) puntos++;
  if (/[^A-Za-z0-9]/.test(c)) puntos++;
  if (puntos <= 2) return { nivel: 'baja', texto: 'baja' };
  if (puntos <= 3) return { nivel: 'media', texto: 'media' };
  return { nivel: 'alta', texto: 'alta' };
}
