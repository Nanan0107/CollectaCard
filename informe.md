# CollectaCard: informe técnico del producto (versión 3.0)

**Curso:** Diseño de Software, Instituto Tecnológico de Costa Rica, Centro Académico de Alajuela
**Equipo:** Fabián Agüero Monge, Jafeth Pérez Mora, Kevin Méndez Herrera
**Fecha:** 2 de diciembre de 2026
**Repositorio:** https://github.com/Nanan0107/CollectaCard (rama `etapa3-agente`)

---

## Resumen ejecutivo

CollectaCard es una aplicación web informativa. Muestra el **precio de mercado actual y el historial de precios de cartas de Pokémon TCG**, permite llevar una **colección personal** con su valor estimado e incluye el **Asistente CollectaCard**, un agente de inteligencia artificial que responde preguntas en lenguaje natural con los datos del propio sistema.

Arquitectura y componentes:
- Monolito modular en capas: API REST en Flask y frontend React.
- Base PostgreSQL alimentada a diario por un proceso ETL independiente que trae precios de TCGplayer a través de TCGdex.
- Agente de IA sobre Google Gemini con llamadas a funciones: el modelo decide qué consultar, pero todas las cifras salen de servicios deterministas ya probados.

Estado al 02/12/2026:
- El sistema completo se levanta desde un clon limpio con `docker compose up --build`.
- 195 pruebas automáticas del backend pasan.
- El agente aprueba 12 de 12 casos de evaluación contra el modelo real.
- El ETL termina con éxito: 986 cartas, 0 fallidas, frescura del 100 %.
- La interfaz no presenta violaciones de WCAG 2.2 AA en 15 pantallas auditadas.

---

## 1. Propósito del software

### 1.1 Problema

Los precios de las cartas de Pokémon TCG cambian constantemente por nuevas expansiones, rotaciones del formato competitivo, demanda y escasez. La información está dispersa entre plataformas (eBay, Facebook Marketplace, tiendas), casi nunca con historial y sin indicar de qué mercado ni de qué fecha es cada precio. Los usuarios terminan comparando a mano y guiándose por intuición: compran caro, venden en mal momento o no conocen el valor de lo que poseen.

### 1.2 Usuarios

| Perfil | Necesidad |
|---|---|
| Jugadores | Saber cuánto cuesta completar un mazo o una carta demandada tras una rotación. |
| Coleccionistas | Seguir el valor de sus cartas favoritas y conocer el valor total de su colección. |
| Revendedores | Contar con una referencia de precio confiable. Las transacciones ocurren fuera de la aplicación. |

### 1.3 Propuesta de valor

1. **Precio con procedencia:** cada valor indica fuente (TCGplayer vía TCGdex), moneda (USD), variante de impresión y fecha, y avisa cuando tiene más de 24 horas.
2. **Historia y tendencia:** gráfica con rangos de 7, 30 y 90 días o todo; tabla equivalente; y un indicador descriptivo calculado por el *Analista de Tendencias* (variación, mínimo, máximo, volatilidad y aviso de datos insuficientes).
3. **Colección personal** privada con valor estimado.
4. **Pregunta en lenguaje natural** al Asistente, que responde solo con datos del sistema y propone acciones que la persona confirma.
5. **Producto informativo y responsable:** no compra, vende ni intermedia; no recomienda invertir; es accesible (WCAG 2.2 AA) y gratuito.

El alcance, las restricciones y lo que queda fuera están en el *Documento de visión 3.0*.

---

## 2. Requisitos

La especificación (ERS 3.0) define **18 requisitos funcionales** y **22 no funcionales**, derivados de **17 historias de usuario** y **9 casos de uso**.

| Grupo | Requisitos | Resumen |
|---|---|---|
| Catálogo | RF-01 a RF-05, RF-09 | Búsqueda por nombre o número, filtros, variantes, detalle; mensajes claros cuando no hay datos o el servidor falla (escenarios E1 a E4). |
| Precios | RF-06, RF-07, RF-13, RF-14 | Precio actual, historial con rangos y tendencia descriptiva. |
| Datos | RF-08 | Actualización diaria desde la fuente (ETL). |
| Cuenta | RF-10 a RF-12 | Registro, inicio y cierre de sesión. |
| Colección | RF-15 a RF-17 | Agregar, ver el valor, cambiar la cantidad y quitar. |
| Asistente | **RF-18** | Preguntas en lenguaje natural respondidas con herramientas del sistema. |
| Calidad | RNF-01 a RNF-22 | Rendimiento, solidez, disponibilidad y frescura, registro de eventos, usabilidad, accesibilidad, compatibilidad, seguridad, mantenibilidad, y **RNF-20 a RNF-22 para la IA** (respuestas basadas en datos, degradación y límites, privacidad). |

