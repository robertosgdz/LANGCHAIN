"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 2: INTERACCIÓN CON FORMULARIOS                               ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - Escribir texto en campos (send_keys)                               ║
║  - Hacer clic en botones y enlaces                                    ║
║  - Seleccionar opciones en dropdowns (Select)                         ║
║  - Marcar checkboxes y radio buttons                                  ║
║  - Limpiar campos y enviar formularios                                ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Cambia URL_FORMULARIO por la ruta de tu formulario_practicas.html
    2. Ejecuta: python 02_interaccion_formularios.py
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select
from webdriver_manager.chrome import ChromeDriverManager
import platform
import time

# ═══════════════════════════════════════════════════════════════
URL_FORMULARIO = "file:///Users/maxi/Downloads/files/formulario_practicas.html"


def main():
    # ──────────────────────────────────────────────────────────
    # PASO 1: Crear el driver (abrir el navegador)
    # ──────────────────────────────────────────────────────────
    # webdriver-manager descarga automáticamente el driver correcto
    # para tu versión de Chrome. Sin esto, tendrías que descargarlo
    # manualmente y mantenerlo actualizado.
    # En mi caso, utilizo platform para comprobar si es Mac y utilizar Safari
    if platform.system() == "Darwin":  # macOS
        driver = webdriver.Safari()
    else:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
    try:
        driver.get(URL_FORMULARIO)
        time.sleep(1)

        # ══════════════════════════════════════════════════════
        # 1. LOGIN: Escribir en campos de texto y hacer clic
        # ══════════════════════════════════════════════════════
        print("── 1. Haciendo login ──")

        # Localizar el campo y escribir texto
        campo_user = driver.find_element(By.ID, "username")
        campo_user.clear()              # Limpiar el campo primero (buena práctica)
        campo_user.send_keys("admin")   # Escribir texto

        campo_pass = driver.find_element(By.ID, "password")
        campo_pass.clear()
        campo_pass.send_keys("admin123")

        # Marcar el checkbox "Recordar sesión"
        checkbox = driver.find_element(By.ID, "remember-me")
        if not checkbox.is_selected():   # Solo marcar si no está ya marcado
            checkbox.click()
        print(f"  Checkbox 'Recordar' marcado: {checkbox.is_selected()}")

        # Hacer clic en el botón de login
        driver.find_element(By.ID, "login-btn").click()
        time.sleep(1)

        # Verificar el resultado del login
        # El formulario HTML muestra un mensaje con id "login-success" si va bien
        try:
            msg = driver.find_element(By.ID, "login-success")
            print(f"  ✓ Login exitoso: {msg.text}")
        except Exception:
            print("  ✗ Login fallido")

        # ══════════════════════════════════════════════════════
        # 2. FORMULARIO DE EMPLEADO: Campos variados
        # ══════════════════════════════════════════════════════
        print("\n── 2. Rellenando alta de empleado ──")

        # Campo de texto normal
        driver.find_element(By.ID, "emp-nombre").send_keys("Pedro Navarro Ruiz")

        # Campo de email
        driver.find_element(By.ID, "emp-email").send_keys("pedro@empresa.com")

        # ── SELECT (dropdown) ─────────────────────────────────
        # Para interactuar con <select>, usamos la clase Select de Selenium.
        # Tiene 3 formas de seleccionar:
        #   select_by_value("valor")          → por el atributo value
        #   select_by_visible_text("Texto")   → por el texto que se ve
        #   select_by_index(2)                → por posición (empieza en 0)
        select_depto = Select(driver.find_element(By.ID, "emp-departamento"))
        select_depto.select_by_value("ingenieria")  # Seleccionar por valor
        print(f"  Departamento seleccionado: {select_depto.first_selected_option.text}")

        # Campo numérico
        campo_salario = driver.find_element(By.ID, "emp-salario")
        campo_salario.send_keys("42000")

        # Campo de fecha
        # Las fechas se envían en formato YYYY-MM-DD con send_keys
        campo_fecha = driver.find_element(By.ID, "emp-fecha")
        campo_fecha.send_keys("2025-03-15")

        # ── RADIO BUTTONS ─────────────────────────────────────
        # Los radio buttons se seleccionan haciendo clic.
        # Primero buscamos el radio con el valor deseado.
        radio_temporal = driver.find_element(
            By.CSS_SELECTOR, "input[name='contrato'][value='temporal']"
        )
        radio_temporal.click()
        print(f"  Contrato temporal seleccionado: {radio_temporal.is_selected()}")

        # ── CHECKBOXES (múltiples) ────────────────────────────
        # Marcamos varias habilidades
        habilidades_deseadas = ["python", "sql", "rpa"]
        for hab in habilidades_deseadas:
            cb = driver.find_element(
                By.CSS_SELECTOR, f"input[name='skills'][value='{hab}']"
            )
            if not cb.is_selected():
                cb.click()
            print(f"  Habilidad '{hab}' marcada: {cb.is_selected()}")

        time.sleep(1)

        # Enviar el formulario haciendo clic en el botón
        driver.find_element(By.ID, "submit-employee").click()
        time.sleep(1)

        # Verificar resultado
        msg = driver.find_element(By.ID, "status-message")
        print(f"  Resultado: {msg.text}")

        # ══════════════════════════════════════════════════════
        # 3. FORMULARIO DE CONTACTO: Textarea y más
        # ══════════════════════════════════════════════════════
        print("\n── 3. Rellenando formulario de contacto ──")

        driver.find_element(By.ID, "contact-nombre").send_keys("Alumno de RPA")
        driver.find_element(By.ID, "contact-email").send_keys("alumno@email.com")

        # Select de asunto
        Select(driver.find_element(By.ID, "contact-asunto")).select_by_visible_text(
            "Soporte técnico"
        )

        # Textarea: se usa send_keys normal
        # Para escribir varias líneas, usamos \n
        textarea = driver.find_element(By.ID, "contact-mensaje")
        textarea.send_keys("Hola, esto es un mensaje de prueba.\n")
        textarea.send_keys("Estoy aprendiendo RPA con Selenium.\n")
        textarea.send_keys("¡Funciona genial!")

        # Radio button de prioridad
        driver.find_element(
            By.CSS_SELECTOR, "input[name='prioridad'][value='alta']"
        ).click()

        driver.find_element(By.ID, "send-contact").click()
        time.sleep(1)

        # ══════════════════════════════════════════════════════
        # 4. BARRA DE BÚSQUEDA: Teclas especiales
        # ══════════════════════════════════════════════════════
        print("\n── 4. Usando la barra de búsqueda ──")

        buscador = driver.find_element(By.ID, "search-input")
        buscador.send_keys("Ingeniería")

        # Hacer clic en buscar
        driver.find_element(By.ID, "search-btn").click()
        time.sleep(1)

        # Leer el resultado de la búsqueda
        resultado = driver.find_element(By.ID, "search-results")
        print(f"  Resultado: {resultado.text}")

        # ── Keys especiales ───────────────────────────────────
        # Selenium permite enviar teclas especiales:
        #   Keys.RETURN  → Enter
        #   Keys.TAB     → Tabulador
        #   Keys.ESCAPE  → Escape
        #   Keys.CONTROL → Control (para atajos como Ctrl+A)
        #   Keys.BACK_SPACE → Borrar

        # Ejemplo: seleccionar todo el texto y borrarlo
        buscador.send_keys(Keys.CONTROL + "a")  # Seleccionar todo
        buscador.send_keys(Keys.BACK_SPACE)      # Borrar

        # Ejemplo: buscar con Enter en vez de clic
        buscador.send_keys("Marketing")
        buscador.send_keys(Keys.RETURN)  # Simula pulsar Enter
        time.sleep(1)

        print("\n✓ Todos los formularios rellenados correctamente.")
        time.sleep(3)

    finally:
        driver.quit()
        print("✓ Navegador cerrado.")


if __name__ == "__main__":
    main()
