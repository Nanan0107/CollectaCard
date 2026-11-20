# CollectaCard · Prototipo web

Prototipo navegable en **React + Vite** basado en las pantallas *v1.2* del Figma
«CollectaCard – Mockup». Los datos son **simulados en el navegador** (`src/data`, `src/services`):
no necesita backend ni base de datos. Las imágenes de las cartas se cargan desde
`images.pokemontcg.io` y, si fallan, se muestra el respaldo «Imagen no disponible».

## Ejecutar

Requiere Node 18 o superior.

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # genera dist/
```

Cuenta de demostración: `demo@collectacard.test` / `demo1234` (ya tiene 5 cartas en su colección).
Las cuentas nuevas, la sesión y la colección se guardan en `localStorage` de ese navegador.

## Pantallas y rutas

| Ruta | Pantalla (frame del Figma) |
|---|---|
| `/` | Inicio |
| `/catalogo?q=&expansion=&rareza=&tipo=&orden=&pagina=` | Catálogo / Sin resultados (E1) |
| `/carta/:id?variante=&rango=` | Detalle de carta (gráfica y tabla del historial) |
| `/login` | Iniciar sesión — foco y error |
| `/registro` | Crear cuenta |
| `/coleccion` | Mi colección (requiere sesión) |

Responsive: escritorio (1366), tableta (768) y móvil (390).

## Validaciones (`src/utils/validaciones.js`)

- Búsqueda: 1–60 caracteres, sin `< > { }`; `4/102` busca por número de carta.
- Inicio de sesión: correo válido y contraseña de al menos 8 caracteres; mensaje genérico ante
  credenciales incorrectas y bloqueo de 15 min tras 5 intentos fallidos.
- Registro: nombre de 2 a 40 caracteres, correo válido y no registrado, contraseña de 8 o más
  caracteres con letras y números, y confirmación igual.
- Colección: cantidad entera de 1 a 999.

Los errores se muestran al salir del campo y al enviar; el foco va al primer campo con error.

## Estructura

```
src/
  styles/        tokens.css (variables del Figma) y global.css
  assets/        logo, mascotas y decoraciones exportadas del Figma
  data/          catálogo e historial simulados
  services/      catálogo, precios, auth y colección (simulan la API con Promises)
  context/       sesión del usuario
  components/    componentes UI reutilizables
  pages/         pantallas
  utils/         formato y validaciones
```

Para conectar la API Flask (`../api`) basta con reemplazar las funciones de `src/services`
por llamadas `fetch` a las rutas equivalentes.