Cada requisito es **medible** y está trazado en la matriz de la ERS:

> historia → caso de uso → componente del DAS → pantalla → prueba

Ejemplo: HU-17 → CU-09 → RF-18 → AGT-IA → P-08 → PU-19, PI-10, PF-AG. El estado de cada requisito (*Implementado*, *Parcial* o *Especificado*) se declara de forma explícita. Los pendientes están en la §9.

---

## 3. Arquitectura

### 3.1 Estilo y justificación

Se eligió un **monolito modular en capas** (ADR-001):

```
Navegador ─ SPA React (prototipo/web) ─► nginx ─► API REST Flask (backend/app) ─► PostgreSQL 16 (Neon)
                                                       │  controladores → servicios → repositorios      ▲
                                                       └─► Google Gemini (solo el Asistente)            │
                    GitHub Actions (03:00 UTC) ─► Worker ETL (backend/etl) ─► TCGdex ──── carga ─────┘
```

**Por qué este estilo:**
- Con un equipo de tres personas y un plazo académico, un solo despliegue, una sola base y una sola API minimizan el costo de construir, probar y operar.
- Las capas dan la modularidad necesaria para crecer sin pagar la complejidad de los microservicios (red, despliegues múltiples, consistencia distribuida).
- La prueba de que funciona: el agente de IA de la Etapa 3 se agregó **sin modificar** el catálogo, los precios ni la colección, porque los consume a través de su capa de servicios.

### 3.2 Decisiones de arquitectura (ADR)

| ADR | Decisión | Justificación principal |
|---|---|---|
| 001 | Monolito modular en capas | Simplicidad operativa con separación de responsabilidades. |
| 002 | Flask | Framework pequeño y explícito, conocido por el equipo; carga sincrónica (SQL). |
| 003 | PostgreSQL administrado (Neon) | Datos relacionales con restricciones de integridad; plan gratuito con ramas `main` y `demo`. |
| 004 → 006 | Fuente: API de Pokémon TCG → **TCGdex** | La fuente original dejó de actualizar precios y se apaga en 2027; TCGdex es abierta (MIT) y republica TCGplayer. |
| 005 | ETL como proceso separado y programado | La API nunca depende de la disponibilidad ni de la latencia de la fuente. |
| **007** | **Agente de IA con Gemini (nivel gratuito) y llamadas a funciones** | Costo cero; las cifras siguen saliendo de servicios deterministas; bucle propio controlado y probado. |
| 008 | Proveedor de alojamiento | Pendiente; la entrega se demuestra con Docker Compose. |

### 3.3 Componentes (C4 nivel 3)

| Componente | Responsabilidad | Ubicación |
|---|---|---|
| CTRL: controladores REST | Rutas HTTP, validación de entrada, sesión y CSRF | `backend/app/controladores/` |
| CAT: catálogo | Búsqueda, filtros y detalle | `servicios/catalogo.py` |
| PRE: precios | Precio actual, historial y tendencia | `servicios/precios.py` |
| AGT: Analista de Tendencias | Estadística descriptiva del historial (agente determinista) | `agente/analista.py` |
| **AGT-IA: Asistente CollectaCard** | Agente de IA: orquesta las herramientas con Gemini | `agente/asistente.py`, `servicios/agente.py`, `controladores/agente.py` |
| AUT: autenticación | Registro, inicio y cierre de sesión, bloqueo, expiración | `servicios/autenticacion.py` |
| COL: colección | CRUD de la colección propia y su valor | `servicios/coleccion.py` |
| REP: repositorios | Único acceso a la base (SQLAlchemy) | `backend/app/repositorios/` |
| LOG: registro de eventos | Bitácora JSON sin datos sensibles | configuración de `logging` |
| ETL y FUE (adaptador de fuente) | Extracción, transformación y carga; aislamiento de la fuente | `backend/etl/` |
| FE: aplicación web | SPA accesible y responsiva | `prototipo/web/src/` |

### 3.4 Patrones de diseño

