"""Escenario E4 de RF-09: la API no responde. Fase «caida»: con la API detenida; fase «vuelta»: tras reiniciarla."""
import os, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
B, FASE, CAPTURAS = sys.argv[1], sys.argv[2], sys.argv[3]
op = Options(); op.add_argument("-headless"); d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op)); d.set_window_size(1280, 900)
texto = lambda: d.find_element(By.TAG_NAME, "main").text.replace("\n", " | ")[:230]
try:
    if FASE == "caida":
        for nombre, ruta in [("inicio", "/"), ("catalogo", "/catalogo?q=charizard"), ("detalle", "/carta/base1-4"), ("login", "/login")]:
            d.get(B + ruta)
            # nginx tarda unos segundos en dar 502 cuando el nombre "api" ya no resuelve: se espera la alerta (máx. 20 s).
            for _ in range(40):
                if d.find_elements(By.CSS_SELECTOR, "[role=alert]"): break
                time.sleep(0.5)
            if nombre == "login":
                d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
                d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234")
                d.find_element(By.CSS_SELECTOR, ".tarjeta-formulario button[type=submit]").click(); time.sleep(6)
            botones = [b.text for b in d.find_elements(By.TAG_NAME, "button") if "Reintentar" in b.text]
            alertas = [a.text.replace("\n", " ")[:90] for a in d.find_elements(By.CSS_SELECTOR, "[role=alert]")]
            print(f"{nombre:9s} alertas={alertas} | reintentar={len(botones)}")
            d.save_screenshot(f"{CAPTURAS}/caida_{nombre}.png")
    else:  # la API ya volvió: la página abierta durante la caída se recupera con «Reintentar»
        import subprocess
        d.get(B + "/carta/base1-4")
        for _ in range(40):
            if [b for b in d.find_elements(By.TAG_NAME, "button") if "Reintentar" in b.text]: break
            time.sleep(0.5)
        print("detalle con la API caída:", texto()[:110])
        subprocess.run(sys.argv[4].split() + ["start", "api"], check=True, capture_output=True)
        for _ in range(60):
            try:
                import urllib.request; urllib.request.urlopen(os.environ.get("URL_LOCAL", B) + "/salud", timeout=2); break
            except Exception: time.sleep(1)
        [b for b in d.find_elements(By.TAG_NAME, "button") if "Reintentar" in b.text][0].click(); time.sleep(3)
        print("detalle tras pulsar Reintentar:", texto()[:110])
        d.save_screenshot(f"{CAPTURAS}/recuperado_detalle.png")
finally:
    d.quit()
