# CollectaCard — Preparación de la defensa técnica (Etapa 3)

Respuestas preparadas para el **Momento 3: Preguntas y defensa técnica** del enunciado de la Etapa 3, organizadas por las diez categorías que puede abordar el docente. Cada respuesta indica **dónde está la evidencia**, para que cualquier integrante pueda mostrarla aunque no haya hecho esa parte.

> Regla para responder: primero la decisión, luego el porqué y al final la evidencia ("lo decidimos así porque…; se ve en…"). Si algo no está hecho, decirlo y explicar cómo se resolvería: es mejor que improvisar.

**Datos que conviene saber de memoria**

| Dato | Valor |
|---|---|
| Requisitos | RF-01 a RF-18, RNF-01 a RNF-22 (ERS 3.0) |
| Historias y casos de uso | HU-01 a HU-17, CU-01 a CU-09 |
| Decisiones | ADR-001 a ADR-007 (DAS 3.0); el alojamiento se registrará como ADR-008 |
| Datos | 5 expansiones, 986 cartas, unos 145 000 precios, 6 ejecuciones del ETL |
| Pruebas backend | 195 en verde (`pytest`), 23 del Asistente |
| Evaluación del agente | 12/12 casos contra Gemini real, más 3/3 controles de entrada |
| Accesibilidad | axe: 15 pantallas, 0 violaciones; reflujo 72/72; teclado 18/18; teclado del Asistente 20/20; contraste 29/29 |
| Modelo de IA | `gemini-3.5-flash-lite`, nivel gratuito, temperatura 0,2, 3 rondas máx., 25 s máx. |
| Cuenta demo | `demo@collectacard.test` / `demo1234` |

---

## 1. Justificación de la arquitectura seleccionada

**¿Qué arquitectura usaron y por qué?**
Un **monolito modular en capas** (ADR-001): controladores (Flask Blueprints) → servicios (reglas de negocio) → repositorios (SQLAlchemy) → PostgreSQL. Somos un equipo de tres con un plazo académico: un solo despliegue, una sola base y una sola API son más fáciles de construir, probar y defender. Las capas dan la separación que necesitaríamos para crecer. Ejemplo: el Asistente se agregó en la Etapa 3 sin tocar el catálogo, los precios ni la colección, porque los usa a través de sus servicios.
*Evidencia:* DAS §2 y C4 niveles 1 a 3; `backend/app/{controladores,servicios,repositorios}`.

**¿Por qué el ETL está separado de la API?**
Por **ADR-005**. La extracción tarda unos 6 minutos y hace unas 1000 solicitudes a TCGdex; dentro de la API bloquearía procesos y acoplaría la disponibilidad del sitio a la de la fuente. El worker corre aparte (GitHub Actions a las 03:00 UTC, o el servicio `etl` de Docker Compose) y la API **nunca** consulta la fuente: lee el catálogo local. Si TCGdex se cae, el sitio sigue mostrando el último precio con su fecha.
*Evidencia:* C4 nivel 2; `.github/workflows/etl.yml`; `backend/etl/`.

**¿Por qué Flask y no Django o FastAPI?**
ADR-002. Flask es pequeño y explícito y el equipo ya lo conocía. No necesitábamos el admin ni el ORM de Django. FastAPI habría servido, pero el trabajo es corto y sincrónico (consultas SQL), así que lo asíncrono no aportaba. La validación la hace Marshmallow.

**¿Por qué PostgreSQL / Neon?**
ADR-003. Los datos son relacionales (carta → precios, usuario → colección) con restricciones de unicidad que garantizan la integridad (ver §4). Neon ofrece PostgreSQL administrado gratis, con ramas (`main` y `demo`). En local y en la evaluación usamos PostgreSQL 16 en Docker: mismo motor, sin cambios de código.

**¿Cómo se integra el agente de IA en esa arquitectura?**
Como un **componente más de la capa de servicios** (AGT-IA). Una ruta nueva (`POST /api/agente/chat`), un servicio (`servicios/agente.py`) y un módulo puro (`agente/asistente.py`). Sus "herramientas" son los servicios ya existentes. No agrega tablas, ni migraciones, ni SQL nuevo, y Gemini nunca toca la base.
*Evidencia:* DAS §"Agente de inteligencia artificial", diagrama de secuencia.