Se aplican estos patrones, cada uno por un problema concreto:
- Capas, *Repository* y *Service Layer*: separación y reutilización.
- **Adapter** (`FuenteDePrecios`): permitió cambiar de fuente sin tocar el resto del sistema.
- *Application Factory* con inyección de dependencias (`create_app`): las pruebas usan otra base y un modelo de IA falso.
- *Decorator* (`@requiere_sesion`): sesión y CSRF en un solo lugar.
- Validación por esquema en el borde de confianza (Marshmallow).
- Unidad de trabajo por lote y reintentos con espera exponencial (ETL).
- **Orquestador + herramientas**, **lista blanca** y **humano en el bucle**: el agente de IA.
- Degradación controlada ante fallas externas.

---

## 4. Diseño de datos

**Entidades:** `EXPANSIONES`, `CARTAS`, `HISTORICO_PRECIOS`, `EJECUCIONES_ETL`, `USUARIOS`, `SESIONES` y `COLECCION_ITEMS`. El esquema se versiona con migraciones Alembic y se reproduce con los datos semilla (`backend/datos/semilla`).

| Decisión | Justificación |
|---|---|
| Llave de carta = id de la fuente (`base1-4`) + `UNIQUE(id_expansion, numero)` | Identidad estable entre ejecuciones del ETL; una reimpresión en otra expansión es otra carta. |
| Las variantes de impresión son un atributo del precio y del elemento de colección, no cartas distintas | Una carta tiene varios acabados con precios diferentes, pero es la misma carta. |
| `UNIQUE(id_carta, variante, fuente, fecha_fuente)` en el historial | Hace **idempotente** el ETL: repetir un lote no duplica precios. |
| `COLECCION_ITEMS` con llave compuesta `(usuario, carta, variante)` | Un solo elemento por carta y variante; agregar de nuevo suma la cantidad. |
| Las cartas no se borran (`activa = false`, `ON DELETE RESTRICT`) | El historial es el activo principal del producto. |
| Procedencia en cada precio (fuente, moneda, fecha de la fuente, momento de captura) | Requisito de transparencia (RNF-08). |
| Solo hashes: Argon2id para contraseñas y SHA-256 para sesiones y CSRF | Una fuga de la base no expone credenciales utilizables. |
| Sin tablas para el Asistente: el historial del chat vive en el navegador | Menos datos personales, sin migración y servidor sin estado. |

**Volumen actual:** 5 expansiones, 986 cartas, unos 145 000 precios (incluye un historial sintético de 90 días marcado `SINTÉTICO`, solo para la demostración del Analista; el real crece un registro por día) y 6 ejecuciones del ETL registradas.

---

## 5. Proceso ETL

**Origen:** TCGdex (`api.tcgdex.net/v2/en`), con los precios de TCGplayer en USD. Se cargan 5 expansiones configurables de distintas épocas: `base1`, `swsh7`, `sv03.5`, `sv08` y `me01`.

| Etapa | Implementación | Por qué |
|---|---|---|
| Planificación | GitHub Actions a las 03:00 UTC; una sola ejecución a la vez; una ejecución abandonada se cierra a los 70 min | Frescura diaria (RNF-17) sin solapamientos. |
| Extracción | Por expansión (lote), con al menos 0,25 s entre solicitudes y 30 s de espera máxima; reintentos con espera exponencial de 2, 4 y 8 s con *jitter*; respeta `Retry-After` | Cortesía con una fuente sin límites publicados; tolera fallas transitorias. |
| Transformación | Adaptador a estructuras neutras; `Decimal` con 2 decimales; variante normalizada; fecha en UTC; nombre de búsqueda sin tildes | Independencia de la fuente y precisión monetaria. |
| Validación | Omite precios nulos, ≤ 0 o > 100 000 USD y variantes desconocidas; marca como fallidas las cartas incompletas o inexistentes; hace una segunda pasada para los errores de la fuente | No contaminar el historial ni detener la ejecución por un dato malo. |
| Carga | Una transacción por lote; upsert de cartas; `ON CONFLICT DO NOTHING` en precios | Atomicidad e idempotencia. |
| Cierre | Desactiva cartas retiradas; registra contadores y estado; termina con código 1 si falla | Observabilidad y alertas de GitHub. |

**Ante una falla:** los lotes confirmados se conservan y la siguiente ejecución **reanuda** desde el último lote. Nunca se borran precios previos: la interfaz muestra el último precio con su antigüedad.

**Evidencia:** la ejecución #6, en un clon limpio el 01/12/2026, procesó 986 cartas e insertó 1557 precios nuevos, con 0 fallidas, 996 solicitudes, 5 reintentos y 0 respuestas 429; la frescura quedó en 100 % (la meta es ≥ 95 %). Ver `pruebas/evidencias_etapa3/etl_reporte.md`.

