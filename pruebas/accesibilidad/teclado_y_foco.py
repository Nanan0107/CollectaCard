"""Pruebas de teclado y gestión del foco (PA-01): enlace de salto, menú móvil, panel de filtros y diálogo."""
import os, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait

BASE = sys.argv[1]
op = Options(); op.add_argument("-headless")
d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op)); w = WebDriverWait(d, 20)
res = []
def activo():
    return d.execute_script("""const e = document.activeElement; if (!e) return 'ninguno';
      const t = (e.getAttribute('aria-label') || e.textContent || e.value || '').trim().replace(/\\s+/g,' ').slice(0,40);
      return e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '') + ' «' + t + '»';""")
def tecla(*k): ActionChains(d).send_keys(*k).perform(); time.sleep(0.4)
def anotar(prueba, ok, detalle): res.append((prueba, ok, detalle)); print(("OK   " if ok else "FALLA"), prueba, "->", detalle)
def esperar(): time.sleep(2)
try:
    # 1. Enlace "Saltar al contenido"
    d.set_window_size(1366, 900); d.get(BASE + "/"); esperar()
    d.execute_script("document.activeElement && document.activeElement.blur(); window.focus();"); tecla(Keys.TAB)
    a = activo(); anotar("Primer Tab enfoca «Saltar al contenido»", "Saltar" in a, a)
    tecla(Keys.ENTER); a = activo(); anotar("Enter en el salto lleva el foco a <main>", a.startswith("main"), a)

    # 2. Foco visible (outline) en un control enfocado con teclado
    tecla(Keys.TAB)
    estilo = d.execute_script("const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.boxShadow].join(' | ')")
    anotar("El control enfocado tiene indicador visible", ("none" not in estilo.split(' | ')[0]) or ("none" != estilo.split(' | ')[2]), estilo)

    # 3. Menú móvil
    d.set_window_size(390, 844); d.get(BASE + "/"); esperar()
    boton = d.find_element(By.CSS_SELECTOR, ".encabezado__menu"); boton.send_keys(Keys.ENTER); time.sleep(0.5)
    abierto = bool(d.find_elements(By.ID, "menu-movil"))
    anotar("Enter en el botón abre el menú móvil", abierto, f"aria-expanded={boton.get_attribute('aria-expanded')}")
    tecla(Keys.ESCAPE)
    abierto = bool(d.find_elements(By.ID, "menu-movil"))
    anotar("Escape cierra el menú móvil", not abierto, "abierto" if abierto else "cerrado")
    anotar("Tras cerrar, el foco vuelve al botón del menú", "encabezado__menu" in activo(), activo())

    # 4. Panel de filtros (móvil)
    d.get(BASE + "/catalogo?q=charizard"); esperar()
    abrir = d.find_element(By.CSS_SELECTOR, "[aria-controls='panel-filtros']"); abrir.send_keys(Keys.ENTER); time.sleep(0.5)
    a = activo(); anotar("Al abrir filtros, el foco entra al panel", "panel-filtros" in d.execute_script("return document.activeElement.closest('#panel-filtros') ? 'panel-filtros' : ''"), a)
    tecla(Keys.ESCAPE)
    cerrado = "filtros--abierto" not in d.find_element(By.ID, "panel-filtros").get_attribute("class")
    anotar("Escape cierra el panel de filtros", cerrado, "cerrado" if cerrado else "abierto")
    anotar("Tras cerrar filtros, el foco vuelve al botón «Filtros»", activo().find("Filtros") >= 0, activo())

    # 5. Diálogo de confirmación (colección)
    d.set_window_size(1366, 900); d.get(BASE + "/login"); esperar()
    d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
    d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234" + Keys.ENTER)
    w.until(lambda x: "/login" not in x.current_url); d.get(BASE + "/coleccion")
    w.until(lambda x: [b for b in x.find_elements(By.TAG_NAME, "button") if b.text.strip().startswith("Quitar")]); time.sleep(1)
    quitar = [b for b in d.find_elements(By.TAG_NAME, "button") if b.text.strip().startswith("Quitar")][0]
    quitar.send_keys(Keys.ENTER); time.sleep(0.6)
    a = activo(); anotar("Al abrir el diálogo, el foco está dentro", "dialogo" in d.execute_script("return document.activeElement.closest('dialog') ? 'dialogo' : ''"), a)
    anotar("El foco inicial está en la opción no destructiva (Cancelar)", "Cancelar" in a, a)
    dentro = lambda: d.execute_script("return document.activeElement.closest('dialog') ? 'dialogo' : ''") == "dialogo"
    tecla(Keys.TAB); a1 = activo()
    ActionChains(d).key_down(Keys.SHIFT).send_keys(Keys.TAB).key_up(Keys.SHIFT).perform(); time.sleep(0.4); a2 = activo()
    anotar("Tab y Mayús+Tab recorren los botones del diálogo", dentro() and "Quitar" in a1 and "Cancelar" in a2, f"{a1} / {a2}")
    modal = d.execute_script("return document.querySelector('dialog').matches(':modal')")
    anotar("El diálogo es modal (el navegador deja inerte el resto de la página)", modal, ":modal" if modal else "no modal")
    tecla(Keys.ESCAPE)
    anotar("Escape cierra el diálogo y el foco vuelve a «Quitar»", "Quitar" in activo(), activo())
    n_antes = len([b for b in d.find_elements(By.TAG_NAME, "button") if b.text.strip().startswith("Quitar")])
    tecla(Keys.ENTER); time.sleep(0.4)  # el foco ya está en «Quitar»: Enter reabre el diálogo
    anotar("Enter vuelve a abrir el diálogo tras cerrarlo con Escape", d.execute_script("return document.querySelector('dialog').open"), activo())
    tecla(Keys.TAB)  # de «Cancelar» al botón de confirmar
    anotar("Tab desde «Cancelar» llega al botón de confirmar", "Quitar" in activo(), activo())
    tecla(Keys.ENTER); time.sleep(1.5)
    n_despues = len([b for b in d.find_elements(By.TAG_NAME, "button") if b.text.strip().startswith("Quitar")])
    anotar("Confirmar con el teclado quita el elemento", n_despues == n_antes - 1, f"{n_antes} -> {n_despues} elementos")
    a = activo(); anotar("Tras confirmar, el foco queda en un lugar útil (no en <body>)", not a.startswith("body"), a)
finally:
    fallas = sum(not ok for _, ok, _ in res)
    print(f"\n{len(res)} comprobaciones, {fallas} fallas")
    d.quit()
