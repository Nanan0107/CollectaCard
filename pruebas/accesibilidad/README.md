# Pruebas de accesibilidad y robustez del frontend (PA-01, PA-02, RF-09 E4)

Pruebas automatizadas con Firefox (Selenium) contra el sistema levantado con `docker compose up --build`.
Los resultados de la última ejecución están en `resultados/`.

| Script | Qué verifica | Resultado |
|---|---|---|
| `axe_pantallas.py` | axe-core (WCAG 2.0, 2.1 y 2.2, niveles A y AA) en 15 pantallas y estados: inicio, catálogo, búsqueda, sin resultados, detalle y vista de tabla, login, registro con errores, 404, colección con sesión, asistente vacío y con respuesta, y catálogo y asistente en móvil | 0 violaciones |
| `teclado_y_foco.py` | Enlace «Saltar al contenido», foco visible, menú móvil y panel de filtros (Escape y retorno del foco), diálogo modal (foco inicial en «Cancelar», recorrido con Tab, Escape, reapertura, confirmar y destino del foco) | 18/18 |
| `reflujo.py` | Sin desplazamiento horizontal en 9 pantallas (incluye el asistente con una respuesta real) × 8 anchos (320 a 1280 px; 320 px equivale a zoom al 400 % y 640 px al 200 %) | 72/72 |
| `asistente_teclado.py` | Asistente solo con teclado y semántica para lector de pantalla: etiqueta y ayuda del campo, `role=log` con `aria-live`, anuncio «consultando» (`role=status`), validación con `role=alert` y `aria-invalid`, foco de vuelta al campo, Mayús+Enter, propuesta confirmada con teclado y anuncio del resultado, conversación restaurada, «Nueva conversación» | 20/20 |
| `fallos_api.py` | Con la API detenida, cada pantalla muestra «No pudimos conectar con el servidor» y Reintentar; al volver la API, Reintentar recupera la página | Correcto |
| `contraste.py` | Razón de contraste de 29 pares de colores del sistema de diseño | 29/29 ≥ mínimo AA |

## Ejecutar

Requisitos: Python 3, `pip install selenium` y `npm install axe-core@4.10.2` (en una carpeta aparte), y Firefox local **o** el\nnavegador en Docker (sin instalar nada en el equipo):

```bash
docker run -d --name cc-firefox --network collectacard_default --shm-size 2g -p 4444:4444 selenium/standalone-firefox
export SELENIUM_REMOTO=http://localhost:4444 URL_LOCAL=http://localhost:8080   # y usar http://web como URL base
```

```bash
docker compose up --build -d                     # desde la raíz del repositorio; abre http://localhost:8080
python pruebas/accesibilidad/axe_pantallas.py http://localhost:8080 ruta/a/node_modules/axe-core/axe.min.js resultados.json
python pruebas/accesibilidad/teclado_y_foco.py http://localhost:8080
python pruebas/accesibilidad/reflujo.py http://localhost:8080
python pruebas/accesibilidad/contraste.py
# fallos_api.py detiene y vuelve a iniciar el contenedor de la API:
python pruebas/accesibilidad/fallos_api.py http://localhost:8080 caida capturas/
python pruebas/accesibilidad/fallos_api.py http://localhost:8080 vuelta capturas/ "docker compose"
```

`teclado_y_foco.py` y `fallos_api.py` usan la cuenta demo y **quitan un elemento de su colección**; para
restaurarla: `docker compose exec api python -m scripts.crear_usuario_demo`.

## Límites

- Las pruebas automáticas no sustituyen la revisión con un lector de pantalla real. La estructura que este
  necesita (roles, nombres accesibles, regiones `aria-live`, encabezados, tabla equivalente a la gráfica) la
  verifica axe; la escucha con NVDA o Orca queda como revisión manual pendiente.
- El contraste de texto sobre imágenes (cartas) no se puede medir automáticamente.

## Protocolo manual con NVDA (Windows, Firefox o Chrome)

NVDA es gratuito (nvaccess.org). Con la cuenta demo, solo teclado; anotar lo que se escucha en cada paso.

| # | Acción | Debe anunciar |
|---|---|---|
| 1 | Abrir el inicio y pulsar Tab | «Saltar al contenido, enlace» |
| 2 | Tecla D (puntos de referencia) | Navegación «Principal» y región principal |
| 3 | Catálogo: buscar «charizard» y Enter | El número de resultados (región `aria-live`) |
| 4 | Abrir filtros, Escape | El panel se cierra y el foco vuelve al botón «Filtros» |
| 5 | Detalle de carta: «Ver como tabla» | Tabla con encabezados de columna Fecha/Precio |
| 6 | Colección: «Quitar», Escape y luego confirmar | Diálogo con su título; «Cancelar» enfocado; aviso «se quitó» |
| 7 | Asistente: escribir una pregunta y Enter | «El asistente está consultando los datos…» y después la respuesta |
| 8 | Asistente: propuesta «Confirmar y agregar» | Nombre del botón y luego «… se agregó a tu colección» |
| 9 | Asistente: enviar vacío | «Escribe un mensaje» y el campo como «no válido» |
