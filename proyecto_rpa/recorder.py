"""
Grabador en Python usando Selenium (Mejora F).
Inyecta JS, escucha eventos y genera el workflow JSON con placeholders.
"""

import json
import threading
import time
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Yo uso localhost porque asumo que levantarás el form con python -m http.server 8080
URL_FORMULARIO = "http://localhost:8080/index.html"
POLL_INTERVAL = 0.75

def crear_driver():
    # Voy a crear el driver de Chrome para escuchar las acciones
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    driver.set_window_size(1400, 900)
    return driver

def inyectar_recorder(driver):
    # Inyecto el JavaScript que nos dio el profe pero simplificado para nuestros inputs
    js = r"""
    (() => {
        if (window.__rpaRecorderInstalled) return;
        window.__rpaRecorderInstalled = true;

        window.__rpaRecorder = { actions: [], version: "1.0" };

        function getBestSelector(el) {
            if (!el) return "";
            if (el.id) return "#" + el.id;
            if (el.name) return `[name="${el.name}"]`;
            return el.tagName.toLowerCase();
        }

        function record(action) {
            window.__rpaRecorder.actions.push(action);
        }

        document.addEventListener("click", (e) => {
            const el = e.target.closest("button, input[type='submit']");
            if (!el) return;
            record({ type: "click", selector: getBestSelector(el) });
        }, true);

        document.addEventListener("change", (e) => {
            const el = e.target;
            if (["input", "select"].includes(el.tagName.toLowerCase())) {
                record({ type: "type", selector: getBestSelector(el), value: el.value, id: el.id });
            }
        }, true);
    })();
    """
    driver.execute_script(js)

def obtener_acciones(driver):
    # Recupero las acciones almacenadas en el navegador
    return driver.execute_script(
        "return (window.__rpaRecorder && window.__rpaRecorder.actions) ? window.__rpaRecorder.actions : [];"
    )

def procesar_placeholders(actions):
    # Aquí aplico mi lógica para sustituir valores reales por placeholders
    # Mapeo los IDs del formulario con el placeholder requerido
    mapa_placeholders = {
        "nombre": "{{nombre}}",
        "precio": "{{precio}}",
        "stock": "{{stock}}",
        "categoria": "{{categoria}}"
    }
    
    procesadas = []
    for act in actions:
        if act["type"] == "type":
            # Si el elemento tiene un ID que coincide con nuestro mapa, le pongo el placeholder
            for key, placeholder in mapa_placeholders.items():
                if key in str(act.get("id", "")).lower():
                    act["value"] = placeholder
        
        # Limpio keys basura antes de guardar
        act.pop("id", None)
        procesadas.append(act)
    return procesadas

def guardar_json(actions, filepath="procedures/alta_producto_v1.workflow.json"):
    # Aseguro que la carpeta exista
    Path("procedures").mkdir(exist_ok=True)
    
    # Creo el esquema que pide el enunciado
    workflow = {
        "id": "alta_producto_v1",
        "titulo": "Alta de nuevo producto",
        "descripcion": "Registra un producto en el sistema usando nombre, precio, stock y categoria.",
        "app": "WebForm Local",
        "url": URL_FORMULARIO,
        "tags": ["producto", "alta", "inventario"],
        "param_schema": {
            "nombre": "string",
            "precio": "float",
            "stock": "int",
            "categoria": "string"
        },
        "steps": procesar_placeholders(actions)
    }

    # Guardo el JSON con mi estructura definitiva
    Path(filepath).write_text(json.dumps(workflow, ensure_ascii=False, indent=4), encoding="utf-8")
    return filepath

def esperar_enter(stop_event):
    input("\nInteractúa con el formulario y pulsa ENTER aquí para detener la grabación...\n")
    stop_event.set()

def main():
    driver = crear_driver()
    stop_event = threading.Event()
    
    try:
        driver.get(URL_FORMULARIO)
        inyectar_recorder(driver)
        print("¡Grabador activo! Rellena el formulario y dale a guardar.")
        
        t = threading.Thread(target=esperar_enter, args=(stop_event,), daemon=True)
        t.start()
        
        while not stop_event.is_set():
            time.sleep(POLL_INTERVAL)
            
        acciones = obtener_acciones(driver)
        ruta = guardar_json(acciones)
        print(f"\n¡Listo! He guardado tu workflow con placeholders en: {ruta}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    main()