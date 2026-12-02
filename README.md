# CollectaCard

Aplicación web informativa para consultar el **precio de mercado de cartas de Pokémon TCG** y cómo ha
cambiado: búsqueda por nombre o número, detalle con historial y tendencia, una colección personal
con su valor estimado y el **Asistente CollectaCard**, un agente de IA (Google Gemini) que responde
preguntas en lenguaje natural usando los datos de la aplicación. Precios de TCGplayer en USD obtenidos de
[TCGdex](https://tcgdex.dev).

Proyecto del curso Diseño de Software, Instituto Tecnológico de Costa Rica, Centro Académico de Alajuela.
Equipo: Fabián Agüero Monge, Jafeth Pérez Mora y Kevin Méndez Herrera.

> Proyecto académico sin fines comerciales y sin afiliación con Nintendo, The Pokémon Company ni TCGplayer.
> Las tendencias son descriptivas y no son una recomendación de compra o venta.

## Arquitectura

Monolito modular en capas (DAS, ADR-001 a ADR-007):

```
Navegador ── SPA React + Vite ──► API REST Flask ──► PostgreSQL (Neon)
 (prototipo/web)                  (backend/app)        ▲
                                     │ solo el Asistente │
                                     ▼                 │
                                  Google Gemini        │
                                                       │ carga diaria
                GitHub Actions ──► Worker ETL ─────────┘
                (03:00 UTC)        (backend/etl) ──► TCGdex (precios TCGplayer, USD)
```

- La API **nunca** consulta la fuente externa: lee el catálogo local que carga el ETL.
- El **Agente Analista de Tendencias** (`backend/app/agente/analista.py`) calcula al vuelo la
  variación, el mínimo, el máximo y la volatilidad del periodo, con las fórmulas del DAS §6.
- El **Asistente CollectaCard** (`backend/app/agente/asistente.py`, `backend/app/servicios/agente.py`) es un
  agente con llamadas a funciones: Gemini decide qué herramienta usar (buscar cartas, detalle, tendencia,
  resumen de la colección, proponer agregar) y la API valida y ejecuta cada una con los servicios existentes.
  Las cifras salen siempre de esos servicios, el agente no escribe datos (solo propone; la persona confirma)
  y a Gemini no se envían datos personales. Detalle en el DAS (sección del Asistente y ADR-007).
- Sesiones del lado del servidor con cookie HttpOnly, token CSRF y contraseñas con Argon2id.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `backend/` | API REST (`app/`), Worker ETL (`etl/`), migraciones Alembic, scripts y pruebas. Ver [backend/README.md](backend/README.md), que incluye la documentación de la API. |
| `prototipo/web/` | Frontend React + Vite. Ver [prototipo/web/README.md](prototipo/web/README.md). |
| `.github/workflows/` | `etl.yml` (ETL diario) y `respaldo.yml` (respaldo semanal de la base). |
| `docker-compose.yml` | Sistema completo (base, API, frontend y ETL) con un solo comando. |
| `pruebas/accesibilidad/` | Pruebas automatizadas de accesibilidad y de fallos del frontend, con resultados. |
| `pruebas/agente/` | Evaluación del Asistente contra Gemini real (12 casos), con resultados. |
| `pruebas/evidencias_etapa3/` | Salidas en bruto de la Etapa 3: pytest, ETL, conteos de la base, prueba sin clave. |
| `docu/EntregaTerceraEtapa/` | Paquete de entrega de la Etapa 3 (PDF, manual, presentación). |
| `docu/` | Especificaciones en LaTeX (con su PDF): visión, ERS, historias y casos de uso, DAS, registros de cambios y minutas. |

## Ejecutar

### Opción A: un solo comando con Docker (recomendada)

Requisito: Docker con Docker Compose. Desde la raíz del repositorio:

```bash
cp .env.example .env      # y pegue su clave de Gemini en GEMINI_API_KEY (opcional)
docker compose up --build
```

**Clave de Gemini (para el Asistente).** Créela gratis en <https://aistudio.google.com/apikey> con una cuenta
de Google y póngala en `GEMINI_API_KEY` del archivo `.env` de la raíz (está en `.gitignore`: nunca la suba al
repositorio). El modelo se cambia con `GEMINI_MODELO` (por defecto `gemini-3.5-flash-lite`). Sin clave, todo
funciona menos el Asistente, que muestra «El asistente no está disponible».

Cuando la consola muestre `Listening at: http://0.0.0.0:5000`, abra **http://localhost:8080**.
Cuenta de demostración: `demo@collectacard.test` / `demo1234`.

Qué hace al arrancar (validado desde un clon limpio, sin nada instalado aparte de Docker):

1. **db**: PostgreSQL 16.
2. **api**: aplica las migraciones, carga los **datos semilla** si la base está vacía (`backend/datos/semilla`:
   986 cartas de 5 expansiones y 143 345 precios, incluido el historial sintético de demostración marcado
   como tal), crea la cuenta demo y atiende con gunicorn.
3. **web**: el frontend compilado, servido por nginx, que reenvía `/api` a la API.
4. **etl**: una ejecución del Worker ETL que trae los precios del día desde TCGdex (unos 6 minutos). Si
   TCGdex no responde, la aplicación funciona igual con los datos semilla.

Comandos útiles:

```bash
PUERTO_WEB=8090 docker compose up --build              # si el puerto 8080 está ocupado
docker compose logs etl                                # resultado de la ejecución del ETL
docker compose exec api python -m etl.reporte          # ejecuciones, frescura y conteo de filas
docker compose exec api python -m scripts.crear_usuario_demo   # restablece la cuenta demo
docker compose down -v                                 # detiene todo y borra los datos
```

### Opción B: instalación manual (desarrollo)

Requisitos: Python 3.12+ (probado con 3.14), Node 18+ y Docker (solo para la base de datos).

```bash
# 1. Base de datos y API
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                       # en local: COOKIE_SEGURA=0
docker compose up -d                       # PostgreSQL 16 en localhost:5433
set -a; . ./.env; set +a
.venv/bin/alembic upgrade head             # crea el esquema
.venv/bin/python -m scripts.semilla importar      # datos semilla (o el ETL: python -m etl.actualizar)
.venv/bin/python -m scripts.crear_usuario_demo
.venv/bin/flask --app wsgi run --port 5000

# 2. Frontend (otra terminal)
cd prototipo/web
npm install && npm run dev                 # http://localhost:5173
```

## Pruebas

```bash
cd backend && set -a; . ./.env; set +a
.venv/bin/pytest -q          # esquema, ETL, agente y API contra la base de pruebas
cd ../prototipo/web && npm run build
```

Evaluación del Asistente contra Gemini real (con el sistema levantado y una clave configurada; tarda unos
4 minutos por las pausas que respetan la cuota gratuita):

```bash
python pruebas/agente/evaluar.py --url http://localhost:8080   # resultados en pruebas/agente/resultados/
```

Las pruebas de accesibilidad y de fallos del frontend (axe-core, teclado, reflujo, contraste y caída de la
API) están en [pruebas/accesibilidad](pruebas/accesibilidad/README.md), con sus resultados.

## Documentación (Spec-Driven Development)

Todos los documentos están en la **versión 3.0** (portada, control de versiones y referencias coherentes).

| Documento | Ubicación |
|---|---|
| Documento de visión | `docu/docu_vision/main.pdf` |
| Especificación de requisitos (ERS) | `docu/ers/main.pdf` |
| Historias de usuario y casos de uso | `docu/historias_casos/main.pdf` |
| Documento de arquitectura (DAS): C4, modelo de datos, ETL, agente, ADR, UI/UX | `docu/DAS/main.pdf` |
| Registro de cambios Etapa 1 (v1.0 → v1.1) | `docu/registro_cambios/main.pdf` |
| Registro de cambios arquitectónicos Etapa 2 (v1.1 → v2.0) | `docu/registro_cambios_v1.2/main.pdf` |
| Registro de cambios Etapa 3 (prototipo v2.0 → versión final v3.0) | `docu/registro_cambios_v3/main.pdf` |
| Informe de evidencias 3.0 (pruebas, agente, ETL, base de datos, repositorio) | `docu/evidencias/main.pdf` |
| Informe técnico del producto | [informe.md](informe.md) |
| Guía para probar la aplicación como usuario | [guide.md](guide.md) |
| Preparación de la defensa técnica | [defensa.md](defensa.md) |
| Diseño en Figma | Archivo «CollectaCard – Mockup», pantallas v1.2 |

Los documentos se compilan con `latexmk -pdf main.tex` dentro de cada carpeta (requiere `biber`).
