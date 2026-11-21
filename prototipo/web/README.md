# CollectaCard · Frontend web

SPA en **React + Vite** basada en las pantallas *v1.2* del Figma «CollectaCard – Mockup» (ADR-001).
Consume la API REST de `../../backend` (catálogo, precios, tendencia, sesión y colección); no guarda
datos de negocio en el navegador. Las imágenes de las cartas vienen de TCGdex y, si fallan, se muestra
el respaldo «Imagen no disponible» (RF-05).

## Ejecutar

Requiere Node 18 o superior y la API corriendo en `http://localhost:5000` (ver `backend/README.md`).

```bash
npm install
npm run dev        # http://localhost:5173 (reenvía /api y /salud a la API)
npm run build      # genera dist/
```

Si la API está en otra dirección: `VITE_API_URL=http://host:puerto npm run dev`.

Cuenta de demostración (la crea `python -m scripts.crear_usuario_demo` en el backend):
`demo@collectacard.test` / `demo1234`.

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
- Registro: nombre de 2 a 40 caracteres, correo válido, contraseña de 8 a 64 caracteres con letras
  y números, y confirmación igual. Si el correo ya existe, la API responde 409 y el error se muestra
  en el campo.
- Colección: cantidad entera de 1 a 999.

Los errores se muestran al salir del campo y al enviar; el foco va al primer campo con error.
La API aplica las mismas reglas (`backend/app/esquemas.py`): el navegador valida para dar respuesta
inmediata, el servidor para que nadie pueda saltarse las reglas.

## Estructura

```
src/
  styles/        tokens.css (variables del Figma) y global.css
  assets/        logo, mascotas y decoraciones exportadas del Figma
  services/      cliente.js (fetch, CSRF y errores) y un servicio por módulo de la API
  context/       sesión del usuario (se confirma con GET /api/auth/sesion)
  components/    componentes UI reutilizables (incluye PanelTendencia, RF-14)
  pages/         pantallas
  utils/         formato y validaciones
```

## Conexión con la API

| Servicio | Rutas |
|---|---|
| `catalogo.js` | `GET /api/cartas`, `GET /api/cartas/filtros`, `GET /api/cartas/{id}` |
| `precios.js` | `GET /api/cartas/{id}/precios`, `GET /api/cartas/{id}/tendencia` |
| `auth.js` | `POST /api/auth/registro`, `POST /api/auth/login`, `GET /api/auth/sesion`, `POST /api/auth/logout` |
| `coleccion.js` | `GET/POST /api/coleccion`, `PATCH/DELETE /api/coleccion/{carta}/{variante}` |

- La cookie de sesión es HttpOnly; el frontend solo guarda el token CSRF (en `sessionStorage`) y lo
  envía en la cabecera `X-CSRF-Token` en las solicitudes que modifican datos.
- Una respuesta 401 en cualquier ruta cierra la sesión en la interfaz y las rutas protegidas
  redirigen al inicio de sesión.
- Si la API no responde se muestra «No pudimos conectar con el servidor» con un botón Reintentar
  (escenario E4 de RF-09).
