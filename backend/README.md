# Backend de CollectaCard

API REST en Flask y Worker ETL (DAS versión 2.0, ADR-001 a ADR-006). Probado con Python 3.14 y PostgreSQL 16.

## Puesta en marcha

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # completar SECRET_KEY; DATABASE_URL apunta a la BD local
docker compose up -d            # PostgreSQL 16 en localhost:5433 (crea también collectacard_test)
.venv/bin/alembic upgrade head  # crea las 7 tablas
.venv/bin/python -m etl.actualizar           # carga catálogo y precios desde TCGdex (~6 min)
.venv/bin/python -m scripts.crear_usuario_demo   # cuenta demo@collectacard.test / demo1234 con 5 cartas
.venv/bin/flask --app wsgi run --port 5000   # API en http://localhost:5000
```

Luego, en otra terminal, el frontend: `cd ../prototipo/web && npm install && npm run dev` (http://localhost:5173).
En desarrollo local sin HTTPS, `.env` debe tener `COOKIE_SEGURA=0`; en producción se deja en 1.

Para usar Neon: `DATABASE_URL` = cadena del *pooler* (host con `-pooler`, `?sslmode=require`), que usan la API y el ETL; `DATABASE_URL_DIRECTA` (opcional) = cadena directa, usada solo por Alembic (si falta, se usa `DATABASE_URL`). Se acepta `postgresql://...`. `TEST_DATABASE_URL` nunca debe apuntar a Neon `main`.

## API REST

Base: `/api`. Todas las respuestas son JSON (`application/json`, UTF-8). Fechas de precio en `AAAA-MM-DD`
(fecha de la fuente, UTC) y precios en USD como número con 2 decimales.

### Errores (RF-09, RNF-15)

Formato único, sin detalles técnicos:

```json
{"error": {"codigo": "ENTRADA_INVALIDA", "mensaje": "La búsqueda admite como máximo 60 caracteres.", "campos": {"q": ["..."]}}}
```

| Estado | `codigo` | Cuándo |
|---|---|---|
| 400 | `ENTRADA_INVALIDA`, `VARIANTE_INVALIDA` | Parámetro o cuerpo no válido (`campos` indica cuál) |
| 401 | `SIN_SESION` | Ruta protegida sin sesión, sesión cerrada o expirada (30 min sin actividad) |
| 401 | `CREDENCIALES` | «Correo o contraseña incorrectos.» (no revela cuál falló) |
| 403 | `CSRF_INVALIDO` | Falta o no coincide la cabecera `X-CSRF-Token` en una solicitud que modifica datos |
| 404 | `NO_ENCONTRADA`, `NO_ENCONTRADO` | Carta inexistente; elemento que no está en la colección del usuario |
| 409 | `CORREO_REGISTRADO` | Registro con un correo existente (sin distinguir mayúsculas) |
| 429 | `CUENTA_BLOQUEADA` | 5 intentos fallidos seguidos: bloqueo de 15 minutos |
| 500 | `ERROR_INTERNO` | Error inesperado (se registra con nivel ERROR) |

### Catálogo, precios y tendencia (públicos)

| Método y ruta | Parámetros | Respuesta | Requisitos |
|---|---|---|---|
| `GET /api/cartas` | `q` (nombre, ≤ 60, o número `4/102`), `expansion`, `rareza`, `tipo` (`Pokémon`, `Entrenador`, `Energía`), `orden` (`nombre-asc`, `nombre-desc`, `precio-asc`, `precio-desc`, `lanzamiento-desc`), `pagina` | `{resultados: [carta], total, pagina, paginas, porPagina: 12, sugerencia}` | RF-01, RF-02, RF-04 |
| `GET /api/cartas/filtros` | — | `{expansiones: [...], rarezas: [...], tipos: [...]}` | RF-04 |
| `GET /api/cartas/{id}` | — | `carta` | RF-05, RF-06 |
| `GET /api/cartas/{id}/precios` | `variante` (clave o nombre; por defecto la de precio más reciente), `rango` (`7`, `30`, `90`, `todo`; 30 por defecto) | `{variante, nombreVariante, rango, moneda, fuente, puntos: [{fecha, precio}]}` | RF-03, RF-07, RF-13 |
| `GET /api/cartas/{id}/tendencia` | igual que `/precios` | Resultado del Agente Analista de Tendencias (ver abajo) | RF-14 |
| `GET /salud` | — | `{estado, bd, hora, ultimaActualizacion, frescuraPct}`; 503 si la base no responde | RNF-07, RNF-17 |

