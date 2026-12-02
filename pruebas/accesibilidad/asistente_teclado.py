"""Asistente (RF-18) solo con teclado y semántica para lector de pantalla (PA-01).

Recorre el flujo completo sin ratón: llegar al campo con Tab, enviar con Enter, anuncio de "consultando" (role=status),
respuesta añadida al registro (role=log, aria-live), foco de vuelta en el campo, error de validación (role=alert,
aria-invalid), Mayús+Enter, propuesta del agente confirmada con teclado y anuncio del resultado, y "Nueva conversación".
Usa 2 consultas a Gemini y agrega 1 carta a la colección demo (restaurar con scripts.crear_usuario_demo).
Uso: python pruebas/accesibilidad/asistente_teclado.py http://localhost:8080
"""
import os, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait

B = sys.argv[1]
op = Options(); op.add_argument("-headless")
d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op))
d.set_window_size(1280, 900)
w = WebDriverWait(d, 60)
res = []


def check(nombre, ok, detalle=""):
    res.append((nombre, bool(ok)))
    print(f"[{'OK' if ok else 'FALLA'}] {nombre}" + (f" — {detalle}" if detalle else ""))


def activo():
    return d.switch_to.active_element


def teclas(*k):
    ActionChains(d).send_keys(*k).perform()


def respuestas():
    return d.find_elements(By.CSS_SELECTOR, ".asistente__mensajes > li")


