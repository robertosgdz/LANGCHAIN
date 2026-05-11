"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 6: PATRÓN RPA COMPLETO - CHAIN + ERRORES + LOGGING          ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - El patrón Chain (cadena de pasos) para estructurar un RPA          ║
║  - Sistema de logging profesional                                     ║
║  - Reintentos automáticos (retry)                                     ║
║  - Manejo de errores robusto                                          ║
║  - Capturas de pantalla en puntos críticos                            ║
║  - Un RPA completo: login → buscar → extraer → exportar              ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Cambia URL_FORMULARIO por la ruta de tu formulario_practicas.html
    2. Ejecuta: python 06_rpa_completo_con_chain.py
    3. Revisa el archivo rpa_ejecucion.log para ver los logs
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager
import logging
import csv
import time
import platform
import os
from datetime import datetime

# ═══════════════════════════════════════════════════════════════
URL_FORMULARIO = "file:///Users/maxi/Downloads/files/formulario_practicas.html"


# ══════════════════════════════════════════════════════════════
# LOGGING: Sistema de registro 
# ══════════════════════════════════════════════════════════════
# El logging es ESENCIAL en un RPA real. Sin logs, cuando algo
# falla a las 3AM un domingo, no sabes qué pasó.
#
# Niveles de log (de menor a mayor severidad):
#   DEBUG    → Detalle fino (para desarrollo)
#   INFO     → Flujo normal (paso ejecutado, dato extraído)
#   WARNING  → Algo raro pero no fatal (reintento, dato vacío)
#   ERROR    → Algo falló pero el RPA puede continuar
#   CRITICAL → Error fatal, el RPA debe parar
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("rpa_ejecucion.log", encoding="utf-8"),  # A archivo
        logging.StreamHandler(),                                      # A consola
    ],
)
logger = logging.getLogger("RPAPortal")


