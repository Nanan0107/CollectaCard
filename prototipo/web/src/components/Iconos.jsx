// Íconos SVG en línea (decorativos: aria-hidden).
const base = { fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true };

export const IconoBuscar = (p) => (
  <svg viewBox="0 0 22 22" width="22" height="22" {...base} {...p}>
    <circle cx="9.6" cy="9.6" r="6" />
    <path d="M19.25 19.25l-5.4-5.4" />
  </svg>
);

export const IconoFlecha = (p) => (
  <svg viewBox="0 0 16 16" width="16" height="16" {...base} {...p}>
    <path d="M4 6l4 4 4-4" />
  </svg>
);

export const IconoImagen = (p) => (
  <svg viewBox="0 0 44 44" width="44" height="44" {...base} strokeWidth="2.75" {...p}>
    <rect x="5.5" y="7.3" width="33" height="29.3" rx="3.7" />
    <circle cx="15.6" cy="17.4" r="3.7" />
    <path d="M38.5 27.5l-9.2-9.2L9.2 36.7" />
  </svg>
);

export const IconoMenu = (p) => (
  <svg viewBox="0 0 24 24" width="26" height="26" {...base} strokeWidth="2.5" {...p}>
    <path d="M3 6h18M3 12h18M3 18h18" />
  </svg>
);

export const IconoCerrar = (p) => (
  <svg viewBox="0 0 24 24" width="16" height="16" {...base} strokeWidth="2.5" {...p}>
    <path d="M6 6l12 12M18 6L6 18" />
  </svg>
);

export const IconoUsuario = (p) => (
  <svg viewBox="0 0 24 24" width="28" height="28" {...base} {...p}>
    <circle cx="12" cy="12" r="10" />
    <circle cx="12" cy="10" r="3.2" />
    <path d="M6.2 18.4c1.3-2.2 3.4-3.4 5.8-3.4s4.5 1.2 5.8 3.4" />
  </svg>
);

export const IconoReloj = (p) => (
  <svg viewBox="0 0 24 24" width="14" height="14" {...base} {...p}>
    <circle cx="12" cy="13" r="8" />
    <path d="M12 9v4l2 2M9 2h6" />
  </svg>
);

export const IconoCheck = (p) => (
  <svg viewBox="0 0 24 24" width="18" height="18" {...base} strokeWidth="3" {...p}>
    <path d="M5 12.5l4.5 4.5L19 7.5" />
  </svg>
);
