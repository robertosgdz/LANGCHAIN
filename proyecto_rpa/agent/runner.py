"""
Ejecutor de Selenium a prueba de fallos y visible.
Soporta inputs de texto, clicks y listas desplegables (<select>).
"""
import sys
from pathlib import Path

# Añadimos la raíz del proyecto al path de Python 
sys.path.append(str(Path(__file__).resolve().parent.parent))

import os
import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import Select  # <-- IMPORT PARA DESPLEGABLES
from webdriver_manager.chrome import ChromeDriverManager
from shared.templating import inyectar_parametros

# Calculamos la ruta absoluta de la carpeta procedures
BASE_DIR = Path(os.getcwd())
PROCEDURES_DIR = BASE_DIR / "procedures"

def ejecutar_rpa(id_workflow: str, parametros: dict) -> str:
    print(f"\n=======================================================")
    print(f"🚀 [INICIO RPA] El LLM ha lanzado la automatización!")
    print(f"ID Workflow: {id_workflow}")
    print(f"Datos recibidos: {parametros}")
    print(f"=======================================================\n")
    
    try:
        if not PROCEDURES_DIR.exists():
            return f"Error: La carpeta {PROCEDURES_DIR} no existe."
            
        archivos_json = list(PROCEDURES_DIR.glob("*.json"))
        if not archivos_json:
            return f"Error: No hay ningún archivo JSON en la carpeta {PROCEDURES_DIR}"
            
        id_limpio = id_workflow.strip().strip("'").strip('"')
        archivo_objetivo = archivos_json[0] 
        
        for f in archivos_json:
            if id_limpio in f.name:
                archivo_objetivo = f
                break
                
        print(f"[1/4] ✅ JSON encontrado: {archivo_objetivo.name}")
        
        with open(archivo_objetivo, "r", encoding="utf-8") as f:
            wf_original = json.load(f)
            
        workflow = inyectar_parametros(wf_original, parametros)
        print("[2/4] ✅ Parámetros inyectados en el JSON.")
        
        options = Options()
        # Mantenemos la ventana maximizada para que la veas bien
        options.add_argument("--start-maximized")
        # Aseguramos que NO esté en modo oculto
        # options.add_argument("--headless")
        
        print("[3/4] 🌐 Abriendo Google Chrome...")
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        url = workflow.get("url", "http://localhost:8080/index.html")
        driver.get(url)
        time.sleep(2) # Espera inicial para que veas la página cargar
        
        print("[4/4] 🤖 Iniciando escritura en el formulario...")
        pasos = workflow.get("steps", [])
        
        for i, paso in enumerate(pasos):
            accion = paso.get("type")
            selector = paso.get("selector")
            valor = paso.get("value", "")
            
            if not selector: 
                continue
                
            print(f"   -> Paso {i+1}: {accion} en '{selector}' (Valor: {valor})")
            elemento = driver.find_element(By.CSS_SELECTOR, selector)
            
            if accion == "type":
                # Escribimos el texto normal
                elemento.clear()
                time.sleep(0.2) # Pausa antes de escribir
                elemento.send_keys(str(valor))
                
            elif accion == "click":
                # Hacemos click
                elemento.click()
                
            elif accion == "select":
                # OJO: ¡Nuevo bloque exclusivo para la acción 'select'!
                print("      [+] Acción 'select' detectada, seleccionando opción...")
                dropdown = Select(elemento)
                try:
                    # Intenta primero por value (todo en minúsculas)
                    dropdown.select_by_value(str(valor).lower())
                except:
                    try:
                        # Si falla, intenta por texto visible (Primera en mayúscula)
                        dropdown.select_by_visible_text(str(valor).capitalize())
                    except Exception as e:
                        print(f"      [!] No se pudo seleccionar '{valor}' en el desplegable: {e}")
                
            time.sleep(0.8) # Pausa a cámara lenta para que veas cómo interactúa
            
        print("\n🎉 ¡Automatización finalizada con éxito!")
        return "Automatización ejecutada correctamente. Los datos se han guardado en el formulario."
        
    except Exception as e:
        import traceback
        print(f"\n❌ [ERROR CRITICO RUNNER]: {str(e)}")
        print(traceback.format_exc())
        return f"Error ejecutando RPA: {str(e)}"
        
    finally:
        if 'driver' in locals():
            print("\n⏳ Esperando 5 segundos antes de cerrar Chrome para que veas el resultado...")
            time.sleep(5)
            driver.quit()
            print("👋 Navegador cerrado.")