# ══════════════════════════════════════════════════════════════
# CLASE RPAChain: Cadena de pasos con gestión de errores
# ══════════════════════════════════════════════════════════════
class RPAChain:
    """
    Ejecuta una secuencia de pasos (funciones) en orden.
    Cada paso recibe un diccionario 'ctx' (contexto) donde
    puede guardar datos para que los pasos siguientes los usen.

    Si un paso falla:
      - Se hace captura de pantalla (si hay driver disponible)
      - Se registra el error en el log
      - Se detiene la cadena (o se puede configurar para continuar)
    """

    def __init__(self, nombre="RPA"):
        self.nombre = nombre
        self.steps = []
        self.context = {}  # Datos compartidos entre pasos

    def add_step(self, nombre, func):
        """Añade un paso a la cadena. Devuelve self para encadenar."""
        self.steps.append((nombre, func))
        return self

    def run(self):
        """Ejecuta todos los pasos en orden."""
        logger.info(f"{'='*50}")
        logger.info(f"INICIO: {self.nombre}")
        logger.info(f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Pasos programados: {len(self.steps)}")
        logger.info(f"{'='*50}")

        pasos_ok = 0
        for i, (nombre, func) in enumerate(self.steps, 1):
            logger.info(f"[{i}/{len(self.steps)}] Ejecutando: {nombre}")
            try:
                func(self.context)
                pasos_ok += 1
                logger.info(f"[{i}/{len(self.steps)}] ✓ OK: {nombre}")
            except Exception as e:
                logger.error(f"[{i}/{len(self.steps)}] ✗ ERROR en {nombre}: {type(e).__name__}: {e}")
                # Captura de pantalla si hay driver
                if "driver" in self.context:
                    captura = f"error_paso_{i}_{nombre.replace(' ', '_')}.png"
                    self.context["driver"].save_screenshot(captura)
                    logger.error(f"  Captura guardada: {captura}")
                raise  # Re-lanzar para detener la cadena

        logger.info(f"{'='*50}")
        logger.info(f"FIN: {self.nombre} ({pasos_ok}/{len(self.steps)} pasos OK)")
        logger.info(f"{'='*50}")


# ══════════════════════════════════════════════════════════════
# FUNCIÓN DE REINTENTOS
# ══════════════════════════════════════════════════════════════
def con_reintentos(func, max_intentos=3, espera=2, nombre="acción"):
    """
    Ejecuta una función y, si falla, reintenta hasta max_intentos veces.

    Útil para acciones que pueden fallar por timing (red lenta,
    elemento que tarda en cargar, etc.) pero que suelen funcionar
    al segundo o tercer intento.
    """
    for intento in range(1, max_intentos + 1):
        try:
            return func()
        except (TimeoutException, StaleElementReferenceException, NoSuchElementException) as e:
            if intento < max_intentos:
                logger.warning(
                    f"  Reintento {intento}/{max_intentos} en '{nombre}': {type(e).__name__}"
                )
                time.sleep(espera)
            else:
                logger.error(f"  Agotados {max_intentos} intentos en '{nombre}'")
                raise


# ══════════════════════════════════════════════════════════════
# PASOS DEL RPA (cada función es un paso independiente)
# ══════════════════════════════════════════════════════════════

def paso_abrir_navegador(ctx):
    """Configura y abre el navegador."""
    if platform.system() == "Darwin":  # macOS → Safari
        ctx["driver"] = webdriver.Safari()
        ctx["driver"].set_window_size(1920, 1080)
    else:
        options = Options()
        # options.add_argument("--headless")  # Descomenta para producción
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")

        service = Service(ChromeDriverManager().install())
        ctx["driver"] = webdriver.Chrome(service=service, options=options)

    ctx["wait"] = WebDriverWait(ctx["driver"], 10)
    logger.info(f"  Navegador abierto ({ctx['driver'].capabilities.get('browserName', 'Safari/Chrome')})")

def paso_navegar_al_portal(ctx):
    """Navega al portal y verifica que cargó."""
    driver = ctx["driver"]
    wait = ctx["wait"]

    driver.get(URL_FORMULARIO)

    # Verificar que la página cargó correctamente
    wait.until(EC.presence_of_element_located((By.ID, "login-form")))
    logger.info(f"  Página cargada: {driver.title}")
    driver.save_screenshot("evidencia_01_pagina_cargada.png")


def paso_hacer_login(ctx):
    """Realiza login con credenciales."""
    driver = ctx["driver"]
    wait = ctx["wait"]

    # ── Credenciales ──────────────────────────────────────────
    # EN PRODUCCIÓN: NUNCA poner credenciales en el código.
    # Usar variables de entorno:
    #   usuario = os.getenv("RPA_USUARIO", "admin")
    #   password = os.getenv("RPA_PASSWORD", "admin123")
    usuario = os.getenv("RPA_USUARIO", "admin")
    password = os.getenv("RPA_PASSWORD", "admin123")

    # Esperar a que el campo sea interactuable
    campo_user = wait.until(EC.element_to_be_clickable((By.ID, "username")))
    campo_user.clear()
    campo_user.send_keys(usuario)

    campo_pass = driver.find_element(By.ID, "password")
    campo_pass.clear()
    campo_pass.send_keys(password)

    # Clic en login con reintentos
    def hacer_clic_login():
        boton = wait.until(EC.element_to_be_clickable((By.ID, "login-btn")))
        boton.click()
        # Verificar que el login fue exitoso
        wait.until(EC.presence_of_element_located((By.ID, "login-success")))

    con_reintentos(hacer_clic_login, nombre="login")

    msg = driver.find_element(By.ID, "login-success").text
    logger.info(f"  Login exitoso: {msg}")
    driver.save_screenshot("evidencia_02_login_ok.png")


def paso_registrar_empleado(ctx):
    """Rellena y envía el formulario de alta de empleado."""
    driver = ctx["driver"]
    wait = ctx["wait"]

    # Datos del empleado a registrar
    empleado = {
        "nombre": "Robot RPA García",
        "email": "robot.rpa@empresa.com",
        "departamento": "ingenieria",
        "salario": "55000",
        "fecha": "2025-06-01",
        "contrato": "indefinido",
        "skills": ["python", "rpa"],
    }

    # Rellenar campos
    wait.until(EC.element_to_be_clickable((By.ID, "emp-nombre"))).send_keys(
        empleado["nombre"]
    )
    driver.find_element(By.ID, "emp-email").send_keys(empleado["email"])

    Select(driver.find_element(By.ID, "emp-departamento")).select_by_value(
        empleado["departamento"]
    )

    driver.find_element(By.ID, "emp-salario").send_keys(empleado["salario"])

    campo_fecha = driver.find_element(By.ID, "emp-fecha")
    browser = driver.capabilities.get("browserName", "").lower()

    if browser == "safari":
        driver.execute_script("""
            arguments[0].value = arguments[1];
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        """, campo_fecha, empleado["fecha"])
    else:
        campo_fecha.clear()
        campo_fecha.send_keys(empleado["fecha"])

    logger.info(f"  Fecha cargada en el campo: {campo_fecha.get_attribute('value')}")

    # Radio button
    driver.find_element(
        By.CSS_SELECTOR, f"input[name='contrato'][value='{empleado['contrato']}']"
    ).click()

    # Checkboxes
    for skill in empleado["skills"]:
        cb = driver.find_element(
            By.CSS_SELECTOR, f"input[name='skills'][value='{skill}']"
        )
        if not cb.is_selected():
            cb.click()

    # Enviar
    driver.find_element(By.ID, "submit-employee").click()

    # Verificar resultado
    msg = wait.until(EC.visibility_of_element_located((By.ID, "status-message")))
    logger.info(f"  Empleado registrado: {msg.text}")

    ctx["empleado_registrado"] = empleado
    driver.save_screenshot("evidencia_03_empleado_registrado.png")


def paso_extraer_tabla(ctx):
    """Extrae todos los datos de la tabla de empleados."""
    driver = ctx["driver"]
    wait = ctx["wait"]

    # Scroll hasta la tabla
    tabla = wait.until(EC.visibility_of_element_located((By.ID, "employee-table")))
    driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth'});", tabla)
    time.sleep(0.5)

    # Extraer datos con JavaScript (más eficiente)
    datos = driver.execute_script("""
        const filas = document.querySelectorAll('#employee-tbody tr');
        return Array.from(filas).map(fila => {
            const celdas = fila.querySelectorAll('td');
            return {
                id: celdas[0].textContent,
                nombre: celdas[1].textContent,
                departamento: celdas[2].textContent,
                email: celdas[3].textContent,
                salario: celdas[4].textContent,
                estado: celdas[5].textContent.trim()
            };
        });
    """)

    ctx["datos_empleados"] = datos
    logger.info(f"  Extraídos {len(datos)} empleados de la tabla")

    for d in datos:
        logger.debug(f"    {d['id']} | {d['nombre']} | {d['estado']}")

    driver.save_screenshot("evidencia_04_tabla_extraida.png")


def paso_exportar_resultados(ctx):
    """Exporta los datos extraídos a CSV."""
    datos = ctx["datos_empleados"]

    # Nombre con timestamp para no sobreescribir
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archivo = f"resultado_rpa_{timestamp}.csv"

    with open(archivo, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=datos[0].keys())
        writer.writeheader()
        writer.writerows(datos)

    ctx["archivo_exportado"] = archivo
    logger.info(f"  Exportado a: {archivo} ({len(datos)} registros)")


def paso_cerrar_navegador(ctx):
    """Cierra el navegador de forma segura."""
    if "driver" in ctx:
        ctx["driver"].quit()
        logger.info("  Navegador cerrado correctamente")


# ══════════════════════════════════════════════════════════════
# EJECUCIÓN PRINCIPAL
# ══════════════════════════════════════════════════════════════
def main():
    chain = RPAChain(nombre="Portal Empleados - Ciclo Completo")

    # Montar la cadena de pasos
    chain.add_step("Abrir navegador",       paso_abrir_navegador)
    chain.add_step("Navegar al portal",     paso_navegar_al_portal)
    chain.add_step("Hacer login",           paso_hacer_login)
    chain.add_step("Registrar empleado",    paso_registrar_empleado)
    chain.add_step("Extraer tabla",         paso_extraer_tabla)
    chain.add_step("Exportar resultados",   paso_exportar_resultados)
    chain.add_step("Cerrar navegador",      paso_cerrar_navegador)

    # Ejecutar con manejo global de errores
    try:
        chain.run()
    except Exception as e:
        logger.critical(f"El RPA falló: {e}")
        # Asegurar que el navegador se cierra aunque haya error
        paso_cerrar_navegador(chain.context)
    finally:
        logger.info("Ejecución finalizada.\n")


if __name__ == "__main__":
    main()
