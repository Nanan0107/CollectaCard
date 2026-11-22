# CollectaCard: entrega de la Etapa 2 (Prototipo)

Diseño de Software, Instituto Tecnológico de Costa Rica, Centro Académico de Alajuela.
Equipo: Fabián Agüero Monge, Jafeth Pérez Mora y Kevin Méndez Herrera.

- Repositorio: https://github.com/Nanan0107/CollectaCard (rama `main`, commit `ac6d1a4`)
- Prototipo en Figma: https://www.figma.com/design/jCVCJivLWtFOwEk4ANkQoz/CollectaCard-%E2%80%93-Mockup?node-id=0-1&t=NjWgN2K6NZyEGzH2-1

## Entregables

| Entregable del enunciado | Dónde está |
|---|---|
| Prototipo funcional | `04_Codigo_fuente/CollectaCard/`: API REST Flask (`backend/app`), Worker ETL (`backend/etl`), base de datos con migraciones (`backend/migraciones`) y frontend React + Vite (`prototipo/web`) |
| Repositorio actualizado con pull requests | Enlace arriba |
| README | `README.md` (también en la raíz del código fuente, con los README del backend y del frontend) |
| Especificaciones actualizadas | `01_Especificaciones/`: Visión 1.2, ERS 1.4, Historias y casos de uso 1.2, DAS 1.4 |
| Evidencia de funcionamiento (video) | `05_Evidencia_video/Demostracion.mp4` (recorrido completo, 4:44) y `05_Evidencia_video/VistaMovil.mp4` (vista responsiva en el móvil, 1:07) |
| Agente integrado | `backend/app/agente/analista.py` (RF-14), endpoint `GET /api/cartas/{id}/tendencia`, panel «Tendencia del precio» en el detalle de cada carta. Fórmulas en el DAS, sección 6 |
| ETL funcional | `backend/etl/` (`python -m etl.actualizar`) y `.github/workflows/etl.yml` (diario, 03:00 UTC). Fuente: TCGdex (ADR-006). Diseño en el DAS, sección 5 |
| UI/UX implementado | `prototipo/web/`, basado en las pantallas v1.2 del Figma |
| Registro de cambios arquitectónicos | `02_Registro_de_cambios/`: versiones 1.1 a 1.4, con tabla antes/ahora, evidencia y registro de uso de IA |
| Minuta de trabajo por estudiante | `03_Minutas/` |


## Cómo ejecutar el prototipo

Los pasos completos están en `README.md`. En resumen (Python 3.12+, Node 18+, Docker):

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env && docker compose up -d
set -a; . ./.env; set +a
.venv/bin/alembic upgrade head && .venv/bin/python -m etl.actualizar
.venv/bin/python -m scripts.crear_usuario_demo
.venv/bin/flask --app wsgi run --port 5000
# en otra terminal
cd prototipo/web && npm install && npm run dev     # http://localhost:5173
```

Cuenta de demostración: `demo@collectacard.test` / `demo1234`.

