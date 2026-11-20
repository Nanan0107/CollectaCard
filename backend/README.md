# Backend de CollectaCard

API REST en Flask y Worker ETL (DAS v1.1, ADR-001 a ADR-005). Probado con Python 3.14 y PostgreSQL 16.

## Puesta en marcha

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # completar SECRET_KEY; DATABASE_URL apunta a la BD local
docker compose up -d            # PostgreSQL 16 en localhost:5433 (crea también collectacard_test)
.venv/bin/alembic upgrade head  # crea las 7 tablas
```

Para usar Neon, poner su cadena de conexión en `DATABASE_URL` (se acepta `postgresql://...`).

## ETL (RF-08)

```bash
set -a; . ./.env; set +a
.venv/bin/python -m etl.actualizar                          # expansiones por defecto (~986 cartas, ~5 min)
.venv/bin/python -m etl.actualizar --expansiones base1,sv08 # otras expansiones (id de TCGdex)
```

- Fuente: [TCGdex](https://tcgdex.dev) (precios de TCGplayer en USD), ADR-006. No requiere clave.
- Lote = una expansión, cargada en su propia transacción. Repetir el mismo día no duplica precios.
- Si una ejecución falla, la siguiente del mismo día con la misma lista continúa desde el lote siguiente.
- Cada ejecución queda en `ejecuciones_etl`. Salida 1 si falla.
- En GitHub Actions corre a diario (`.github/workflows/etl.yml`) y se puede lanzar a mano desde *Actions → ETL diario → Run workflow*; necesita el secreto `DATABASE_URL`.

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
| `etl/` | ETL, FUE | Orquestador (`orquestador.py`), interfaz `FuenteDePrecios` (`fuente.py`), adaptador TCGdex, validación |
| `migraciones/` | — | Migraciones Alembic |
