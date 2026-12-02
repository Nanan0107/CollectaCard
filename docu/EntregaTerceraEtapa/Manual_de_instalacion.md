# CollectaCard: manual de instalación y ejecución (versión 3.0)

Cubre el entregable 8 de la Etapa 3. Hay dos formas de ejecutar el producto. La **A** necesita solo Docker y es la que se validó desde un clon limpio. La **B** es para desarrollo.

## 1. Requisitos

| Para | Requisito |
|---|---|
| Opción A (recomendada) | Docker Desktop (Windows o macOS) o Docker Engine con Compose v2 (Linux); unos 3 GB libres; conexión a internet para el ETL y el Asistente |
| Opción B | Python 3.12 o superior (probado con 3.14), Node 18 o superior, Docker (solo para PostgreSQL) |
| Asistente de IA (opcional) | Una clave gratuita de Google AI Studio |

## 2. Obtener el código

```bash
git clone https://github.com/Nanan0107/CollectaCard.git
cd CollectaCard
```

Sin acceso al repositorio, use el paquete Git incluido en la entrega:

```bash
git clone CollectaCard.bundle CollectaCard
```

## 3. Configurar la clave de Gemini (opcional)

1. Entre a <https://aistudio.google.com/apikey> con una cuenta de Google y cree una clave. Es gratuita.
2. En la raíz del proyecto:
   ```bash
   cp .env.example .env          # Windows (PowerShell): Copy-Item .env.example .env
   ```
3. Abra `.env` y pegue la clave en `GEMINI_API_KEY=`. `GEMINI_MODELO` puede quedar como está (`gemini-3.5-flash-lite`).

El archivo `.env` está en `.gitignore`: **no lo suba al repositorio**. Sin clave, todo funciona menos el Asistente, que muestra «El asistente no está disponible».

## 4. Opción A: un solo comando con Docker

```bash
docker compose up --build
```

La primera vez tarda unos minutos porque construye las imágenes. Cuando la consola muestre `Listening at: http://0.0.0.0:5000`, abra **http://localhost:8080** e inicie sesión con la cuenta de demostración:

- correo: `demo@collectacard.test`
- contraseña: `demo1234`

Qué hace cada servicio al arrancar:

| Servicio | Qué hace |
|---|---|
| `db` | PostgreSQL 16. |
| `api` | Aplica las migraciones Alembic. Si la base está vacía, carga los datos semilla: 5 expansiones, 986 cartas y unos 143 000 precios, incluido un historial sintético de demostración marcado como tal. Crea la cuenta demo y atiende con gunicorn. |
| `web` | Frontend React compilado, servido por nginx en el puerto 8080; reenvía `/api` a la API. |
| `etl` | Una ejecución del Worker ETL, que trae los precios del día desde TCGdex en unos 6 minutos. Si TCGdex no responde, la aplicación funciona con los datos semilla. |

Comandos útiles:

```bash
PUERTO_WEB=8090 docker compose up --build          # si el puerto 8080 está ocupado
docker compose logs -f etl                         # seguir la ejecución del ETL
docker compose exec api python -m etl.reporte      # ejecuciones, frescura y conteo de filas
docker compose run --rm etl                        # volver a ejecutar el ETL
docker compose exec api python -m scripts.crear_usuario_demo   # restablecer la cuenta demo
docker compose down                                # detener (conserva los datos)
docker compose down -v                             # detener y borrar la base
```

En PowerShell, la variable del puerto se fija así: `$env:PUERTO_WEB=8090; docker compose up --build`.

## 5. Opción B: instalación manual (desarrollo)

```bash
# Base de datos y API
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt         # Windows: .venv\Scripts\pip
cp .env.example .env                              # en local: COOKIE_SEGURA=0; agregue GEMINI_API_KEY si la tiene
docker compose up -d                              # PostgreSQL 16 en localhost:5433
set -a; . ./.env; set +a                          # cargar variables (bash)
.venv/bin/alembic upgrade head
.venv/bin/python -m scripts.semilla importar      # o el ETL: python -m etl.actualizar
.venv/bin/python -m scripts.crear_usuario_demo
.venv/bin/flask --app wsgi run --port 5000

# Frontend (otra terminal)
cd prototipo/web
npm install
npm run dev                                       # http://localhost:5173
```

## 6. Verificar la instalación

1. **Catálogo:** http://localhost:8080 → buscar «charizard» → abrir *Charizard · Base Set 4/102*. Debe verse el precio con fuente y fecha, la gráfica y la tendencia.
2. **Colección:** iniciar sesión con la cuenta demo → «Mi colección» muestra el total estimado.
3. **Asistente:** «Asistente» → pulsar «¿Cómo ha variado el precio del Charizard de Base Set en 30 días?». En 1 a 3 s llega una respuesta con la variación, la fuente y una tarjeta de la carta.
4. **ETL:** `docker compose exec api python -m etl.reporte` muestra la última ejecución como *exitosa* y la frescura en 100 %.

## 7. Ejecutar las pruebas

```bash
# Backend: 195 pruebas, usan la base de pruebas de backend/docker-compose.yml (puerto 5433)
cd backend && docker compose up -d && set -a; . ./.env; set +a
.venv/bin/pytest -q

# Evaluación del Asistente contra Gemini real (sistema levantado + clave), unos 4 minutos
python pruebas/agente/evaluar.py --url http://localhost:8080

# Accesibilidad: ver pruebas/accesibilidad/README.md (Firefox local o en Docker con SELENIUM_REMOTO)
```

## 8. Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `port is already allocated` en 8080 | Otro programa usa el puerto: `PUERTO_WEB=8090 docker compose up --build`. |
| La API no arranca con `set: Illegal option -` | El script se convirtió a CRLF. El repositorio lo evita con `.gitattributes`; con un clon anterior, ejecute `git rm --cached -r . && git reset --hard`. |
| El Asistente dice «no está disponible» | Falta `GEMINI_API_KEY` en `.env`, o la clave no es válida. Después de editar `.env`: `docker compose up -d api`. |
| El Asistente dice «Intenta de nuevo en N s» | Límite de 6 mensajes por minuto, o cuota gratuita de Gemini agotada: esperar el tiempo indicado. |
| La página dice «No pudimos conectar con el servidor» | La API está detenida o reiniciándose: `docker compose ps` y `docker compose logs api`. |
| El ETL termina como *fallida* | TCGdex no respondió. Los datos previos se conservan; repetir más tarde con `docker compose run --rm etl` (retoma desde el último lote). |
