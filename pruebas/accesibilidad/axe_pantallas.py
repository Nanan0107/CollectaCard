"""Auditoría axe-core (WCAG 2.0/2.1/2.2 A y AA) de las pantallas de CollectaCard en Firefox headless."""
import os, json, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait

BASE, AXE, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
axe_js = open(AXE, encoding="utf-8").read()
op = Options(); op.add_argument("-headless")
d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op)); d.set_window_size(1366, 900)
w = WebDriverWait(d, 20)

def esperar_estable():
    w.until(lambda x: x.execute_script("return document.readyState") == "complete")
    time.sleep(1.5)
    w.until(lambda x: not x.find_elements(By.CSS_SELECTOR, "[aria-busy='true']"))
    time.sleep(0.5)

def auditar(nombre):
    d.execute_script(axe_js)
    r = d.execute_async_script("""
      const listo = arguments[arguments.length - 1];
      axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})
         .then(r => listo({violaciones: r.violations.map(v => ({id: v.id, impacto: v.impact, ayuda: v.help,
              nodos: v.nodes.length, ejemplo: v.nodes[0].target.join(' '), detalle: (v.nodes[0].failureSummary||'').slice(0,200)})),
              aprobadas: r.passes.length}));
    """)
    resultados[nombre] = r
    print(f"{nombre}: {len(r['violaciones'])} violaciones, {r['aprobadas']} reglas aprobadas")
    for v in r["violaciones"]:
        print(f"   [{v['impacto']}] {v['id']} x{v['nodos']}: {v['ayuda']} -> {v['ejemplo']}")

resultados = {}
try:
    paginas = [("inicio", "/"), ("catalogo", "/catalogo"), ("busqueda", "/catalogo?q=charizard"),
               ("sin_resultados", "/catalogo?q=zzzzqq"), ("detalle", "/carta/base1-4"), ("login", "/login"),
               ("registro", "/registro"), ("no_encontrada", "/pagina-que-no-existe")]
    for nombre, ruta in paginas:
        d.get(BASE + ruta); esperar_estable(); auditar(nombre)
    # Detalle en vista de tabla
    d.get(BASE + "/carta/base1-4"); esperar_estable()
    d.find_element(By.XPATH, "//button[contains(., 'Ver como tabla')]").click(); time.sleep(1); auditar("detalle_tabla")
    # Registro con errores visibles
    d.get(BASE + "/registro"); esperar_estable()
    d.find_element(By.CSS_SELECTOR, ".tarjeta-formulario button[type=submit]").click(); time.sleep(1); auditar("registro_errores")
    # Colección con sesión
    d.get(BASE + "/login"); esperar_estable()
    d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
    d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234")
    d.find_element(By.CSS_SELECTOR, ".tarjeta-formulario button[type=submit]").click()
    w.until(lambda x: "/login" not in x.current_url)
    d.get(BASE + "/coleccion"); esperar_estable(); auditar("coleccion")
    # Asistente (RF-18): vacío y con una respuesta real (tarjetas de cartas y leyenda); usa una consulta a Gemini.
    d.get(BASE + "/asistente"); esperar_estable(); auditar("asistente_vacio")
    d.find_elements(By.CSS_SELECTOR, ".asistente__sugerencia")[1].click()  # tendencia de Charizard: muestra tarjeta
    WebDriverWait(d, 60).until(lambda x: x.find_elements(By.CSS_SELECTOR, ".mensaje--asistente, .asistente__error"))
    esperar_estable(); auditar("asistente_conversacion")
    # Vista móvil del catálogo y del asistente
    d.set_window_size(390, 844); d.get(BASE + "/catalogo?q=charizard"); esperar_estable(); auditar("movil_catalogo")
    d.get(BASE + "/asistente"); esperar_estable(); auditar("movil_asistente")
finally:
    json.dump(resultados, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    d.quit()
