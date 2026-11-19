// Catálogo simulado. En la versión real estos datos vienen de la API Flask
// (GET /api/cartas), que a su vez lee el catálogo local cargado por el ETL.
// Las imágenes son las oficiales de la Pokémon TCG API (images.pokemontcg.io).

// images.small (~245 px) para tarjetas e images.large (_hires) para el detalle.
const img = (set, numero) => ({
  chica: `https://images.pokemontcg.io/${set}/${numero}.png`,
  grande: `https://images.pokemontcg.io/${set}/${numero}_hires.png`,
});

export const EXPANSIONES = ['Base', 'Jungle', 'Fossil', 'Neo Genesis', 'Noble Victories', '151'];
export const RAREZAS = ['Común', 'Poco común', 'Rare', 'Rare Holo', 'Double Rare', 'Ultra Rare'];
export const SUPERTIPOS = ['Pokémon', 'Entrenador', 'Energía'];

// precio: precio de mercado (USD) de la variante; null = sin registro de precio.
// actualizadoHaceDias: antigüedad del último precio (0 = hoy).
export const CARTAS = [
  {
    id: 'base1-1', nombre: 'Alakazam', expansion: 'Base', numero: '1/102', rareza: 'Rare Holo',
    tipo: 'Psíquico', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '1999-01-09',
    imagen: img('base1', 1),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 67.0, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 389.99, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-2', nombre: 'Blastoise', expansion: 'Base', numero: '2/102', rareza: 'Rare Holo',
    tipo: 'Agua', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '1999-01-09',
    imagen: img('base1', 2),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 129.5, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 1450.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-4', nombre: 'Charizard', expansion: 'Base', numero: '4/102', rareza: 'Rare Holo',
    tipo: 'Fuego', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '1999-01-09',
    imagen: img('base1', 4),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 412.0, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 6850.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-10', nombre: 'Mewtwo', expansion: 'Base', numero: '10/102', rareza: 'Rare Holo',
    tipo: 'Psíquico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-01-09',
    imagen: img('base1', 10),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 54.2, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 310.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-15', nombre: 'Venusaur', expansion: 'Base', numero: '15/102', rareza: 'Rare Holo',
    tipo: 'Planta', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '1999-01-09',
    imagen: img('base1', 15),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 98.4, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 980.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-16', nombre: 'Zapdos', expansion: 'Base', numero: '16/102', rareza: 'Rare Holo',
    tipo: 'Eléctrico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-01-09',
    imagen: img('base1', 16),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 41.3, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 265.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-58', nombre: 'Pikachu', expansion: 'Base', numero: '58/102', rareza: 'Común',
    tipo: 'Eléctrico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-01-09',
    imagen: img('base1', 58),
    variantes: [
      { nombre: 'Unlimited Normal', precio: 6.85, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Normal', precio: 48.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-63', nombre: 'Squirtle', expansion: 'Base', numero: '63/102', rareza: 'Común',
    tipo: 'Agua', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-01-09',
    imagen: img('base1', 63),
    variantes: [
      { nombre: '1st Edition Normal', precio: 14.26, actualizadoHaceDias: 0 },
      { nombre: 'Unlimited Normal', precio: 3.9, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'base1-91', nombre: 'Bill', expansion: 'Base', numero: '91/102', rareza: 'Común',
    tipo: null, supertipo: 'Entrenador', subtipo: 'Objeto', lanzamiento: '1999-01-09',
    imagen: img('base1', 91),
    variantes: [{ nombre: 'Unlimited Normal', precio: 0.95, actualizadoHaceDias: 0 }],
  },
  {
    id: 'base1-102', nombre: 'Water Energy', expansion: 'Base', numero: '102/102', rareza: 'Común',
    tipo: null, supertipo: 'Energía', subtipo: 'Básica', lanzamiento: '1999-01-09',
    imagen: img('base1', 102),
    variantes: [{ nombre: 'Unlimited Normal', precio: 0.6, actualizadoHaceDias: 0 }],
  },
  {
    id: 'base2-10', nombre: 'Scyther', expansion: 'Jungle', numero: '10/64', rareza: 'Rare Holo',
    tipo: 'Planta', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-06-16',
    imagen: img('base2', 10),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 32.1, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 145.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'fossil-2', nombre: 'Articuno', expansion: 'Fossil', numero: '2/62', rareza: 'Rare Holo',
    tipo: 'Agua', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-10-10',
    imagen: img('base3', 2),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 99.0, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 240.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'fossil-5', nombre: 'Gengar', expansion: 'Fossil', numero: '5/62', rareza: 'Rare Holo',
    tipo: 'Psíquico', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '1999-10-10',
    imagen: img('base3', 5),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 58.75, actualizadoHaceDias: 1 },
      { nombre: '1st Edition Holofoil', precio: 210.0, actualizadoHaceDias: 1 },
    ],
  },
  {
    id: 'fossil-15', nombre: 'Zapdos', expansion: 'Fossil', numero: '15/62', rareza: 'Rare Holo',
    tipo: 'Eléctrico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '1999-10-10',
    imagen: img('base3', 15),
    variantes: [{ nombre: 'Unlimited Holofoil', precio: 44.9, actualizadoHaceDias: 0 }],
  },
  {
    id: 'neo1-17', nombre: 'Typhlosion', expansion: 'Neo Genesis', numero: '17/111', rareza: 'Rare Holo',
    tipo: 'Fuego', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '2000-12-16',
    imagen: img('neo1', 17),
    variantes: [
      { nombre: 'Unlimited Holofoil', precio: 74.2, actualizadoHaceDias: 0 },
      { nombre: '1st Edition Holofoil', precio: 520.0, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'neo1-56', nombre: 'Cyndaquil', expansion: 'Neo Genesis', numero: '56/111', rareza: 'Común',
    tipo: 'Fuego', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '2000-12-16',
    imagen: img('neo1', 56),
    variantes: [
      { nombre: 'Unlimited Normal', precio: null, actualizadoHaceDias: null },
      { nombre: '1st Edition Normal', precio: 7.4, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'bw3-41', nombre: 'Eelektrik', expansion: 'Noble Victories', numero: '41/101', rareza: 'Poco común',
    tipo: 'Eléctrico', supertipo: 'Pokémon', subtipo: 'Fase 1', lanzamiento: '2011-11-16',
    imagen: img('bw3', 41),
    variantes: [
      { nombre: 'Normal', precio: 1.1, actualizadoHaceDias: 3 },
      { nombre: 'Reverse Holofoil', precio: 6.4, actualizadoHaceDias: 3 },
    ],
  },
  {
    id: 'sv3pt5-25', nombre: 'Pikachu', expansion: '151', numero: '25/165', rareza: 'Común',
    tipo: 'Eléctrico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '2023-09-22',
    imagen: img('sv3pt5', 25),
    variantes: [
      { nombre: 'Normal', precio: 0.42, actualizadoHaceDias: 0 },
      { nombre: 'Reverse Holofoil', precio: 1.85, actualizadoHaceDias: 0 },
    ],
  },
  {
    id: 'sv3pt5-150', nombre: 'Mewtwo ex', expansion: '151', numero: '150/165', rareza: 'Double Rare',
    tipo: 'Psíquico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '2023-09-22',
    imagen: img('sv3pt5', 150),
    variantes: [{ nombre: 'Holofoil', precio: 3.75, actualizadoHaceDias: 0 }],
  },
  {
    id: 'sv3pt5-151', nombre: 'Mew ex', expansion: '151', numero: '151/165', rareza: 'Double Rare',
    tipo: 'Psíquico', supertipo: 'Pokémon', subtipo: 'Básico', lanzamiento: '2023-09-22',
    imagen: img('sv3pt5', 151),
    variantes: [{ nombre: 'Holofoil', precio: 185.0, actualizadoHaceDias: 0 }],
  },
  {
    id: 'sv3pt5-6', nombre: 'Charizard ex', expansion: '151', numero: '6/165', rareza: 'Double Rare',
    tipo: 'Fuego', supertipo: 'Pokémon', subtipo: 'Fase 2', lanzamiento: '2023-09-22',
    imagen: img('sv3pt5', 6),
    variantes: [{ nombre: 'Holofoil', precio: 8.9, actualizadoHaceDias: 0 }],
  },
];