try:
    d.get(B + "/login"); time.sleep(2)
    d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
    d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234" + Keys.ENTER)
    w.until(lambda x: "/login" not in x.current_url)
    d.get(B + "/asistente"); time.sleep(2)
    d.execute_script("sessionStorage.clear()"); d.refresh(); time.sleep(2)

    # 1. Estructura que lee el lector de pantalla
    h1 = d.find_elements(By.TAG_NAME, "h1")
    check("Un único h1 «Asistente»", len(h1) == 1 and h1[0].text == "Asistente")
    log = d.find_element(By.CSS_SELECTOR, "[role=log]")
    check("Registro de mensajes con role=log y aria-live=polite", log.get_attribute("aria-live") == "polite")
    etiqueta = d.find_element(By.CSS_SELECTOR, "label[for=mensaje-asistente]").text
    check("Campo con etiqueta visible asociada", etiqueta == "Tu pregunta", etiqueta)
    check("Campo con ayuda asociada (aria-describedby)",
          d.find_element(By.ID, "mensaje-asistente").get_attribute("aria-describedby") == "ayuda-mensaje")

    # 2. Llegar al campo solo con Tab
    d.find_element(By.TAG_NAME, "body").click()
    for i in range(60):
        teclas(Keys.TAB)
        if activo().get_attribute("id") == "mensaje-asistente":
            break
    check("El campo se alcanza con Tab", activo().get_attribute("id") == "mensaje-asistente", f"{i + 1} pulsaciones")

    # 3. Validación: enviar vacío
    teclas(Keys.ENTER); time.sleep(0.5)
    alerta = d.find_elements(By.CSS_SELECTOR, "[role=alert]")
    check("Enviar vacío muestra role=alert", alerta and "Escribe un mensaje" in alerta[0].text)
    check("El campo queda marcado aria-invalid y conserva el foco",
          activo().get_attribute("aria-invalid") == "true" and activo().get_attribute("id") == "mensaje-asistente")

    # 4. Mayús+Enter agrega una línea sin enviar
    teclas("Hola"); ActionChains(d).key_down(Keys.SHIFT).send_keys(Keys.ENTER).key_up(Keys.SHIFT).perform(); time.sleep(0.3)
    check("Mayús+Enter agrega una línea sin enviar", "\n" in activo().get_attribute("value") and len(respuestas()) == 0)
    check("Al escribir desaparece el aviso de validación", not d.find_elements(By.CSS_SELECTOR, ".asistente__error"))
    # Borrar con teclado (clear() no avisa a React). Los modificadores se sueltan explícitamente: si Ctrl queda
    # presionado, Firefox no activa los botones con Enter.
    ActionChains(d).key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL).send_keys(Keys.BACKSPACE).perform()

    # 5. Enviar con Enter: anuncio de espera, respuesta en el registro y foco de vuelta
    teclas("¿Cómo ha variado el precio del Charizard de Base Set en 30 días?", Keys.ENTER)
    try:
        WebDriverWait(d, 5, poll_frequency=0.05).until(lambda x: x.find_elements(By.CSS_SELECTOR, ".asistente__pensando[role=status]"))
        check("Mientras espera anuncia «consultando» (role=status)", True)
    except Exception:
        check("Mientras espera anuncia «consultando» (role=status)", False, "la respuesta llegó antes de poder observarlo")
    w.until(lambda x: len(respuestas()) == 2 or (x.find_elements(By.CSS_SELECTOR, ".asistente__error")
                                                and not x.find_elements(By.CSS_SELECTOR, ".asistente__pensando")))
    check("La respuesta se agrega al registro (pregunta y respuesta)", len(respuestas()) == 2)
    check("El foco vuelve al campo tras responder", activo().get_attribute("id") == "mensaje-asistente")
    check("La respuesta incluye la leyenda informativa", "no es una recomendación" in respuestas()[-1].text.lower())
    tarjetas = respuestas()[-1].find_elements(By.CSS_SELECTOR, "a.tarjeta-carta")
    check("Las cartas mostradas son enlaces con texto", tarjetas and all(t.text.strip() for t in tarjetas),
          f"{len(tarjetas)} enlaces" if tarjetas else respuestas()[-1].text[:300])

    # 6. Propuesta del agente confirmada con teclado
    time.sleep(13)  # respeta el límite por usuario y la cuota gratuita
    teclas("Agrega a mi colección 1 Pikachu de Base Set en variante normal", Keys.ENTER)
    w.until(lambda x: len(respuestas()) == 4 or (x.find_elements(By.CSS_SELECTOR, ".asistente__error")
                                                and not x.find_elements(By.CSS_SELECTOR, ".asistente__pensando")))
    botones = d.find_elements(By.XPATH, "//button[contains(., 'Confirmar y agregar')]")
    check("El agente propone la acción con un botón con nombre accesible", len(botones) == 1)
    if botones:
        # La confirmación se hace en una sesión nueva del navegador con la misma conversación (sessionStorage).
        # Motivo: tras muchas acciones de teclado, geckodriver deja un estado de entrada que impide activar
        # botones (keydown/keyup llegan, pero no se genera click); en una sesión limpia el mismo flujo funciona.
        conversacion = d.execute_script("return Object.entries(sessionStorage).filter(([k]) => k.startsWith('cc_asistente:'))")
        d.quit()
        d = (webdriver.Remote(os.environ["SELENIUM_REMOTO"], options=op) if os.environ.get("SELENIUM_REMOTO") else webdriver.Firefox(options=op))
        d.set_window_size(1280, 900); w = WebDriverWait(d, 60)
        d.get(B + "/login"); time.sleep(2)
        d.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys("demo@collectacard.test")
        d.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys("demo1234" + Keys.ENTER)
        w.until(lambda x: "/login" not in x.current_url)
        d.get(B + "/asistente"); time.sleep(1)
        for k, v in conversacion:
            d.execute_script("sessionStorage.setItem(arguments[0], arguments[1])", k, v)
        d.refresh(); time.sleep(2)
        check("La conversación y la propuesta se restauran desde sessionStorage", len(respuestas()) == 4 and
              d.find_elements(By.XPATH, "//button[contains(., 'Confirmar y agregar')]"))
        d.find_element(By.ID, "mensaje-asistente").click()
        for _ in range(30):
            ActionChains(d).key_down(Keys.SHIFT).send_keys(Keys.TAB).key_up(Keys.SHIFT).perform()
            if "Confirmar y agregar" in activo().text:
                break
        check("El botón de confirmar se alcanza con Mayús+Tab", activo().tag_name == "button" and "Confirmar y agregar" in activo().text)
        activo().send_keys(Keys.ENTER)  # Enter sobre el botón enfocado
        w.until(lambda x: x.find_element(By.CSS_SELECTOR, ".aviso-zona[role=status]").text.strip())
        aviso = d.find_element(By.CSS_SELECTOR, ".aviso-zona").text
        check("Confirmar anuncia el resultado (role=status)", "se agregó" in aviso, aviso)
        boton = d.find_element(By.XPATH, "//button[contains(., 'Agregada')]")
        check("El botón queda deshabilitado como «Agregada»", not boton.is_enabled())

    # 7. Nueva conversación
    nueva = d.find_element(By.XPATH, "//button[contains(., 'Nueva conversación')]")
    nueva.send_keys(Keys.ENTER); time.sleep(0.5)
    check("«Nueva conversación» vacía el registro y lleva el foco al campo",
          len(respuestas()) == 0 and activo().get_attribute("id") == "mensaje-asistente")
finally:
    print(f"\n{sum(ok for _, ok in res)}/{len(res)} verificaciones correctas")
    d.quit()
