# Backend de CollectaCard

API REST en Flask y Worker ETL (DAS v1.3, ADR-001 a ADR-006). Probado con Python 3.14 y PostgreSQL 16.

## Puesta en marcha

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # completar SECRET_KEY; DATABASE_URL apunta a la BD local
docker compose up -d            # PostgreSQL 16 en localhost:5433 (crea también collectacard_test)
.venv/bin/alembic upgrade head  # crea las 7 tablas
```

Para usar Neon: `DATABASE_URL` = cadena del *pooler* (host con `-pooler`, `?sslmode=require`), que usan la API y el ETL; `DATABASE_URL_DIRECTA` (opcional) = cadena directa, usada solo por Alembic (si falta, se usa `DATABASE_URL`). Se acepta `postgresql://...`. `TEST_DATABASE_URL` nunca debe apuntar a Neon `main`.

## ETL (RF-08)

```bash
set -a; . ./.env; set +a
.venv/bin/python -m etl.actualizar                          # expansiones por defecto (~986 cartas, ~5 min)
.venv/bin/python -m etl.actualizar --expansiones base1,sv08 # otras expansiones (id de TCGdex)
```

- Fuente: [TCGdex](https://tcgdex.dev) (precios de TCGplayer en USD), ADR-006. No requiere clave.
- Lote = una expansión, cargada en su propia transacción. Repetir el mismo día no duplica precios.
- Si una ejecución falla, la siguiente del mismo día con la misma lista continúa desde el lote siguiente.
- Cada ejecución queda en `ejecuciones_etl`. Salida 1 si falla o si no logra conectar a la base (espera el arranque en frío de Neon con 3 reintentos).
- Las cartas que fallan por la fuente se reintentan una vez al final del lote (segunda pasada, tras 30 s). El cliente HTTP adapta su intervalo ante 429 y respeta `Retry-After` hasta 60 s.
- `ETL_TIEMPO_MAX_MIN` (50 por defecto) limita la duración; si se agota, la ejecución queda `fallida` ("Tiempo agotado") y la siguiente del mismo día continúa desde el lote siguiente al último confirmado.
- La bitácora sale en JSON (una línea por evento).
- En GitHub Actions corre a diario (`.github/workflows/etl.yml`) y se puede lanzar a mano desde *Actions → ETL diario → Run workflow*; necesita los secretos `DATABASE_URL` (*pooler*) y `DATABASE_URL_DIRECTA` (migraciones). El resumen del job incluye el reporte. Recuerde que `schedule` solo corre desde `main`.

### Neon: ramas `main` y `demo`

- `main`: producción, solo datos reales. `demo`: creada a partir de `main`, con el historial sintético de la demostración.
- Puesta en marcha (manual): crear los secretos en GitHub → `DATABASE_URL_DIRECTA=... alembic upgrade head` contra Neon `main` → *Run workflow* → revisar el resumen → *merge* a `main` para activar el cron.

### Reporte

```bash
set -a; . ./.env; set +a
.venv/bin/python -m etl.reporte   # última ejecución, frescura RNF-17 (≥ 95 %) y conteo de filas, en Markdown
```

Si la frescura es menor que 95 % emite una advertencia de GitHub Actions; no falla el job.

### Historial sintético para la demo (RF-14)

La fuente no entrega historial previo. Para la demostración se genera historial sintético **solo en la rama `demo`** de Neon, ligado a una ejecución `exitosa` marcada `SINTÉTICO`:

```bash
export DEMO_DATABASE_URL='postgresql://...rama-demo...?sslmode=require'   # debe ser distinta de DATABASE_URL
.venv/bin/python -m scripts.sembrar_historial_demo               # 90 días hacia atrás (--dias, --semilla)
.venv/bin/python -m scripts.sembrar_historial_demo --borrar      # elimina el historial sintético y su ejecución
```

El script se rechaza si `DEMO_DATABASE_URL` falta o apunta a la misma base que `DATABASE_URL` o `DATABASE_URL_DIRECTA`. Antes de sembrar, la rama `demo` debe tener datos reales (ejecute el ETL contra ella).

### Respaldo

`.github/workflows/respaldo.yml` ejecuta `pg_dump --format=custom` cada domingo (04:00 UTC) y a mano, sobre `DATABASE_URL_DIRECTA` (formato `postgresql://...`, sin `+psycopg`). El respaldo queda como artefacto privado durante 30 días.

## Pruebas

```bash
set -a; . ./.env; set +a
.venv/bin/pytest -q
```

Las pruebas de base de datos necesitan `TEST_DATABASE_URL`; cada ejecución borra y recrea el esquema en esa base, así que **nunca** debe apuntar a la base real.

## Estructura (ADR-002)

| Carpeta | Componente C4 | Contenido |
|---|---|---|
| `app/modelos/` | REP | Modelos SQLAlchemy de las tablas del diccionario de datos |
| `app/repositorios/` | REP | Acceso a datos |
| `app/servicios/` | CAT, PRE, AUT, COL, LOG | Lógica de negocio |
| `app/controladores/` | CTRL | Blueprints REST |
| `app/agente/` | AGT | Agente de tendencia (RF-14) |
| `etl/` | ETL, FUE, LOG | Orquestador (`orquestador.py`), interfaz `FuenteDePrecios` (`fuente.py`), adaptador TCGdex, cliente HTTP, validación, bitácora JSON (`bitacora.py`) y reporte (`reporte.py`) |
| `scripts/` | — | `sembrar_historial_demo.py` (historial sintético, solo rama `demo`) y SQL de la base de pruebas |
| `migraciones/` | — | Migraciones Alembic |