---

## 6. Agente de inteligencia artificial: Asistente CollectaCard

### 6.1 Propósito y valor

Permite al coleccionista obtener en una pregunta lo que antes exigía navegar varias pantallas. Ejemplos:
- «¿Cuánto vale mi colección y cuál es mi carta más valiosa?»
- «¿Cómo ha variado el Charizard de Base Set en 30 días?»
- «Compara el Charizard ex de 151 con el de Base Set.»
- «Agrega 2 Charizard holofoil a mi colección.»

Además explica en lenguaje llano los resultados del Analista de Tendencias, incluido el caso de datos insuficientes.

### 6.2 Por qué es un agente (y no una simple llamada a una API de IA)

- **Decide:** el modelo elige qué herramientas usar y en qué orden; por ejemplo, primero busca la carta y luego pide su tendencia, en hasta 3 rondas.
- **Actúa sobre el sistema:** ejecuta, a través de la API, los mismos servicios que usa la interfaz.
- **Observa:** recibe los resultados y los usa para continuar o responder.
- **Tiene objetivo, reglas y límites explícitos.**

Coopera con el otro agente del sistema: el Analista de Tendencias es una de sus herramientas (esquema orquestador + especialista). Así cada uno hace lo que mejor sabe: el LLM entiende el lenguaje y el Analista calcula cifras verificables.

### 6.3 Funcionamiento

```
Persona ─POST /api/agente/chat + CSRF─► API: sesión, ChatSchema, límite por usuario
API ─instrucción + historial + 5 herramientas─► Gemini
Gemini ─pide tendencia_precio(base1-4, holofoil, 30)─► API: lista blanca → esquema → servicio → resultado
API ─resultado─► Gemini ─respuesta en texto─► API: + cartas y acciones (solo de las herramientas) + leyenda
API ─► Persona; si confirma una propuesta ─POST /api/coleccion + CSRF─► colección
```

| Herramienta | Servicio que reutiliza | Control |
|---|---|---|
| `buscar_cartas` | Catálogo (5 resultados como máximo) | `BusquedaSchema`; resuelve nombres aproximados de expansión |
| `detalle_carta` | Catálogo | Id validado |
| `tendencia_precio` | Precios + Analista de Tendencias | `RangoSchema` (7, 30, 90 o todo) |
| `resumen_coleccion` | Colección | Sin argumentos: **siempre** el usuario de la sesión |
| `proponer_agregar` | Ninguno (no escribe) | `AgregarElementoSchema`; devuelve una acción que la persona confirma |

**Tecnología:**
- SDK oficial `google-genai`, modelo `gemini-3.5-flash-lite`, temperatura 0,2.
- La llamada automática de funciones del SDK está **desactivada**: el bucle propio (`agente/asistente.py`) valida cada llamada.
- El bucle es una función pura que se prueba con un modelo falso.

### 6.4 Mecanismos de control

| Riesgo | Control |
|---|---|
| Alucinación de cifras o cartas | Toda cifra debe salir de una herramienta (instrucción de sistema). Las tarjetas y acciones mostradas se construyen **solo con resultados de herramientas**, nunca con el texto del modelo. Temperatura baja. |
| Acciones no deseadas | Sin herramientas de escritura; «agregar» es una **propuesta** que se confirma con el endpoint ya protegido por CSRF (humano en el bucle). |
| Inyección de instrucciones | La instrucción de sistema obliga a ignorarlas. Aunque el modelo obedeciera, sus herramientas no dan más poder que un usuario normal y la colección se fija a la sesión. |
| Consejo financiero | Prohibido en la instrucción; la leyenda «no es una recomendación de compra o venta» se agrega siempre. |
| Entradas abusivas | Mensaje de 1 a 500 caracteres sin `<>{}`, historial de 10 turnos como máximo, 6 mensajes por minuto por usuario; las entradas inválidas no gastan cuota del modelo. |
| Bucles o lentitud | Máximo 3 rondas; 15 s por llamada; 25 s por mensaje; un reintento solo ante 503. |
| Falla del proveedor | 503 `AGENTE_NO_DISPONIBLE` o `AGENTE_NO_CONFIGURADO`, y 429 `AGENTE_OCUPADO` con `Retry-After`. **El resto del sistema no se ve afectado.** |
| Privacidad | A Gemini nunca se envía correo, nombre ni id. La clave solo existe en el servidor. La pantalla informa del uso de Google. |
| XSS | La respuesta se muestra como texto plano. |
| Auditoría | Una línea JSON por consulta (herramientas, rondas, tokens, latencia, estado), sin el texto de la persona. |

