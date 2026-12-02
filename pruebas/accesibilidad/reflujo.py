"""Reflujo (WCAG 1.4.10) y anchos intermedios: ninguna página debe desplazarse horizontalmente.
320 px de ancho CSS equivale a 1280 px con zoom al 400 %; 640 px, a zoom al 200 %."""
import os, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait
B = sys.argv[1]
op = Options(); op.add_argument("-headless"); d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op)); w = WebDriverWait(d, 20)
ANCHOS = [320, 375, 480, 640, 768, 900, 1024, 1280]
RUTAS = ["/", "/catalogo", "/catalogo?q=charizard", "/carta/base1-4", "/carta/base1-4?rango=todo", "/login", "/registro", "/coleccion",
         "/asistente"]
fallas = []
try:
    d.get(B + "/login"); time.sleep(2)
    d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
    d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234" + Keys.ENTER)
    w.until(lambda x: "/login" not in x.current_url)
    # Una conversación real con tarjetas: queda en sessionStorage y /asistente la muestra en cada ancho.
    d.get(B + "/asistente"); time.sleep(2)
    d.find_elements(By.CSS_SELECTOR, ".asistente__sugerencia")[1].click()  # tendencia de Charizard: muestra tarjeta
    WebDriverWait(d, 60).until(lambda x: x.find_elements(By.CSS_SELECTOR, ".mensaje--asistente, .asistente__error"))
    for ancho in ANCHOS:
        d.set_window_size(ancho, 900)
        real = d.execute_script("return window.innerWidth")
        if real != ancho:  # ajustar por el borde de la ventana
            d.set_window_size(ancho + (ancho - real), 900)
        fila = []
        for ruta in RUTAS:
            d.get(B + ruta); time.sleep(1.6)
            r = d.execute_script("""const de = document.documentElement;
              const sobra = de.scrollWidth - de.clientWidth;
              const anchos = [...document.querySelectorAll('body *')].filter(e => { const b = e.getBoundingClientRect();
                 return b.width > 0 && b.right > de.clientWidth + 1 && getComputedStyle(e).position !== 'fixed'
                   && !e.closest('[class*=trama]') && !e.closest('.tabla-desplazable, .grafica, .recharts-wrapper'); })
                .slice(0, 3).map(e => (e.className && typeof e.className === 'string' ? e.className.split(' ')[0] : e.tagName));
              return {ancho: de.clientWidth, sobra, culpables: anchos};""")
            ok = r["sobra"] <= 1
            fila.append("ok" if ok else f"+{r['sobra']}px")
            if not ok: fallas.append((ancho, ruta, r))
        print(f"{ancho:5d}px  " + "  ".join(f"{ruta.split('?')[0][:10]:10s}:{e:7s}" for ruta, e in zip(RUTAS, fila)))
finally:
    print(f"\n{len(ANCHOS) * len(RUTAS)} combinaciones, {len(fallas)} con desplazamiento horizontal")
    for a, ruta, r in fallas: print("  ", a, ruta, r)
    d.quit()
