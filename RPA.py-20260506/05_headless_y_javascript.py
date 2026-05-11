"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 5: MODO HEADLESS, JAVASCRIPT Y TÉCNICAS AVANZADAS           ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - Modo headless (sin ventana visible)                                ║
║  - Ejecutar JavaScript desde Python                                   ║
║  - Scroll, cambiar estilos, extraer datos con JS                     ║
║  - Navegar entre pestañas                                             ║
║  - Configurar opciones del navegador                                  ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Cambia URL_FORMULARIO por la ruta de tu formulario_practicas.html
    2. Ejecuta: python 05_headless_y_javascript.py
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import platform
import json

# ═══════════════════════════════════════════════════════════════
URL_FORMULARIO = "file:///Users/maxi/Downloads/files/formulario_practicas.html"


def main():
    # ══════════════════════════════════════════════════════════
    # OPCIONES DEL NAVEGADOR
    # ══════════════════════════════════════════════════════════
    # Las Options permiten configurar cómo se lanza Chrome.
    # Cada opción resuelve un problema específico.
    options = Options()

    # ── MODO HEADLESS ─────────────────────────────────────────
    # Headless = el navegador funciona PERO no muestra ventana.
    # Esencial para:
    #   - Servidores sin escritorio (Linux/CI/CD)
    #   - Ejecución en segundo plano
    #   - Mayor velocidad (no renderiza la interfaz gráfica)
    #
    # DESCOMENTA la siguiente línea para activar headless:
    # options.add_argument("--headless")

    # Otras opciones útiles:
    options.add_argument("--no-sandbox")             # Necesario en Linux/Docker
    options.add_argument("--disable-dev-shm-usage")  # Evita errores de memoria
    options.add_argument("--window-size=1920,1080")  # Tamaño de ventana fijo
    # options.add_argument("--disable-gpu")          # Si headless da problemas
    # options.add_argument("--incognito")            # Modo incógnito

    # ── User-Agent personalizado ──────────────────────────────
    # Algunos sitios bloquean requests con user-agent de Selenium.
    # Puedes cambiarlo para parecer un navegador normal.
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    if platform.system() == "Darwin":  # macOS
        driver = webdriver.Safari()
    else:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
    wait = WebDriverWait(driver, 10)

    try:
        driver.get(URL_FORMULARIO)
        time.sleep(1)

        # ══════════════════════════════════════════════════════
        # EJECUTAR JAVASCRIPT
        # ══════════════════════════════════════════════════════
        # execute_script() permite ejecutar cualquier código JS
        # en el contexto de la página. Es MUY potente.
        print("── Ejecutar JavaScript ──\n")

        # ── Obtener datos con JS ──────────────────────────────
        # A veces es más fácil/rápido extraer datos con JS
        # que con find_element. Especialmente datos complejos.
        titulo = driver.execute_script("return document.title;")
        print(f"Título (via JS): {titulo}")

        # Contar elementos con JS (más rápido que find_elements)
        num_filas = driver.execute_script(
            "return document.querySelectorAll('#employee-tbody tr').length;"
        )
        print(f"Filas en tabla (via JS): {num_filas}")

        # Extraer toda la tabla como JSON con JavaScript
        # (mucho más eficiente que iterar fila por fila con Selenium)
        datos_tabla = driver.execute_script("""
            const filas = document.querySelectorAll('#employee-tbody tr');
            const datos = [];
            filas.forEach(fila => {
                const celdas = fila.querySelectorAll('td');
                datos.push({
                    id: celdas[0].textContent,
                    nombre: celdas[1].textContent,
                    departamento: celdas[2].textContent,
                    email: celdas[3].textContent,
                    salario: celdas[4].textContent,
                    estado: celdas[5].textContent.trim()
                });
            });
            return datos;
        """)
        print(f"\nDatos extraídos via JS ({len(datos_tabla)} registros):")
        for d in datos_tabla[:3]:
            print(f"  {d['id']} - {d['nombre']} - {d['estado']}")
        print("  ...")

        # ── Scroll ────────────────────────────────────────────
        # Útil cuando hay contenido que se carga al hacer scroll
        # (lazy loading, infinite scroll, etc.)
        print("\n── Scroll ──")

        # Scroll hasta el final de la página
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.5)
        print("  Scroll al final de la página ✓")

        # Scroll hasta un elemento específico
        tabla = driver.find_element(By.ID, "employee-table")
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth'});", tabla)
        time.sleep(0.5)
        print("  Scroll hasta la tabla ✓")

        # Scroll al inicio
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.5)
        print("  Scroll al inicio ✓")

        # ── Modificar la página con JS ────────────────────────
        # Podemos cambiar estilos, añadir/quitar elementos, etc.
        # Útil para depuración y para interactuar con elementos
        # que Selenium no puede alcanzar directamente.
        print("\n── Modificar la página con JS ──")

        # Resaltar un elemento (útil para depuración)
        driver.execute_script("""
            const tabla = document.getElementById('employee-table');
            tabla.style.border = '3px solid #6c5ce7';
            tabla.style.boxShadow = '0 0 20px rgba(108, 92, 231, 0.3)';
        """)
        print("  Tabla resaltada con borde violeta ✓")
        time.sleep(1)

        # Cambiar el texto de un elemento
        driver.execute_script("""
            document.querySelector('h1').textContent = '✓ Modificado por RPA';
        """)
        nuevo_titulo = driver.find_element(By.CSS_SELECTOR, "h1").text
        print(f"  Título cambiado a: '{nuevo_titulo}' ✓")

        # ── Hacer clic en elementos ocultos o difíciles ──────
        # A veces Selenium no puede hacer clic en un elemento
        # (está tapado, es invisible, tiene overlay...).
        # JavaScript puede hacer clic directamente sin restricciones.
        driver.execute_script("""
            document.getElementById('login-btn').click();
        """)
        print("  Clic via JS en botón de login ✓")

        # ══════════════════════════════════════════════════════
        # MÚLTIPLES PESTAÑAS
        # ══════════════════════════════════════════════════════
        print("\n── Múltiples pestañas ──")

        # Abrir nueva pestaña con JavaScript
        driver.execute_script("window.open('about:blank', '_blank');")
        print(f"  Pestañas abiertas: {len(driver.window_handles)}")

        # Cambiar a la nueva pestaña
        driver.switch_to.window(driver.window_handles[1])
        driver.get(URL_FORMULARIO)  # Cargar la misma página en nueva pestaña
        print(f"  Pestaña activa: {driver.title}")

        # Volver a la primera pestaña
        driver.switch_to.window(driver.window_handles[0])
        print(f"  Volviendo a pestaña original")

        # Cerrar la segunda pestaña
        driver.switch_to.window(driver.window_handles[1])
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
        print(f"  Segunda pestaña cerrada. Pestañas: {len(driver.window_handles)}")

        # ══════════════════════════════════════════════════════
        # INFORMACIÓN DEL NAVEGADOR
        # ══════════════════════════════════════════════════════
        print("\n── Info del navegador ──")
        print(f"  URL actual:  {driver.current_url}")
        print(f"  Título:      {driver.title}")

        # Tamaño de la ventana
        size = driver.get_window_size()
        print(f"  Ventana:     {size['width']}x{size['height']}")

        # Cookies (importante para sesiones)
        cookies = driver.get_cookies()
        print(f"  Cookies:     {len(cookies)}")

        # ── Captura en modo headless ──────────────────────────
        # En headless, las capturas son la ÚNICA forma de ver
        # qué está pasando. Siempre hazlas en puntos críticos.
        driver.save_screenshot("captura_headless.png")
        print(f"\n  ✓ Captura guardada: captura_headless.png")

        time.sleep(2)

    finally:
        driver.quit()
        print("\n✓ Navegador cerrado.")


if __name__ == "__main__":
    main()
