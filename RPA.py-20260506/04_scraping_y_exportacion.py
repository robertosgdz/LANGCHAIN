"""
╔══════════════════════════════════════════════════════════════════════════╗
║  EJEMPLO 4: SCRAPING DE TABLAS Y EXPORTACIÓN A CSV                    ║
║                                                                        ║
║  Conceptos que aprenderás:                                             ║
║  - Extraer datos de tablas HTML                                       ║
║  - Recorrer filas y celdas con Selenium                               ║
║  - Exportar datos a CSV y JSON                                        ║
║  - Usar Pandas para procesar los datos extraídos                      ║
║  - Capturas de pantalla como evidencia                                ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager pandas

USO:
    1. Cambia URL_FORMULARIO por la ruta de tu formulario_practicas.html
    2. Ejecuta: python 04_scraping_y_exportacion.py
    3. Se generarán: empleados.csv, empleados.json y captura_tabla.png
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import csv
import platform
import json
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
    wait = WebDriverWait(driver, 10)

    try:
        driver.get(URL_FORMULARIO)

        # ══════════════════════════════════════════════════════
        # PASO 1: EXTRAER DATOS DE LA TABLA
        # ══════════════════════════════════════════════════════
        print("── Paso 1: Extrayendo datos de la tabla ──\n")

        # Esperar a que la tabla esté visible
        wait.until(EC.visibility_of_element_located((By.ID, "employee-table")))

        # ── Extraer cabeceras ─────────────────────────────────
        # Las cabeceras están en <thead> dentro de <th>
        cabeceras_elem = driver.find_elements(
            By.CSS_SELECTOR, "#employee-table thead th"
        )
        cabeceras = [th.text for th in cabeceras_elem]
        print(f"Cabeceras: {cabeceras}")

        # ── Extraer filas ─────────────────────────────────────
        # Las filas de datos están en <tbody> dentro de <tr>
        filas = driver.find_elements(By.CSS_SELECTOR, "#employee-tbody tr")

        datos = []
        for fila in filas:
            # Cada fila tiene varias celdas <td>
            celdas = fila.find_elements(By.TAG_NAME, "td")

            # Extraemos el texto de cada celda
            registro = {
                "id":           celdas[0].text,
                "nombre":       celdas[1].text,
                "departamento": celdas[2].text,
                "email":        celdas[3].text,
                "salario":      celdas[4].text,
                "estado":       celdas[5].text,
            }
            datos.append(registro)
            print(f"  {registro['id']} | {registro['nombre']:<20} | {registro['departamento']}")

        print(f"\nTotal registros extraídos: {len(datos)}")

        # ══════════════════════════════════════════════════════
        # PASO 2: EXPORTAR A CSV (sin Pandas)
        # ══════════════════════════════════════════════════════
        # El módulo csv de Python es estándar (no necesita pip install).
        # Es la forma más directa de guardar datos tabulares.
        print("\n── Paso 2: Exportando a CSV ──")

        archivo_csv = "empleados.csv"
        with open(archivo_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=datos[0].keys())
            writer.writeheader()    # Escribe la fila de cabeceras
            writer.writerows(datos) # Escribe todas las filas de datos

        print(f"  ✓ Guardado en {archivo_csv}")

        # ══════════════════════════════════════════════════════
        # PASO 3: EXPORTAR A JSON
        # ══════════════════════════════════════════════════════
        # JSON es útil cuando los datos se van a consumir
        # desde JavaScript, APIs o herramientas de análisis.
        print("\n── Paso 3: Exportando a JSON ──")

        archivo_json = "empleados.json"
        with open(archivo_json, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
            # ensure_ascii=False → permite caracteres como ñ, tildes
            # indent=2 → formato legible (no todo en una línea)

        print(f"  ✓ Guardado en {archivo_json}")

        # ══════════════════════════════════════════════════════
        # PASO 4: PROCESAR CON PANDAS (opcional pero potente)
        # ══════════════════════════════════════════════════════
        # Pandas es la librería estándar para manipular datos
        # tabulares en Python. Es el complemento perfecto del RPA.
        print("\n── Paso 4: Análisis con Pandas ──")

        try:
            import pandas as pd

            df = pd.DataFrame(datos)
            print(f"\n  Shape del DataFrame: {df.shape} (filas, columnas)")
            print(f"\n  Empleados por departamento:")
            print(df["departamento"].value_counts().to_string())
            print(f"\n  Empleados por estado:")
            print(df["estado"].value_counts().to_string())

            # Guardar versión Excel (requiere openpyxl)
            # df.to_excel("empleados.xlsx", index=False)

        except ImportError:
            print("  ⚠ Pandas no instalado. Instala con: pip install pandas")

        # ══════════════════════════════════════════════════════
        # PASO 5: CAPTURAS DE PANTALLA (evidencia)
        # ══════════════════════════════════════════════════════
        # Las capturas son esenciales para:
        # - Documentar que el RPA funcionó correctamente
        # - Depurar errores (ver qué estaba en pantalla)
        # - Evidencia de auditoría
        print("\n── Paso 5: Capturas de pantalla ──")

        # Captura de pantalla completa
        driver.save_screenshot("captura_completa.png")
        print("  ✓ captura_completa.png guardada")

        # Captura de un elemento específico (solo la tabla)
        tabla = driver.find_element(By.ID, "employee-table")
        tabla.screenshot("captura_tabla.png")
        print("  ✓ captura_tabla.png guardada")

        # ══════════════════════════════════════════════════════
        # PASO 6: BÚSQUEDA + EXTRACCIÓN FILTRADA
        # ══════════════════════════════════════════════════════
        # Simulamos buscar "Ingeniería" y extraer solo los resultados
        print("\n── Paso 6: Búsqueda filtrada ──")

        buscador = driver.find_element(By.ID, "search-input")
        buscador.send_keys("Ingeniería")
        driver.find_element(By.ID, "search-btn").click()
        time.sleep(0.5)

        # Extraer solo las filas VISIBLES (display != none)
        filas_visibles = driver.find_elements(By.CSS_SELECTOR, "#employee-tbody tr")
        ingenieros = []
        for fila in filas_visibles:
            # Verificar si la fila está visible
            if fila.is_displayed():
                celdas = fila.find_elements(By.TAG_NAME, "td")
                ingenieros.append({
                    "nombre": celdas[1].text,
                    "email":  celdas[3].text,
                })

        print(f"  Ingenieros encontrados: {len(ingenieros)}")
        for ing in ingenieros:
            print(f"    → {ing['nombre']} ({ing['email']})")

        time.sleep(2)

    finally:
        driver.quit()
        print("\n✓ Navegador cerrado. Archivos generados:")
        print("  - empleados.csv")
        print("  - empleados.json")
        print("  - captura_completa.png")
        print("  - captura_tabla.png")


if __name__ == "__main__":
    main()
