"""
╔══════════════════════════════════════════════════════════════════════════╗
║  RECORDER DIDÁCTICO PARA RPA WEB                                      ║
║                                                                        ║
║  Qué hace:                                                             ║
║  - Abre el formulario de prácticas en un navegador                     ║
║  - Inyecta JavaScript para escuchar las acciones del usuario           ║
║  - Registra clics, escritura, cambios y envíos de formularios          ║
║  - Muestra las acciones capturadas en consola                          ║
║  - Exporta un JSON con los pasos grabados                              ║
║  - Genera una base de script Selenium a partir de la grabación         ║
║                                                                        ║
║  IMPORTANTE:                                                           ║
║  - Es un recorder EDUCATIVO, no un recorder profesional                ║
║  - Funciona muy bien para demos, formularios y webs sencillas          ║
║  - No sustituye a Playwright Codegen o Selenium IDE                    ║
╚══════════════════════════════════════════════════════════════════════════╝

REQUISITOS:
    pip install selenium webdriver-manager

USO:
    1. Cambia URL_FORMULARIO por la ruta real de tu formulario_practicas.html
    2. Ejecuta: python recorder.py
    3. Interactúa manualmente con la página en el navegador
    4. Vuelve a la terminal y pulsa ENTER para detener la grabación
    5. Se generarán:
       - acciones_grabadas.json
       - script_generado_desde_recorder.py
"""

from __future__ import annotations

import json
import platform
import threading
import time
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select
from webdriver_manager.chrome import ChromeDriverManager


URL_FORMULARIO = "file:///Users/maxi/Downloads/files/formulario_practicas.html"
POLL_INTERVAL = 0.75


def crear_driver():
    """Crea el navegador siguiendo la misma idea que tus ejemplos."""
    if platform.system() == "Darwin":
        driver = webdriver.Safari()
        driver.set_window_size(1400, 900)
    else:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
        driver.set_window_size(1400, 900)
    return driver