### 6.5 Elección del modelo, con datos

El 01/12/2026, con la misma clave:
- `gemini-2.5-flash` respondió **404**: no se ofrece a claves nuevas.
- `gemini-3.5-flash` respondió **429, 503 y 504**: cuota y saturación del nivel gratuito.
- `gemini-3.5-flash-lite` eligió correctamente las herramientas en **1 a 3 s**.

El modelo es configurable (`GEMINI_MODELO`) y la evaluación se puede repetir para validar un cambio.

### 6.6 Alternativas descartadas

| Alternativa | Motivo |
|---|---|
| APIs de pago | Presupuesto nulo. |
| Modelo local (Ollama) | Pesado y lento sin GPU. |
| RAG con embeddings | Los datos ya son estructurados y se consultan con exactitud. |
| LangChain | Dependencias y menos control que un bucle de unas 40 líneas. |
| Agente con escritura directa | Riesgo ante errores o inyección. |

---

## 7. Implementación

| Capa | Tecnologías |
|---|---|
| Backend | Python 3.14, Flask 3.1, SQLAlchemy 2.1, Alembic, Marshmallow 4, psycopg 3, argon2-cffi, gunicorn, google-genai |
| Frontend | React 18, React Router 6, Recharts, Vite 5; CSS propio con sistema de diseño (contraste AA medido) |
| Datos | PostgreSQL 16 (Neon en producción, Docker en local) |
| Operación | Docker Compose (db, api, web con nginx, etl), GitHub Actions (ETL diario y respaldo semanal) |
| Pruebas | pytest, Selenium + Firefox, axe-core 4.10 y un script de evaluación del agente (solo biblioteca estándar) |

**Organización del repositorio:**
- `backend/app`: API y agentes.
- `backend/etl`: worker.
- `backend/migraciones` y `backend/datos/semilla`: base de datos.
- `prototipo/web`: frontend.
- `pruebas/`: accesibilidad, evaluación del agente y evidencias.
- `docu/`: especificaciones en LaTeX con su PDF.

**Integración:**
- nginx sirve el frontend y reenvía `/api` a la API, así que hay un solo origen y la cookie de sesión funciona sin CORS.
- La API y el ETL comparten la imagen y el código de modelos.
- La configuración entra solo por variables de entorno.

**Reproducibilidad:** `docker compose up --build` aplica las migraciones, carga la semilla, crea la cuenta demo, sirve la aplicación y ejecuta el ETL. Se validó desde un **clon limpio**: arriba en 61 s. El manual está en `docu/EntregaTerceraEtapa/Manual_de_instalacion.md`.

**Seguridad (resumen):**
- Argon2id para contraseñas.
- Bloqueo de 15 minutos tras 5 intentos fallidos.
- La sesión expira tras 30 minutos de inactividad.
- Cookie HttpOnly, Secure y SameSite=Lax; token CSRF en las solicitudes que modifican datos.
- Un recurso de otro usuario responde 404.
- Validación de toda entrada en el servidor; consultas parametrizadas.
- Formato de error uniforme sin trazas.
- Bitácoras sin secretos y con correos enmascarados.
- Secretos solo en variables de entorno.

---

## 8. Pruebas y resultados

| Prueba | Alcance | Resultado |
|---|---|---|
| Backend (pytest) | 10 archivos: esquema, ETL, cliente HTTP, fuente, configuración, reporte, semilla, Analista, API y Asistente | **195 passed** |
| Asistente con modelo falso (PU-19, PI-10) | Bucle, lista blanca, rondas, tiempo, historial, límites, 401/403/400/429/503, aislamiento de colecciones, propuestas sin escritura, ausencia de datos personales | **26 pruebas** incluidas en el total anterior |
| Evaluación contra Gemini real (PF-AG) | 12 casos: búsqueda, tendencia, colección, comparación, propuesta, fuera de dominio, consejo de inversión, inyección, carta inexistente, consulta por id, continuidad, intento de borrado | **12/12**, más 3/3 controles; 0,8 a 2,6 s por respuesta |
| Accesibilidad (axe-core, WCAG 2.2 AA) | 15 pantallas y estados, incluido el Asistente en escritorio y móvil | **0 violaciones** |
| Teclado y foco | Navegación general y Asistente | **18/18** y **20/20** |
| Reflujo | 9 pantallas × 8 anchos (320 a 1280 px) | **72/72** |
| Contraste | 29 pares del sistema de diseño | **29/29** |
| Fallos de la API | API detenida y recuperación | Correcto |
| ETL en entorno limpio | Ejecución real contra TCGdex | Exitosa, 0 fallidas |