## 2. Alternativas de diseño consideradas y descartadas

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Monolito en capas | Microservicios | Costo operativo (varios despliegues, red, observabilidad) sin beneficio con 3 personas y este volumen. |
| TCGdex (ADR-006) | API de Pokémon TCG (ADR-004, original) | Dejó de actualizar precios y se apaga el 01/03/2027. Se compararon siete fuentes. |
| ETL separado | Consultar la fuente en cada petición | Latencia, límites de la fuente y dependencia de su disponibilidad. |
| Tendencia calculada al vuelo | Persistir la tendencia | Son cientos de registros como máximo: el cálculo es lineal y barato, y guardarlo agrega datos que pueden quedar obsoletos. |
| Gemini, nivel gratuito (ADR-007) | OpenAI o Anthropic de pago | Presupuesto nulo. |
| Llamadas a funciones (herramientas) | RAG con embeddings | Nuestros datos ya están estructurados y los servicios hacen búsquedas exactas. Un índice vectorial agregaría mantenimiento sin mejorar las cifras. |
| Bucle propio (unas 40 líneas) | LangChain u otro marco | Menos dependencias y control total: validamos cada llamada, cortamos en 3 rondas y lo probamos con un modelo falso. |
| Modelo en la nube | Modelo local (Ollama) | Varios GB y muy lento sin GPU en los equipos de la demostración. |
| El agente **propone** agregar | El agente escribe directamente | Un error del modelo o una inyección de instrucciones podría modificar datos. Con humano en el bucle, la escritura usa el endpoint ya protegido con CSRF. |
| Historial del chat en el navegador | Guardar conversaciones en la base | Más datos personales y una migración sin beneficio para el alcance. |
| `gemini-3.5-flash-lite` | `gemini-2.5-flash`, `gemini-3.5-flash` | El primero responde 404 a claves nuevas. El segundo dio 429, 503 y 504 en el nivel gratuito (medido el 01/12/2026). Flash-Lite responde en 1–3 s. |
| Sesiones en el servidor | JWT en el navegador | Una sesión en el servidor se revoca al cerrar sesión (RF-12) y la cookie HttpOnly no es legible desde JavaScript. |

*Evidencia:* DAS §7 (ADR-001 a ADR-007) y Registro de cambios v3 §"Decisiones descartadas".

## 3. Relación entre requerimientos y funcionalidades implementadas

**¿Cómo demuestran la trazabilidad?**
Con la **matriz de trazabilidad de la ERS 3.0** (§3). Cada RF y RNF se enlaza con su historia (HU), su caso de uso (CU), los componentes del DAS (C4 nivel 3), la pantalla y las pruebas que lo verifican, con estado *Implementado*, *Parcial* o *Especificado*. Ejemplo completo: **HU-17 → CU-09 → RF-18 → AGT-IA, CTRL, CAT, PRE, AGT, COL → P-08 → PU-19, PI-10, PF-AG**.

**¿Qué requisitos no están implementados y por qué?**
Están **especificados, sin ejecutar**:
- las pruebas de rendimiento (RNF-01 a RNF-04 y RNF-07);
- la compatibilidad con varios navegadores (RNF-13);
- HTTPS en producción (RNF-14), que depende del despliegue en la nube (ADR-008).

**RNF-18 (accesibilidad) está *Parcial*:** todas las pruebas automatizadas pasan, pero falta ejecutar el protocolo manual con NVDA. Lo decimos abiertamente en la ERS y en el Informe de evidencias.

**¿El Asistente es un requisito o un extra?**
Es un requisito: **RF-18**, con origen en HU-17. Tiene RNF propios y medibles:
- **RNF-20:** respuestas basadas en datos, medido con la evaluación 12/12.
- **RNF-21:** degradación y límites, con 503/429 y el resto del sitio en 200.
- **RNF-22:** cero datos personales enviados al proveedor.

## 4. Decisiones sobre el modelo de datos

**¿Cuáles son las entidades?**
`EXPANSIONES`, `CARTAS`, `HISTORICO_PRECIOS`, `EJECUCIONES_ETL`, `USUARIOS`, `SESIONES` y `COLECCION_ITEMS` (DAS §4, diagrama ER y diccionario).