`carta`: `{id, nombre, expansion, idExpansion, serie, numero ("4/102"), rareza, tipo, tipos, supertipo, subtipo, lanzamiento, imagen: {chica, grande}, activa, variantes: [{clave, nombre, precio, fecha, actualizadoHaceDias}], fuente: "TCGplayer, vía TCGdex", moneda: "USD"}`. Una carta sin precios devuelve una variante `normal` con `precio: null` (escenario E2).

**Tendencia** (DAS §6): con al menos 5 registros y el último de hace 7 días o menos,
`{estado: "suficiente", clasificacion: "al_alza" | "a_la_baja" | "estable", variacion_pct, precio_inicial, precio_final, minimo: {precio, fecha}, maximo: {precio, fecha}, volatilidad_pct, n_registros, n_atipicos, n_usados, desde, hasta, leyenda}`.
Si no: `{estado: "insuficiente", motivo: "pocos_registros" | "desactualizado", mensaje, n_registros, necesarios: 5, leyenda}`.

### Cuenta y sesión (RF-10, RF-11, RF-12)

| Método y ruta | Cuerpo | Respuesta |
|---|---|---|
| `POST /api/auth/registro` | `{nombre (2–40), correo, contrasena (8–64, letra y número), confirmacion}` | 201 `{usuario: {nombre, correo}, csrf}` y cookie de sesión |
| `POST /api/auth/login` | `{correo, contrasena}` | 200 `{usuario, csrf}` y cookie de sesión |
| `GET /api/auth/sesion` | — (requiere sesión) | `{usuario, csrf}` con un token CSRF nuevo |
| `POST /api/auth/logout` | — (requiere sesión y CSRF) | 204; revoca la sesión en el servidor y borra la cookie |

La cookie `cc_sesion` es HttpOnly, `SameSite=Lax` y `Secure` (salvo `COOKIE_SEGURA=0`). La base guarda
solo el SHA-256 del identificador de sesión y del token CSRF, y el hash Argon2id de la contraseña.

### Colección (RF-15, RF-16, RF-17; requiere sesión, y CSRF en POST/PATCH/DELETE)

| Método y ruta | Cuerpo | Respuesta |
|---|---|---|
| `GET /api/coleccion` | — | `{elementos: [{id, cartaId, variante, claveVariante, cantidad, carta, precio, fecha, antiguedadDias, valor}], resumen: {elementos, cartas, total, sinPrecio, moneda}}` |
| `POST /api/coleccion` | `{cartaId, variante, cantidad (1–999, por defecto 1)}` | 201 nuevo o 200 si sumó a uno existente: `{id, cantidad, yaExistia}` |
| `PATCH /api/coleccion/{carta}/{variante}` | `{cantidad (1–999)}` | `{id, cantidad}` |
| `DELETE /api/coleccion/{carta}/{variante}` | — | 204 |

Un usuario nunca ve ni modifica elementos de otro: esas solicitudes responden 404 (RNF-19).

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
| `app/servicios/` | CAT, PRE, AUT, COL | Lógica de negocio y traducción a JSON (`presentacion.py`) |
| `app/controladores/` | CTRL | Blueprints REST: `cartas`, `auth`, `coleccion`, `salud` |
| `app/agente/` | AGT | Agente Analista de Tendencias (`analista.py`, RF-14) |
| `app/errores.py`, `app/esquemas.py` | CTRL | Formato de errores y validación Marshmallow |
| `etl/` | ETL, FUE, LOG | Orquestador (`orquestador.py`), interfaz `FuenteDePrecios` (`fuente.py`), adaptador TCGdex, cliente HTTP, validación, bitácora JSON (`bitacora.py`) y reporte (`reporte.py`) |
| `scripts/` | — | `sembrar_historial_demo.py` (historial sintético, solo rama `demo`), `crear_usuario_demo.py` y SQL de la base de pruebas |
| `migraciones/` | — | Migraciones Alembic |