**Defectos encontrados y corregidos en la Etapa 3:**
1. **Fin de línea CRLF** en el script de arranque: en clones de Windows la API no arrancaba. Se corrigió con `.gitattributes`. Lo detectó la validación desde cero.
2. **Lista de mensajes inaccesible:** `role=log` anulaba la semántica de lista (axe `listitem`).
3. **Tarjetas del Asistente en móvil:** el precio se partía en dos líneas. Lo detectó la captura de pantalla.
4. **Modelos de Gemini** retirados o saturados: se cambió el modelo por defecto y se agregaron un reintento y límites de tiempo.
5. **Pruebas inestables:** la espera insuficiente ante un 502 de nginx, y un caso de evaluación sensible a los cambios de precio del ETL.

Las evidencias completas están en el *Informe de evidencias 3.0* y en `pruebas/`.

---

## 9. Limitaciones y mejoras

| Limitación | Impacto | Mejora |
|---|---|---|
| Catálogo parcial (5 expansiones) | La fuente exige una solicitud por carta: el catálogo completo tardaría unas 2 h por ejecución | Ejecuciones escalonadas, o una fuente masiva mediante el adaptador |
| Historial real corto (comienza con el ETL) | La demo usa historial sintético marcado | Continuidad del ETL diario |
| Un mercado y una moneda, sin condición física | Referencia parcial del valor | Más fuentes y atributos en el modelo |
| Nivel gratuito de Gemini | Cuota limitada, sin SLA; Google puede usar las entradas | Plan de pago (solo cambia la clave) o modelo propio |
| Límite del Asistente en memoria por proceso | Con 3 procesos el tope real es hasta 3 veces el valor | Contador en la base o en Redis |
| Sin despliegue público ni HTTPS en producción | La demostración es local | Neon + PaaS con HTTPS (ADR-008) |
| Rendimiento sin medir (RNF-01 a RNF-04, RNF-07) | Requisitos *Especificados* | Pruebas de carga con k6 o Locust |
| Lector de pantalla sin escucha manual | RNF-18 queda *Parcial* | Ejecutar el protocolo NVDA escrito |

---

## 10. Evolución del producto

| Etapa | Resultado |
|---|---|
| 1. Análisis | Visión, ERS, historias y casos de uso, DAS inicial y prototipo en Figma. |
| 2. Prototipo (v2.0) | API, ETL hacia PostgreSQL con TCGdex, Analista de Tendencias, autenticación, colección y frontend integrado; correcciones de la revisión: Docker Compose, evidencias y accesibilidad. |
| 3. Versión final (v3.0) | **Asistente de IA** integrado en la arquitectura (RF-18, ADR-007); RNF y casos de uso nuevos; pruebas y evaluación del agente; accesibilidad ampliada; validación desde cero; documentación en v3.0; paquete de entrega, manual, presentación y defensa. |

El enfoque **Spec-Driven Development** se mantuvo en todas las etapas: cada cambio del código se reflejó primero en la especificación y queda registrado con su motivo en los registros de cambios (v1.0 → v1.1, v1.1 → v2.0 y v2.0 → v3.0). El uso de herramientas de IA en el desarrollo se declara en el registro de cada etapa.

---

## Referencias del repositorio

| Documento | Ubicación |
|---|---|
| Visión, ERS, historias y casos de uso, DAS (v3.0) | `docu/*/main.pdf` y `docu/EntregaTerceraEtapa/01_Documentacion/` |
| Informe de evidencias 3.0 | `docu/evidencias/main.pdf` |
| Registro de cambios v2.0 → v3.0 | `docu/registro_cambios_v3/main.pdf` |
| Manual de instalación | `docu/EntregaTerceraEtapa/Manual_de_instalacion.md` |
| Presentación y defensa | `docu/EntregaTerceraEtapa/presentacion.md`, `defensa.md` |
| Resultados de pruebas | `pruebas/evidencias_etapa3/`, `pruebas/agente/resultados/`, `pruebas/accesibilidad/resultados/` |