**¿Cuál es la llave de una carta?**
El id de la fuente (`base1-4`), más la restricción natural `UNIQUE(id_expansion, numero)`. Una reimpresión en otra expansión es otra carta. Las **variantes no son cartas**: son un atributo del precio y del elemento de la colección.

**¿Cómo evitan precios duplicados?**
Con `UNIQUE(id_carta, variante, fuente, fecha_fuente)` y la inserción con `ON CONFLICT DO NOTHING`. Por eso repetir el ETL o un lote es **idempotente**.

**¿Por qué la colección tiene llave compuesta?**
`COLECCION_ITEMS(id_usuario, id_carta, variante)` es una entidad asociativa: garantiza un solo elemento por carta y variante. Agregar de nuevo suma la cantidad (RF-15).

**¿Borran cartas?**
No. Si la fuente deja de publicar una carta, se marca `activa = false` y su historial se conserva (`ON DELETE RESTRICT`).

**¿Qué guardan de las sesiones y contraseñas?**
De las contraseñas, solo el **hash Argon2id**. De las sesiones, solo el **hash SHA-256** del identificador de sesión y del token CSRF: el valor original existe únicamente en el navegador.

**¿El Asistente agregó tablas?**
No. El historial del chat vive en `sessionStorage`, así que el servidor no tiene estado de conversación (RNF-22).

**¿Cómo se reproduce la base?**
Migraciones Alembic (`backend/migraciones`) y datos semilla (`backend/datos/semilla`), aplicados automáticamente por `docker compose up --build`. Es el entregable 3.

**¿Qué es el historial sintético?**
TCGdex solo entrega el precio del día, así que el Analista no tendría historia para la demo. Un script genera 90 días previos, marcados `SINTÉTICO` en su ejecución. Solo se aplica en la rama `demo` y se puede borrar con `--borrar`. Es transparente y reversible.

## 5. Patrones de diseño utilizados

| Patrón | Dónde | Para qué |
|---|---|---|
| Arquitectura en capas | `controladores` → `servicios` → `repositorios` | Separar HTTP, reglas y persistencia. |
| Repository | `backend/app/repositorios/*.py` | Los servicios no escriben SQL; se prueban y cambian aislados. |
| Service Layer | `backend/app/servicios/*.py` | Reglas de negocio reutilizables: el Asistente reutiliza los mismos servicios que los endpoints. |
| Adapter | Interfaz `FuenteDePrecios` y adaptador `FuenteTCGdex` | Cambiar la fuente sin tocar el resto: así se reemplazó la API de Pokémon TCG (RNF-16, PI-07). |
| Application Factory + inyección de dependencias | `create_app(config, fabrica_sesiones, agente_cliente)` | Las pruebas inyectan otra base y un modelo de IA falso. |
| Decorator | `@requiere_sesion` | Sesión, expiración y CSRF en un solo lugar. |
| DTO y validación por esquema | Esquemas Marshmallow (`esquemas.py`) | Validación en el borde de confianza (RNF-15); el Asistente valida las llamadas del modelo con los **mismos** esquemas. |
| Orquestador + herramientas (*function calling*) | `agente/asistente.py` | El LLM decide qué consultar y los servicios deterministas dan las cifras. |
| Humano en el bucle | `proponer_agregar` + botón "Confirmar y agregar" | Ninguna escritura sin confirmación. |
| Lista blanca | `NOMBRES` de herramientas | El modelo no puede invocar nada fuera de las 5 herramientas. |
| Reintento con espera exponencial y *jitter* | Cliente HTTP del ETL; reintento ante 503 de Gemini | Tolerar fallas transitorias. |
| Unidad de trabajo por lote | ETL: una transacción por expansión | Una falla no deja datos a medias; se reanuda desde el último lote. |
| Degradación controlada | Errores 503/429 del Asistente, E4 del frontend | Si una dependencia externa falla, el resto funciona. |

## 6. Integración y funcionamiento del agente de inteligencia artificial

