# CollectaCard · API (plantilla Flask)

Plantilla de la API REST descrita en el DAS (ADR-001, ADR-002). **No usa base de datos todavía**:
el catálogo sale de `app/datos_ejemplo.py` y los usuarios/colecciones viven en memoria
(se pierden al reiniciar). El prototipo web (`../web`) no se conecta a esta API.

## Ejecutar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask --app run run          # http://localhost:5000
```

## Estructura

```
app/
  __init__.py          create_app(): registra Blueprints y manejadores de error
  config.py            configuración por variables de entorno
  errores.py           formato uniforme {"error": {"codigo", "mensaje", "campos"?}}
  esquemas.py          validación Marshmallow (mismas reglas que el front)
  datos_ejemplo.py     cartas de ejemplo
  controladores/       Blueprints: salud, cartas, auth, coleccion
  servicios/           CAT, PRE, AUT, COL, AGT (stubs con TODO)
  repositorios/        capa de datos (en memoria; TODO: SQLAlchemy 2 + PostgreSQL)
```

## Rutas

| Método | Ruta | Requisito | Estado |
|---|---|---|---|
| GET | `/salud` | — | listo |
| GET | `/api/cartas?q=&expansion=&rareza=&tipo=&orden=&pagina=` | RF-01, RF-02, RF-04 | datos de ejemplo |
| GET | `/api/cartas/{id}` | RF-05, RF-06 | datos de ejemplo |
| GET | `/api/cartas/{id}/precios?variante=&rango=7\|30\|90\|todo` | RF-07, RF-13 | serie generada |
| GET | `/api/cartas/{id}/tendencia` | RF-14 | 501 (TODO) |
| POST | `/api/auth/login` | RF-10 | usuario demo en memoria (Argon2id) |
| POST | `/api/auth/registro` | RF-11 | en memoria |
| POST | `/api/auth/logout` | RF-12 | listo |
| GET | `/api/auth/sesion` | RF-12 | listo |
| GET/POST | `/api/coleccion` | RF-15, RF-16 | en memoria, requiere sesión |
| PATCH/DELETE | `/api/coleccion/{id}` | RF-17 | en memoria, requiere sesión |

Usuario demo: `demo@collectacard.test` / `demo1234`.

## Pendiente

- Repositorios con SQLAlchemy 2 y migraciones Alembic (PostgreSQL en Neon).
- Bloqueo tras 5 intentos fallidos, token CSRF y expiración por inactividad en servidor.
- Agente Analista de Tendencias (`servicios/tendencia.py`).
- Pruebas con pytest.
