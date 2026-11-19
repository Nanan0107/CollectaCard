const CLASES = {
  Agua: 'agua', Fuego: 'fuego', Psíquico: 'psiquico', Eléctrico: 'electrico', Planta: 'planta',
  Lucha: 'lucha', Incoloro: 'incoloro', Oscuro: 'oscuro', Metal: 'metal', Dragón: 'dragon',
};

/** Chip de tipo de energía; si la carta no tiene tipo muestra el supertipo. */
export default function ChipTipo({ tipo, supertipo }) {
  const texto = tipo || supertipo;
  if (!texto) return null;
  return <span className={`chip-tipo chip-tipo--${CLASES[tipo] || 'incoloro'}`}>{texto}</span>;
}
