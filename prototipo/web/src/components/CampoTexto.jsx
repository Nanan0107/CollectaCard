import { forwardRef, useId, useState } from 'react';

/** Campo de formulario con etiqueta, ayuda y error accesibles. */
const CampoTexto = forwardRef(function CampoTexto({ etiqueta, error, ayuda, type = 'text', id, ...props }, ref) {
  const autoId = useId();
  const campoId = id || autoId;
  const idError = `${campoId}-error`;
  const idAyuda = `${campoId}-ayuda`;
  const [visible, setVisible] = useState(false);
  const esContrasena = type === 'password';
  const descripcion = [error && idError, ayuda && idAyuda].filter(Boolean).join(' ') || undefined;

  return (
    <div className={`campo ${error ? 'campo--error' : ''}`}>
      <label className="campo__etiqueta" htmlFor={campoId}>
        {etiqueta}
      </label>
      <div className="campo__control">
        <input
          ref={ref}
          id={campoId}
          type={esContrasena && visible ? 'text' : type}
          className="campo__input"
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={descripcion}
          {...props}
        />
        {esContrasena && (
          <button
            type="button"
            className="campo__ver"
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
            aria-pressed={visible}
          >
            {visible ? 'Ocultar' : 'Mostrar'}
          </button>
        )}
      </div>
      {ayuda && !error && (
        <p className="campo__ayuda" id={idAyuda}>
          {ayuda}
        </p>
      )}
      {error && (
        <p className="campo__mensaje-error" id={idError} role="alert">
          {error}
        </p>
      )}
    </div>
  );
});

export default CampoTexto;