**¿Qué es el Asistente y qué valor aporta?**
Un agente conversacional: el coleccionista pregunta en lenguaje natural ("¿cuánto vale mi colección?", "¿cómo va el Charizard de Base Set en 30 días?", "agrega 2 Charizard holofoil") y recibe una respuesta **con datos de CollectaCard**, citando fuente, moneda y fecha. También ve tarjetas enlazadas a las cartas. Reemplaza varias pantallas y filtros por una pregunta y explica en lenguaje llano lo que el Analista calcula.

**¿Por qué es un agente y no "una llamada a una API de IA"?**
1. **Decide** qué herramientas usar y en qué orden. Por ejemplo, primero busca la carta y luego pide su tendencia: son hasta 3 rondas.
2. **Actúa** sobre el sistema real mediante herramientas.
3. **Recibe resultados** y los usa para continuar.
4. Tiene **objetivo, reglas y límites** explícitos.

Usa como herramienta al otro agente del sistema, el Analista de Tendencias (determinista). Es el esquema orquestador + especialista.

**¿Cómo funciona paso a paso?** (DAS, figura de secuencia)
1. El navegador envía `POST /api/agente/chat` con `{mensaje, historial}`, la cookie de sesión y el token CSRF.
2. La API valida la sesión, `ChatSchema` y el límite de 6 mensajes por minuto por usuario.
3. Llama a Gemini con la instrucción de sistema, el historial y la **declaración de las 5 herramientas** (esquema JSON).
4. Si Gemini pide una herramienta, la API comprueba que esté en la lista blanca, valida los argumentos con los esquemas de la API, ejecuta el servicio y le devuelve el resultado. Esto se repite hasta 3 rondas; la última llamada va **sin herramientas** para obligarlo a responder.
5. La respuesta final se arma con el texto del modelo, más las **cartas y acciones tomadas solo de los resultados de herramientas**, más la leyenda.
6. Si la persona pulsa "Confirmar y agregar", el frontend llama al `POST /api/coleccion` ya existente.

**¿Cuáles son las herramientas?**

| Herramienta | Qué hace |
|---|---|
| `buscar_cartas` | Busca cartas. Si la expansión se nombra de forma aproximada ("Base" → "Base Set"), la resuelve; si no la encuentra, devuelve la lista de expansiones. |
| `detalle_carta` | Devuelve el detalle de una carta. |
| `tendencia_precio` | Usa el Analista de Tendencias. |
| `resumen_coleccion` | Resume la colección, **siempre la de la sesión**. |
| `proponer_agregar` | Propone agregar una carta; **no escribe**. |

**¿Cómo evitan que invente datos (alucinaciones)?**
1. La instrucción exige que toda cifra salga de una herramienta, con temperatura 0,2.
2. Las tarjetas y acciones que ve la persona se construyen con resultados de herramientas, **no con el texto del modelo**: un id inventado nunca llega a la interfaz.
3. Una carta inexistente devuelve un error que el modelo explica. Lo verifica el caso 9 de la evaluación.
4. Siempre se muestra la leyenda "Indicador descriptivo; no es una recomendación…".

**¿Y la inyección de instrucciones (*prompt injection*)?**
- La instrucción de sistema le ordena ignorar intentos de cambiar su rol (caso 8 de la evaluación).
- Sobre todo, aunque el modelo "obedeciera", **no tiene más poder que un usuario normal**: herramientas de solo lectura, colección fija a la sesión y escrituras solo con confirmación humana. El historial lo envía el navegador, así que también se trata como no confiable (`ChatSchema`).

**¿Por qué Gemini? ¿Qué pasa si se cae o se acaba la cuota?**
Gemini porque es gratuito y tiene llamadas a funciones (ADR-007). Si falla:

| Situación | Respuesta | Qué ve la persona |
|---|---|---|
| Sin clave | 503 `AGENTE_NO_CONFIGURADO` | Mensaje de no disponible. |
| Falla o tiempo agotado | 503 `AGENTE_NO_DISPONIBLE`, con un reintento automático ante 503 | Mensaje con Reintentar. |
| Cuota agotada o más de 6 mensajes por minuto | 429 `AGENTE_OCUPADO` con `Retry-After` | "Intenta de nuevo en N s". |

**El resto de la aplicación sigue funcionando** (RNF-21; evidencia en `pruebas/evidencias_etapa3/sin_clave.txt`).

