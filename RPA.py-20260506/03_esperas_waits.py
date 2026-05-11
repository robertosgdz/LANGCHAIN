"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 3: ESPERAS (WAITS) - EL CONCEPTO MÁS IMPORTANTE             ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - Por qué time.sleep() es mala práctica en producción                ║
║  - Esperas implícitas (implicitly_wait)                               ║
║  - Esperas explícitas (WebDriverWait + Expected Conditions)           ║
║  - Condiciones comunes: element_to_be_clickable, visibility_of, etc.  ║
║  - Cómo manejar elementos que tardan en aparecer                     ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Cambia URL_FORMULARIO por la ruta de tu formulario_practicas.html
    2. Ejecuta: python 03_esperas_waits.py
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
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

        # ══════════════════════════════════════════════════════
        # ❌ MAL: time.sleep() - La forma incorrecta
        # ══════════════════════════════════════════════════════
        # time.sleep(5) espera SIEMPRE 5 segundos, aunque el
        # elemento aparezca en 0.5 segundos. Es lento e ineficiente.
        #
        # Problemas:
        # - Si el elemento tarda 6s → el script falla
        # - Si el elemento tarda 0.5s → pierdes 4.5s por nada
        # - En un RPA con 100 pasos, las esperas fijas se acumulan
        #
        # Solo usarlo para demos o prototipos rápidos.
        print("── ❌ MAL: time.sleep() ──")
        time.sleep(1)  # Espera fija de 1 segundo
        titulo = driver.find_element(By.CSS_SELECTOR, "h1")
        print(f"  Título: {titulo.text} (esperamos 1s aunque ya estaba listo)")

        # ══════════════════════════════════════════════════════
        # ⚠️ REGULAR: Espera implícita (implicitly_wait)
        # ══════════════════════════════════════════════════════
        # Se configura UNA VEZ y aplica a TODOS los find_element().
        # Si el elemento no se encuentra inmediatamente, reintenta
        # durante el tiempo indicado.
        #
        # Ventaja: simple de configurar.
        # Desventaja: no distingue entre tipos de espera
        # (visible, clickable, presente...) y puede enmascarar
        # problemas reales.
        print("\n── ⚠️ REGULAR: implicitly_wait ──")
        driver.implicitly_wait(10)  # Espera hasta 10s en cada find_element

        campo = driver.find_element(By.ID, "username")
        print(f"  Campo encontrado con espera implícita: {campo.get_attribute('id')}")

        # ══════════════════════════════════════════════════════
        # ✅ BIEN: Espera explícita (WebDriverWait)
        # ══════════════════════════════════════════════════════
        # La forma RECOMENDADA. Espera hasta que se cumpla una
        # condición específica, con un timeout máximo.
        #
        # Ventajas:
        # - Espera solo lo necesario (si el elemento aparece
        #   en 0.3s, continúa inmediatamente)
        # - Puedes especificar QUÉ esperar (visible, clickable, etc.)
        # - Timeout configurable por caso
        print("\n── ✅ BIEN: WebDriverWait + Expected Conditions ──")

        # Resetear espera implícita para que no interfiera
        driver.implicitly_wait(0)

        wait = WebDriverWait(driver, 10)  # Máximo 10 segundos

        # ── EC.presence_of_element_located ────────────────────
        # Espera a que el elemento EXISTA en el DOM (aunque no sea visible).
        # Útil para elementos que se cargan dinámicamente.
        elemento = wait.until(
            EC.presence_of_element_located((By.ID, "employee-table"))
        )
        print(f"  [presence] Tabla encontrada en el DOM")

        # ── EC.visibility_of_element_located ──────────────────
        # Espera a que el elemento exista Y sea VISIBLE en pantalla.
        # Más estricto que presence: el elemento debe tener
        # display != none, visibility != hidden, y tamaño > 0.
        titulo_visible = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "h1"))
        )
        print(f"  [visibility] Título visible: '{titulo_visible.text}'")

        # ── EC.element_to_be_clickable ────────────────────────
        # Espera a que el elemento sea visible Y esté habilitado
        # para hacer clic. Es la más segura para botones.
        boton = wait.until(
            EC.element_to_be_clickable((By.ID, "login-btn"))
        )
        print(f"  [clickable] Botón listo para clic: '{boton.text}'")

        # ── EC.text_to_be_present_in_element ──────────────────
        # Espera a que un elemento contenga un texto específico.
        # Muy útil para verificar mensajes de éxito/error.
        # Primero hacemos login para generar un mensaje:
        driver.find_element(By.ID, "username").send_keys("admin")
        driver.find_element(By.ID, "password").send_keys("admin123")
        driver.find_element(By.ID, "login-btn").click()

        # Ahora esperamos a que aparezca el mensaje de éxito
        wait.until(
            EC.text_to_be_present_in_element(
                (By.ID, "login-success"),
                "Sesión iniciada"
            )
        )
        print(f"  [text_present] Mensaje de login confirmado")

        # ── EC.invisibility_of_element_located ────────────────
        # Espera a que un elemento DESAPAREZCA o se oculte.
        # Útil para spinners de carga, modales que se cierran, etc.
        # (En nuestro formulario no hay spinners, pero el patrón es:)
        #
        # wait.until(
        #     EC.invisibility_of_element_located((By.ID, "spinner"))
        # )

        # ══════════════════════════════════════════════════════
        # MANEJO DE TIMEOUTS
        # ══════════════════════════════════════════════════════
        # ¿Qué pasa si el elemento NO aparece? TimeoutException.
        # SIEMPRE hay que manejarla con try/except.
        print("\n── Manejo de TimeoutException ──")

        try:
            # Intentamos buscar un elemento que NO existe
            # con un timeout corto de 2 segundos
            wait_corto = WebDriverWait(driver, 2)
            wait_corto.until(
                EC.presence_of_element_located((By.ID, "elemento-que-no-existe"))
            )
        except TimeoutException:
            print("  ✓ TimeoutException capturada correctamente")
            print("    El elemento no apareció en 2 segundos (esperado)")

        # ══════════════════════════════════════════════════════
        # PATRÓN COMPLETO: Espera + Acción + Verificación
        # ══════════════════════════════════════════════════════
        # Este es el patrón que debes usar en tus RPAs:
        print("\n── Patrón completo: Espera → Acción → Verificación ──")

        # 1. Esperar a que el buscador sea clickable
        buscador = wait.until(
            EC.element_to_be_clickable((By.ID, "search-input"))
        )
        print("  1. Buscador listo ✓")

        # 2. Realizar la acción
        buscador.clear()
        buscador.send_keys("Ingeniería")
        driver.find_element(By.ID, "search-btn").click()
        print("  2. Búsqueda ejecutada ✓")

        # 3. Esperar y verificar el resultado
        resultado = wait.until(
            EC.visibility_of_element_located((By.ID, "search-results"))
        )
        print(f"  3. Resultado visible: '{resultado.text}' ✓")

        # ══════════════════════════════════════════════════════
        # RESUMEN DE EXPECTED CONDITIONS MÁS USADAS
        # ══════════════════════════════════════════════════════
        print("\n── Resumen de Expected Conditions ──")
        print("  EC.presence_of_element_located    → Existe en el DOM")
        print("  EC.visibility_of_element_located  → Existe Y es visible")
        print("  EC.element_to_be_clickable        → Visible Y habilitado")
        print("  EC.text_to_be_present_in_element  → Contiene texto X")
        print("  EC.invisibility_of_element_located→ Ha desaparecido")
        print("  EC.alert_is_present               → Hay un alert JS")
        print("  EC.title_contains                 → El título contiene X")
        print("  EC.number_of_windows_to_be        → Hay N ventanas/pestañas")

        time.sleep(2)

    finally:
        driver.quit()
        print("\n✓ Navegador cerrado.")


if __name__ == "__main__":
    main()
