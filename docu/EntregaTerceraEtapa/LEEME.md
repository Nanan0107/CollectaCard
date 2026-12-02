# CollectaCard: entrega de la Etapa 3 (versión final)

Diseño de Software, Instituto Tecnológico de Costa Rica, Centro Académico de Alajuela.
Equipo: Fabián Agüero Monge, Jafeth Pérez Mora y Kevin Méndez Herrera.

- Repositorio: https://github.com/Nanan0107/CollectaCard (trabajo de la Etapa 3 en la rama `etapa3-agente`)
- Copia completa del repositorio sin acceso a GitHub: `02_Codigo_fuente/CollectaCard.bundle`. Se recupera con `git clone CollectaCard.bundle CollectaCard`.

## Entregables del enunciado

| N.º | Entregable | Dónde está |
|---|---|---|
| 1 | Producto de software | Repositorio o bundle. Se ejecuta con `docker compose up --build` y se usa en http://localhost:8080 (ver el manual). |
| 2 | Código fuente | Repositorio o `02_Codigo_fuente/CollectaCard.bundle`. Contiene: API REST `backend/app`, Asistente `backend/app/agente` y `backend/app/servicios/agente.py`, ETL `backend/etl` y frontend `prototipo/web`. |
| 3 | Base de datos | Migraciones Alembic (`backend/migraciones`) y datos semilla (`backend/datos/semilla`). Se aplican al arrancar; el modelo y el diccionario están en el DAS §4. |
| 4 | Documentación técnica | `01_Documentacion/4_DAS_Arquitectura_Agente_ETL_v3.0.pdf`: C4, componentes, modelo de datos, integraciones, ADR-001 a ADR-007, seguridad y UI/UX. Visión, ERS e historias y casos de uso en v3.0, en la misma carpeta. |
| 5 | Documentación del agente de IA | DAS, sección «Agente de inteligencia artificial: Asistente CollectaCard» (propósito, responsabilidades, herramientas, flujo, controles, limitaciones y validación) y ADR-007. |
| 6 | Documentación ETL | DAS, sección «Flujo ETL de actualización de precios»: origen, extracción, transformación, carga, validaciones, fallas y mapeo de campos. |
| 7 | Evidencias de pruebas | `01_Documentacion/5_Informe_de_evidencias_v3.0.pdf`, con los resultados en bruto en `pruebas/` del repositorio. |
| 8 | Manual de instalación y ejecución | `Manual_de_instalacion.md` |
| 9 | Registro de cambios | `01_Documentacion/6_Registro_de_cambios_v2.0_a_v3.0.pdf` |
| 10 | Presentación ejecutiva | `presentacion.md` (pitch, exposición de 10 puntos y guion de la demo). Respuestas de la defensa en `defensa.md` (raíz del repositorio). |

Además, en la raíz del repositorio: **`informe.md`**, el informe técnico del producto (propósito, arquitectura, implementación y resultados, con su justificación).

## Resultados verificados (01 y 02/12/2026)

- Sistema levantado desde un **clon limpio** en 61 s.
- **195** pruebas del backend en verde.
- Evaluación del Asistente contra Gemini real: **12/12** casos.
- ETL: ejecución **exitosa**, con 986 cartas, 0 fallidas y frescura del 100 %.
- Accesibilidad:
  - axe en 15 pantallas: **0 violaciones**;
  - reflujo: 72/72;
  - teclado: 18/18 y 20/20 (Asistente);
  - contraste: 29/29.

## Pendientes que completa el equipo

- `05_Evidencia_video/`: video de respaldo de la demostración, que incluye el Asistente.
- Ejecución manual del protocolo con lector de pantalla NVDA (`pruebas/accesibilidad/README.md`).
- Generar el bundle con la versión final, después del último commit:
  ```bash
  git bundle create docu/EntregaTerceraEtapa/02_Codigo_fuente/CollectaCard.bundle --all
  ```