def inyectar_recorder(driver):
    """Inyecta JavaScript para escuchar eventos del usuario."""
    js = r"""
    (() => {
        if (window.__rpaRecorderInstalled) return;
        window.__rpaRecorderInstalled = true;

        function cssEscapeValue(value) {
            if (window.CSS && CSS.escape) return CSS.escape(value);
            return String(value).replace(/"/g, '\\"');
        }

        function getElementText(el) {
            if (!el) return "";
            const txt = (el.innerText || el.textContent || "").trim();
            return txt.replace(/\s+/g, " ").slice(0, 80);
        }

        function getCssPath(el) {
            if (!el || el.nodeType !== 1) return "";
            const path = [];
            while (el && el.nodeType === 1 && el.tagName.toLowerCase() !== "html") {
                let selector = el.tagName.toLowerCase();

                if (el.id) {
                    selector = "#" + cssEscapeValue(el.id);
                    path.unshift(selector);
                    break;
                }

                if (el.name) {
                    selector += `[name="${cssEscapeValue(el.name)}"]`;
                    path.unshift(selector);
                    break;
                }

                const parent = el.parentElement;
                if (!parent) {
                    path.unshift(selector);
                    break;
                }

                const siblings = Array.from(parent.children)
                    .filter(child => child.tagName === el.tagName);

                if (siblings.length > 1) {
                    const index = siblings.indexOf(el) + 1;
                    selector += `:nth-of-type(${index})`;
                }

                path.unshift(selector);
                el = parent;
            }
            return path.join(" > ");
        }

        function getBestSelector(el) {
            if (!el || el.nodeType !== 1) return "";
            if (el.id) return "#" + cssEscapeValue(el.id);

            const testId = el.getAttribute("data-testid");
            if (testId) return `[data-testid="${cssEscapeValue(testId)}"]`;

            const name = el.getAttribute("name");
            if (name) return `${el.tagName.toLowerCase()}[name="${cssEscapeValue(name)}"]`;

            return getCssPath(el);
        }

        function isInterestingElement(el) {
            if (!el || el.nodeType !== 1) return false;
            const tag = el.tagName.toLowerCase();
            return ["input", "textarea", "select", "button", "a", "option", "form"].includes(tag);
        }

        function dedupeLast(action) {
            const actions = window.__rpaRecorder.actions;
            const last = actions[actions.length - 1];
            if (!last) return false;

            const sameType = last.type === action.type;
            const sameSelector = last.selector === action.selector;

            if (action.type === "input" && sameType && sameSelector) {
                last.value = action.value;
                last.timestamp = action.timestamp;
                return true;
            }
            return false;
        }

        function record(action) {
            action.timestamp = new Date().toISOString();
            if (!dedupeLast(action)) {
                window.__rpaRecorder.actions.push(action);
            }
        }

        window.__rpaRecorder = {
            actions: [],
            startedAt: new Date().toISOString(),
            version: "didactico-1.0"
        };

        document.addEventListener("click", (e) => {
            const el = e.target.closest("button, a, input, label, select, textarea");
            if (!isInterestingElement(el)) return;

            record({
                type: "click",
                selector: getBestSelector(el),
                tag: el.tagName.toLowerCase(),
                inputType: el.getAttribute("type") || "",
                text: getElementText(el)
            });
        }, true);

        document.addEventListener("input", (e) => {
            const el = e.target;
            if (!el) return;
            const tag = el.tagName.toLowerCase();
            if (!["input", "textarea"].includes(tag)) return;

            record({
                type: "input",
                selector: getBestSelector(el),
                tag,
                inputType: el.getAttribute("type") || "",
                value: el.value
            });
        }, true);

        document.addEventListener("change", (e) => {
            const el = e.target;
            if (!el) return;
            const tag = el.tagName.toLowerCase();
            if (!["input", "select", "textarea"].includes(tag)) return;

            let value = "";
            const inputType = el.getAttribute("type") || "";

            if (tag === "select") {
                value = el.value;
            } else if (inputType === "checkbox" || inputType === "radio") {
                value = String(el.checked);
            } else {
                value = el.value;
            }

            record({
                type: "change",
                selector: getBestSelector(el),
                tag,
                inputType,
                value
            });
        }, true);

        document.addEventListener("submit", (e) => {
            const form = e.target;
            if (!form) return;

            record({
                type: "submit",
                selector: getBestSelector(form),
                tag: "form"
            });
        }, true);

        console.log("[Recorder] instalado correctamente");
    })();
    """
    driver.execute_script(js)


def obtener_acciones(driver):
    return driver.execute_script(
        "return (window.__rpaRecorder && window.__rpaRecorder.actions) ? window.__rpaRecorder.actions : [];"
    )


def guardar_json(actions, file_path="acciones_grabadas.json"):
    payload = {
        "grabado_en": datetime.now().isoformat(),
        "total_acciones": len(actions),
        "acciones": actions,
    }
    Path(file_path).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return file_path


def generar_linea_selenium(action):
    """Convierte una acción grabada en una línea aproximada de Selenium."""
    selector = action.get("selector", "")
    typ = action.get("type", "")
    tag = action.get("tag", "")
    input_type = action.get("inputType", "")
    value = action.get("value", "")

    if not selector:
        return None

    locator = f'driver.find_element(By.CSS_SELECTOR, {selector!r})'

    if typ == "click":
        return f"{locator}.click()"

    if typ == "input":
        if input_type in {"date", "datetime-local"}:
            return f"{locator}.send_keys({value!r})"
        return f"{locator}.clear(); {locator}.send_keys({value!r})"

    if typ == "change":
        if tag == "select":
            return f"Select({locator}).select_by_value({value!r})"
        if input_type == "checkbox":
            desired = value == "true"
            return (
                f"el = {locator}\n"
                f"if el.is_selected() != {desired}:\n"
                f"    el.click()"
            )
        if input_type == "radio":
            return f"{locator}.click()"
        return f"{locator}.send_keys({value!r})"

    if typ == "submit":
        return f"{locator}.submit()"

    return None


