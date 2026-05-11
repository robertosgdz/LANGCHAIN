"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 1: NAVEGACIÓN BÁSICA Y SELECTORES CON SELENIUM               ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - Cómo abrir un navegador y navegar a una URL                        ║
║  - Los diferentes tipos de selectores (By.ID, By.NAME, By.CSS, etc.)  ║
║  - Cómo localizar elementos en la página                              ║
║  - Cómo leer texto de elementos                                       ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Abre formulario_practicas.html en tu navegador (doble clic)
    2. Copia la URL del navegador (será algo como file:///ruta/formulario_practicas.html)
    3. Pega esa URL en la variable URL_FORMULARIO de abajo
    4. Ejecuta: python 01_navegacion_y_selectores.py
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import platform
import time

# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════
# IMPORTANTE: Cambia esta URL por la ruta real de tu archivo HTML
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
        # ──────────────────────────────────────────────────────
        # PASO 2: Navegar a la página
        # ──────────────────────────────────────────────────────
        driver.get(URL_FORMULARIO)
        print(f"✓ Página cargada: {driver.title}")
        time.sleep(1)  # Pausa para ver la página (solo en prácticas)

        # ══════════════════════════════════════════════════════
        # SELECTORES: Las diferentes formas de localizar elementos
        # ══════════════════════════════════════════════════════

        # ── By.ID ─────────────────────────────────────────────
        # El selector más fiable. Cada ID debe ser único en la página.
        # Uso: cuando el elemento tiene un atributo id="algo"
        campo_usuario = driver.find_element(By.ID, "username")
        print(f"\n[By.ID] Campo usuario encontrado: tag={campo_usuario.tag_name}")

        # ── By.NAME ───────────────────────────────────────────
        # Busca por el atributo name="algo". Muy común en formularios.
        campo_password = driver.find_element(By.NAME, "password")
        print(f"[By.NAME] Campo password encontrado: tag={campo_password.tag_name}")

        # ── By.CSS_SELECTOR ───────────────────────────────────
        # Usa selectores CSS (como en una hoja de estilos).
        # Es potente y flexible. Ejemplos:
        #   "#id"          → por ID
        #   ".clase"       → por clase
        #   "div > h2"     → h2 hijo directo de div
        #   "input[type='email']" → por atributo
        titulo = driver.find_element(By.CSS_SELECTOR, "h1")
        print(f"[By.CSS] Título de la página: '{titulo.text}'")

        # Selector CSS más complejo: todos los badges de estado
        badges = driver.find_elements(By.CSS_SELECTOR, ".badge")
        print(f"[By.CSS] Badges encontrados: {len(badges)}")

        # ── By.XPATH ──────────────────────────────────────────
        # El más potente pero también el más complejo.
        # Permite navegar por el árbol DOM con gran precisión.
        # //tag[@atributo='valor']  → busca en todo el documento
        # .//tag                    → busca desde el elemento actual
        boton_login = driver.find_element(By.XPATH, "//button[@id='login-btn']")
        print(f"[By.XPATH] Botón login: '{boton_login.text}'")

        # XPath con texto parcial (muy útil):
        link_empleados = driver.find_element(By.XPATH, "//a[contains(text(), 'Empleados')]")
        print(f"[By.XPATH] Link encontrado: '{link_empleados.text}'")

        # ── By.TAG_NAME ───────────────────────────────────────
        # Busca por etiqueta HTML. Útil para tablas, formularios, etc.
        tablas = driver.find_elements(By.TAG_NAME, "table")
        print(f"[By.TAG] Tablas en la página: {len(tablas)}")

        # ── By.CLASS_NAME ─────────────────────────────────────
        # Busca por clase CSS. Solo acepta UNA clase (sin espacios).
        cards = driver.find_elements(By.CLASS_NAME, "card")
        print(f"[By.CLASS] Cards encontradas: {len(cards)}")

        # ── By.LINK_TEXT ──────────────────────────────────────
        # Busca enlaces (<a>) por su texto visible exacto.
        link_contacto = driver.find_element(By.LINK_TEXT, "Contacto")
        print(f"[By.LINK_TEXT] Link: '{link_contacto.text}' → href={link_contacto.get_attribute('href')}")

        # ══════════════════════════════════════════════════════
        # LEER DATOS DE LA TABLA
        # ══════════════════════════════════════════════════════
        print("\n── Datos de la tabla de empleados ──")
        filas = driver.find_elements(By.CSS_SELECTOR, "#employee-tbody tr")
        for fila in filas:
            celdas = fila.find_elements(By.TAG_NAME, "td")
            id_emp = celdas[0].text
            nombre = celdas[1].text
            depto  = celdas[2].text
            estado = celdas[5].text
            print(f"  {id_emp} | {nombre:<20} | {depto:<15} | {estado}")

        print(f"\nTotal empleados en tabla: {len(filas)}")

        # ══════════════════════════════════════════════════════
        # LEER ATRIBUTOS DE ELEMENTOS
        # ══════════════════════════════════════════════════════
        print("\n── Atributos del campo email ──")
        campo_email = driver.find_element(By.ID, "emp-email")
        print(f"  placeholder: {campo_email.get_attribute('placeholder')}")
        print(f"  type:        {campo_email.get_attribute('type')}")
        print(f"  name:        {campo_email.get_attribute('name')}")

        # ══════════════════════════════════════════════════════
        # LEER OPCIONES DE UN SELECT
        # ══════════════════════════════════════════════════════
        print("\n── Opciones del departamento ──")
        opciones = driver.find_elements(By.CSS_SELECTOR, "#emp-departamento option")
        for opt in opciones:
            valor = opt.get_attribute("value")
            texto = opt.text
            print(f"  valor='{valor}' → texto='{texto}'")

        time.sleep(2)  # Pausa para ver el resultado

    finally:
        # ──────────────────────────────────────────────────────
        # PASO FINAL: SIEMPRE cerrar el navegador
        # ──────────────────────────────────────────────────────
        # Usar try/finally garantiza que el navegador se cierra
        # incluso si hay un error durante la ejecución.
        driver.quit()
        print("\n✓ Navegador cerrado correctamente.")


if __name__ == "__main__":
    main()