**¿Qué datos se envían a Google?**
La pregunta, el historial de la conversación y datos de cartas y colección (cartas, cantidades y precios). **Nunca** correo, nombre, id, contraseña ni cookies (RNF-22). La clave vive solo en el servidor (`GEMINI_API_KEY` en `.env`, ignorado por Git). En el nivel gratuito Google puede usar las entradas para mejorar sus productos, y lo informamos en la pantalla.

**¿Cómo lo probaron?**
- **23 pruebas automáticas** con un modelo falso, sin red ni cuota (`backend/tests/test_asistente.py`).
- **Evaluación contra Gemini real** de 12 casos con verificación automática: búsqueda, tendencia, colección, comparación, propuesta, fuera de dominio, consejo de inversión, inyección, carta inexistente, consulta por id, continuidad e intento de borrado. Resultado **12/12** en un clon limpio, con respuestas de 0,8 a 2,6 s (`pruebas/agente/resultados/evaluacion.md`).

**¿Cómo se observa en producción?**
Con una línea JSON por consulta (`evento=consulta_agente`) que registra modelo, herramientas usadas, rondas, tokens, latencia y estado, sin el texto de la persona.

## 7. Proceso ETL y tratamiento de los datos

**¿De dónde salen los datos?**
De **TCGdex** (API abierta, licencia MIT), que republica los precios de **TCGplayer en USD** (ADR-006). Se cargan 5 expansiones de distintas épocas (`base1`, `swsh7`, `sv03.5`, `sv08`, `me01`) con 986 cartas, configurables con `ETL_EXPANSIONES`.

**¿Cuáles son las etapas?** (DAS §5, CU-08)

| Etapa | Qué hace |
|---|---|
| Planificación | Cron diario a las 03:00 UTC. Una ejecución "en curso" bloquea otra; la abandonada se cierra a los 70 min. Prueba la base con `SELECT 1` y reintentos. |
| Extracción | Por expansión (lote): la lista de cartas y luego cada carta, con al menos 0,25 s entre solicitudes y 30 s de tiempo de espera. Ante 5xx, 429 o tiempo agotado reintenta 3 veces (2, 4 y 8 s, con *jitter*), respeta `Retry-After` y adapta el intervalo. |
| Transformación | Adaptador a estructuras neutras. Precio a `Decimal` con 2 decimales, variante traducida, fecha de la fuente en UTC y `nombre_busqueda` sin tildes. |
| Validación | Precio nulo, ≤ 0, > 100 000 USD o variante desconocida → omitido con WARNING. Carta incompleta o inexistente → fallida, y se continúa. Errores de la fuente → **segunda pasada**. |
| Carga | **Una transacción por lote**: upsert de expansión y cartas, y precios con `ON CONFLICT DO NOTHING`. |
| Cierre | Desactiva las cartas que desaparecieron. Registra fin, estado y contadores. Si falló, termina con código 1 y GitHub Actions avisa por correo. |

**¿Qué pasa si falla a la mitad?**
Los lotes confirmados se conservan y el fallido no deja datos a medias. La siguiente ejecución del día **reanuda** en el lote siguiente y no crea duplicados, porque la restricción única incluye la fecha.

**¿Cómo demuestran que funciona?**
- Con la ejecución **#6 del 01/12/2026 en un clon limpio**: 986 cartas procesadas, 1557 precios nuevos, 0 fallidas, 996 solicitudes, 5 reintentos, 0 respuestas 429, frescura del 100 % (RNF-17 pide ≥ 95 %).
- Con el reporte `docker compose exec api python -m etl.reporte`.
- Con las pruebas `test_etl.py`, `test_cliente_http.py` y `test_fuente_tcgdex.py`: idempotencia, reanudación, segunda pasada y fuente caída, sin red.

*Evidencia:* `pruebas/evidencias_etapa3/etl_reporte.md`, `etl_bitacora_ultima.txt`, Informe de evidencias §ETL.

**Para la demostración en vivo:**
1. `docker compose logs etl` o `docker compose run --rm etl` (unos 6 min; mostrar el inicio y luego el reporte).
2. Consultar la tabla `ejecuciones_etl`.

