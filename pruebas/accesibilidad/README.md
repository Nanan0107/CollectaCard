# Pruebas de accesibilidad y robustez del frontend (PA-01, PA-02, RF-09 E4)

Pruebas automatizadas con Firefox (Selenium) contra el sistema levantado con `docker compose up --build`.
Los resultados de la última ejecución están en `resultados/`.

| Script | Qué verifica | Resultado |
|---|---|---|
| `axe_pantallas.py` | axe-core (WCAG 2.0, 2.1 y 2.2, niveles A y AA) en 12 pantallas y estados: inicio, catálogo, búsqueda, sin resultados, detalle y vista de tabla, login, registro con errores, 404, colección con sesión y catálogo móvil | 0 violaciones |
| `teclado_y_foco.py` | Enlace «Saltar al contenido», foco visible, menú móvil y panel de filtros (Escape y retorno del foco), diálogo modal (foco inicial en «Cancelar», recorrido con Tab, Escape, reapertura, confirmar y destino del foco) | 18/18 |
| `reflujo.py` | Sin desplazamiento horizontal en 8 pantallas × 8 anchos (320 a 1280 px; 320 px equivale a zoom al 400 % y 640 px al 200 %) | 64/64 |
| `fallos_api.py` | Con la API detenida, cada pantalla muestra «No pudimos conectar con el servidor» y Reintentar; al volver la API, Reintentar recupera la página | Correcto |
| `contraste.py` | Razón de contraste de 29 pares de colores del sistema de diseño | 29/29 ≥ mínimo AA |

## Ejecutar

Requisitos: Python 3, Firefox, `pip install selenium` y `npm install axe-core@4.10.2` (en una carpeta aparte).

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
