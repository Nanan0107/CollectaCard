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
| `etl/` | ETL, FUE | Worker ETL y adaptador de la fuente |
| `migraciones/` | — | Migraciones Alembic |