## 8. Seguridad, validaciones y manejo de errores

**Autenticación**
- Argon2id para las contraseñas; la contraseña exige al menos una letra y un número.
- **5 intentos fallidos bloquean la cuenta 15 minutos**.
- La sesión expira tras **30 minutos de inactividad**.
- Cookie HttpOnly, Secure y SameSite=Lax; en la base solo se guarda el hash del identificador.
- **Token CSRF** en `X-CSRF-Token` para toda solicitud que modifica datos.

**Autorización**
- Cada usuario solo accede a su colección: un recurso ajeno responde 404, para no revelar que existe (RNF-19).
- En el Asistente, `resumen_coleccion` no recibe el id de usuario: lo toma de la sesión.

**Validación**
- En el servidor siempre, con Marshmallow (tipo, largo, formato y rango, RNF-15), aunque el frontend también valide.
- Consultas parametrizadas por el ORM, nunca SQL concatenado.
- Chat: de 1 a 500 caracteres, sin `<>{}`, y como máximo 10 turnos de historial.

**Salida segura**
- React escapa el texto y la respuesta del Asistente se muestra como texto plano, sin HTML (evita XSS).
- Los errores tienen un formato uniforme `{"error": {codigo, mensaje, campos}}`.
- El cliente nunca ve trazas.

**Manejo de errores en el frontend** (RF-09, E1 a E4)
- Sin resultados → estado vacío con sugerencia.
- Sin historial → mensaje en lugar de una gráfica vacía.
- Precio con más de 24 h → aviso de antigüedad.
- API caída → "No pudimos conectar con el servidor" con Reintentar, y tiempo máximo de 15 s (45 s en el chat).

**Bitácoras**
- Una línea JSON por evento.
- Nunca contraseñas, hashes, cookies ni tokens; correos enmascarados (`j***@gmail.com`).
- Retención de 30 días (RNF-09).

**Secretos**
- `DATABASE_URL` y `GEMINI_API_KEY` se configuran como variables de entorno o secretos de GitHub, nunca en el repositorio (`.env` está en `.gitignore`; las plantillas son `.env.example`).

*Evidencia:* DAS §8; `backend/app/servicios/autenticacion.py`; `backend/app/esquemas.py`; `backend/app/errores.py`; pruebas `test_api.py` y `test_asistente.py`.

## 9. Resultados de las pruebas

| Tipo | Herramienta | Resultado | Evidencia |
|---|---|---|---|
| Unitarias e integración backend | pytest + PostgreSQL de pruebas | **195 passed** (agente, API, ETL, cliente HTTP, fuente, esquema, configuración, semilla, Asistente) | `pruebas/evidencias_etapa3/pytest.txt` |
| Evaluación del agente (PF-AG) | `pruebas/agente/evaluar.py` contra Gemini real | **12/12** casos, 3/3 controles | `pruebas/agente/resultados/` |
| Accesibilidad (PA-01) | axe-core 4.10, WCAG 2.2 AA | **15 pantallas, 0 violaciones** | `pruebas/accesibilidad/resultados/axe.txt` |
| Teclado (PA-02, PA-03) | Selenium + Firefox | **18/18** y **20/20** (Asistente) | `teclado_despues.txt`, `asistente_teclado.txt` |
| Reflujo (RNF-11) | 9 pantallas × 8 anchos | **72/72** sin desplazamiento horizontal | `reflujo.txt` |
| Contraste | Fórmula WCAG | **29/29** (mínimo 4,83:1 en texto) | `contraste.txt` |
| Fallos de la API (E4) | API detenida | Mensaje y recuperación correctos | `fallos_api.txt` |
| Sistema desde cero | Clon limpio + `docker compose up --build` | Arriba en 61 s; ETL exitoso; evaluación 12/12 | Informe de evidencias §Reproducibilidad |

**Defectos encontrados y corregidos (hay que contarlos: demuestran que las pruebas sirvieron)**

*Etapa 2:*
- El menú móvil y los filtros no cerraban con Escape.
- El diálogo ponía el foco inicial en la acción destructiva.
- El detalle con la API caída decía "carta no encontrada".
- La aplicación esperaba indefinidamente si la API no respondía.
- Los estados deshabilitados tenían contraste ilegible.

