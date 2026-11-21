# CollectaCard

Aplicación web informativa para consultar el **precio de mercado de cartas de Pokémon TCG** y cómo ha
cambiado: búsqueda por nombre o número, detalle con historial y tendencia, y una colección personal
con su valor estimado. Precios de TCGplayer en USD obtenidos de [TCGdex](https://tcgdex.dev).

Proyecto del curso Diseño de Software, Instituto Tecnológico de Costa Rica, Centro Académico de Alajuela.
Equipo: Fabián Agüero Monge, Jafeth Pérez Mora y Kevin Méndez Herrera.

> Proyecto académico sin fines comerciales y sin afiliación con Nintendo, The Pokémon Company ni TCGplayer.
> Las tendencias son descriptivas y no son una recomendación de compra o venta.

## Arquitectura

Monolito modular en capas (DAS, ADR-001 a ADR-006):

```
Navegador ── SPA React + Vite ──► API REST Flask ──► PostgreSQL (Neon)
 (prototipo/web)                  (backend/app)        ▲
                                                       │ carga diaria
                GitHub Actions ──► Worker ETL ─────────┘
                (03:00 UTC)        (backend/etl) ──► TCGdex (precios TCGplayer, USD)
```

- La API **nunca** consulta la fuente externa: lee el catálogo local que carga el ETL.
- El **Agente Analista de Tendencias** (`backend/app/agente/analista.py`) calcula al vuelo la
  variación, el mínimo, el máximo y la volatilidad del periodo, con las fórmulas del DAS §6.
- Sesiones del lado del servidor con cookie HttpOnly, token CSRF y contraseñas con Argon2id.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `backend/` | API REST (`app/`), Worker ETL (`etl/`), migraciones Alembic, scripts y pruebas. Ver [backend/README.md](backend/README.md), que incluye la documentación de la API. |
| `prototipo/web/` | Frontend React + Vite. Ver [prototipo/web/README.md](prototipo/web/README.md). |
| `.github/workflows/` | `etl.yml` (ETL diario) y `respaldo.yml` (respaldo semanal de la base). |
| `docu/` | Especificaciones en LaTeX (con su PDF): visión, ERS, historias y casos de uso, DAS, registros de cambios y minutas. |

## Ejecutar en local

Requisitos: Python 3.12+ (probado con 3.14), Node 18+, Docker.

```bash
# 1. Base de datos y API
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                       # en local: COOKIE_SEGURA=0
docker compose up -d                       # PostgreSQL 16 en localhost:5433
set -a; . ./.env; set +a
.venv/bin/alembic upgrade head             # crea el esquema
.venv/bin/python -m etl.actualizar         # carga ~986 cartas y sus precios (~6 min)
.venv/bin/python -m scripts.crear_usuario_demo
.venv/bin/flask --app wsgi run --port 5000

# 2. Frontend (otra terminal)
cd prototipo/web
npm install && npm run dev                 # http://localhost:5173
```

Cuenta de demostración: `demo@collectacard.test` / `demo1234`.

Para que la tendencia tenga datos desde el primer día, el historial sintético de demostración se
genera con `scripts/sembrar_historial_demo.py` (solo sobre una base de demostración; ver el README del backend).

## Pruebas

```bash
cd backend && set -a; . ./.env; set +a
.venv/bin/pytest -q          # esquema, ETL, agente y API contra la base de pruebas
cd ../prototipo/web && npm run build
```

## Documentación (Spec-Driven Development)

| Documento | Ubicación |
|---|---|
| Documento de visión | `docu/docu_vision/main.pdf` |
| Especificación de requisitos (ERS) | `docu/ers/main.pdf` |
| Historias de usuario y casos de uso | `docu/historias_casos/main.pdf` |
| Documento de arquitectura (DAS): C4, modelo de datos, ETL, agente, ADR, UI/UX | `docu/DAS/main.pdf` |
| Registro de cambios Etapa 1 (v1.0 → v1.1) | `docu/registro_cambios/main.pdf` |
| Registro de cambios arquitectónicos Etapa 2 (v1.1 → v1.2) | `docu/registro_cambios_v1.2/main.pdf` |
| Diseño en Figma | Archivo «CollectaCard – Mockup», pantallas v1.2 |

Los documentos se compilan con `latexmk -pdf main.tex` dentro de cada carpeta (requiere `biber`).