def generar_script(actions, file_path="script_generado_desde_recorder.py"):
    """Genera un script base de Selenium."""
    body_lines = []
    for action in actions:
        line = generar_linea_selenium(action)
        if line:
            body_lines.append("        " + line.replace("\n", "\n        "))

    if not body_lines:
        body_lines = ['        print("No se capturaron acciones útiles.")']

    header = [
        '"""',
        'Script generado automáticamente por recorder.py',
        'Base didáctica: revísalo, límpialo y añade esperas explícitas.',
        '"""',
        '',
        'import platform',
        'from selenium import webdriver',
        'from selenium.webdriver.common.by import By',
        'from selenium.webdriver.chrome.service import Service',
        'from selenium.webdriver.support.ui import Select',
        'from webdriver_manager.chrome import ChromeDriverManager',
        '',
        f'URL_FORMULARIO = {URL_FORMULARIO!r}',
        '',
        '',
        'def crear_driver():',
        '    if platform.system() == "Darwin":',
        '        driver = webdriver.Safari()',
        '    else:',
        '        service = Service(ChromeDriverManager().install())',
        '        driver = webdriver.Chrome(service=service)',
        '    driver.set_window_size(1400, 900)',
        '    return driver',
        '',
        '',
        'def main():',
        '    driver = crear_driver()',
        '    try:',
        '        driver.get(URL_FORMULARIO)',
        '',
    ]

    footer = [
        '',
        '        print("Script reproducido.")',
        '    finally:',
        '        input("Pulsa ENTER para cerrar el navegador...")',
        '        driver.quit()',
        '',
        '',
        'if __name__ == "__main__":',
        '    main()',
        '',
    ]

    script = "\n".join(header + body_lines + footer)
    Path(file_path).write_text(script, encoding="utf-8")
    return file_path


def imprimir_resumen(actions):
    print("\n" + "═" * 72)
    print("RESUMEN DE ACCIONES GRABADAS")
    print("═" * 72)
    for i, action in enumerate(actions, 1):
        typ = action.get("type", "")
        selector = action.get("selector", "")
        value = action.get("value", "")
        text = action.get("text", "")

        extra = ""
        if value not in ("", None):
            extra = f" | valor={value!r}"
        elif text not in ("", None):
            extra = f" | texto={text!r}"

        print(f"{i:02d}. {typ:<7} {selector}{extra}")
    print("═" * 72)


def esperar_enter(stop_event):
    input("\nInteractúa con la web y, cuando termines, pulsa ENTER aquí para detener la grabación...\n")
    stop_event.set()


def main():
    driver = crear_driver()
    stop_event = threading.Event()
    seen = 0

    try:
        print("Abriendo navegador...")
        driver.get(URL_FORMULARIO)
        print(f"Página cargada: {driver.title}")

        print("Instalando recorder JavaScript...")
        inyectar_recorder(driver)
        print("Recorder activo.")
        print("Ya puedes hacer clic, escribir, seleccionar opciones y enviar formularios.")

        t = threading.Thread(target=esperar_enter, args=(stop_event,), daemon=True)
        t.start()

        while not stop_event.is_set():
            actions = obtener_acciones(driver)
            if len(actions) > seen:
                nuevas = actions[seen:]
                for action in nuevas:
                    msg = f"[REC] {action['type']:<7} {action.get('selector', '')}"
                    if "value" in action:
                        msg += f" -> {action['value']!r}"
                    print(msg)
                seen = len(actions)
            time.sleep(POLL_INTERVAL)

        actions = obtener_acciones(driver)
        print(f"\nGrabación detenida. Total acciones: {len(actions)}")

        imprimir_resumen(actions)

        json_file = guardar_json(actions)
        py_file = generar_script(actions)

        print(f"\n✓ JSON guardado en: {json_file}")
        print(f"✓ Script base guardado en: {py_file}")
        print("\nNOTA:")
        print("- Este recorder es didáctico.")
        print("- El script generado es un punto de partida.")
        print("- Después conviene añadir waits, validaciones y manejo de errores.")

    finally:
        input("\nPulsa ENTER para cerrar el navegador...")
        driver.quit()


if __name__ == "__main__":
    main()