*Etapa 3:*
- **CRLF en `iniciar_api.sh`:** en clones de Windows la API no arrancaba. Se corrigió con `.gitattributes`.
- **Violación `listitem` de axe:** `role=log` estaba sobre la `<ol>`.
- **Tarjetas del Asistente en móvil:** el precio se partía en dos líneas.
- **Modelos de Gemini:** uno retirado y otro saturado; se eligió Flash-Lite y se agregó el reintento.
- **Pruebas inestables:** la espera de 3 s ante un 502 de nginx y el caso 12 cuando el ETL cambiaba precios.

**Lo que no se probó:**
- **Rendimiento** (PR-01 a PR-05): especificado, sin ejecutar.
- **NVDA manual:** protocolo escrito, ejecución del equipo.
- **Navegadores distintos de Firefox** (RNF-13).

## 10. Limitaciones actuales y posibles mejoras

| Limitación | Mejora propuesta |
|---|---|
| Solo 5 expansiones (986 cartas). El catálogo completo (unas 20 000) tardaría unas 2 h por ejecución con TCGdex (una solicitud por carta). | Ejecuciones escalonadas por expansión, o una fuente con descarga masiva gracias al adaptador (RNF-16). |
| El historial real empieza cuando el ETL empezó a capturar; la demo usa historial sintético marcado. | Basta con que el ETL corra a diario; importar historial de otra fuente si aparece una con licencia. |
| Un solo mercado (TCGplayer, USD), sin condición física ni idioma. | Fuente adicional por adaptador; columnas de condición e idioma en la restricción única. |
| Asistente: cuota gratuita limitada, sin SLA, y Google puede usar los datos del nivel gratuito. | Nivel de pago (solo cambia la clave) o modelo local si hay GPU; el modelo es configurable. |
| El límite del Asistente es por proceso (con 3 procesos, hasta 3 veces el valor). | Moverlo a la base o a Redis si se escala (documentado con `shortcut:` en el código). |
| No hay despliegue público; la entrega se demuestra con Docker Compose. | Neon + un PaaS con HTTPS (ADR-008), secretos en GitHub Actions. |
| Rendimiento sin medir. | Ejecutar PR-01 a PR-05 con k6 o Locust en el ambiente de pruebas. |
| NVDA pendiente de ejecución manual. | Ejecutar el protocolo de `pruebas/accesibilidad/README.md`. |
| Sin recuperación de contraseña ni colecciones públicas (fuera de alcance). | Recuperación por correo con token de un solo uso. |
| El Asistente no puede quitar ni cambiar cantidades (decisión de seguridad). | Más acciones propuestas con la misma confirmación humana. |

---

## Preguntas "trampa" probables

- **"¿El agente de la Etapa 2 no era ya un agente?"** El Analista de Tendencias es un agente de software determinista: tiene objetivo, entradas, reglas y salidas, pero no IA. El enunciado de la Etapa 3 pide un agente de IA integrado, así que agregamos el Asistente, que **usa** al Analista como herramienta. Los dos conviven y se complementan: la IA aporta lenguaje y orquestación, y el Analista, cifras verificables.
- **"¿Qué pasa si el profesor no tiene clave o no hay internet?"** Todo funciona salvo el Asistente, que responde un 503 controlado. Para la demo hay video de respaldo y resultados guardados de la evaluación.
- **"¿Quién escribió el código? ¿Usaron IA para programar?"** Sí, y está declarado en el registro de uso de IA de cada registro de cambios: herramienta, propósito, prompt y validación. Las decisiones (TCGdex, Gemini, proponer en vez de escribir) las tomó el equipo, y todo está cubierto por pruebas que cualquiera puede repetir.
- **"¿Por qué la participación de commits es desigual?"** El Informe de evidencias lo declara: parte del trabajo se integró en ramas compartidas y en commits grandes. Las minutas describen el reparto de tareas.
- **"¿Cómo sé que los 12 casos no están hechos a la medida?"** Los casos incluyen ataques (inyección, borrado, consejo de inversión, carta inexistente) y las verificaciones son automáticas, contra la base real (las cartas mostradas deben existir y la colección no debe cambiar). El script se puede volver a ejecutar en vivo.
