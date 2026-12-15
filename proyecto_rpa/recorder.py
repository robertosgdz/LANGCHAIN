"""
Grabador de escritorio: abre una página, registra lo que haces y guarda el workflow.
Uso, desde proyecto_rpa y con la web arrancada:
    python recorder.py index.html      (o stock.html, baja.html)

Utiliza el mismo recorder.js que el panel de la web, así que el resultado es idéntico.
"""
import sys
import threading
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from shared.workflow import PROCEDURES_DIR, Workflow

URL_BASE = "http://localhost:8090/"
JS_RECORDER = Path(__file__).resolve().parent / "web_form" / "recorder.js"


def empezar(page: Page) -> None:
    page.add_script_tag(path=JS_RECORDER)
    page.evaluate("recorder.start()")


def terminar(page: Page) -> Workflow:
    page.evaluate("recorder.stop()")
    return Workflow.model_validate(page.evaluate("recorder.workflow()"))


def guardar(workflow: Workflow) -> Path:
    ruta = PROCEDURES_DIR / f"{workflow.id}.workflow.json"
    ruta.write_text(workflow.model_dump_json(indent=4, exclude_none=True) + "\n", encoding="utf-8")
    return ruta


def main() -> None:
    pagina = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    parar = threading.Event()

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=False)
        page = navegador.new_page()
        page.goto(URL_BASE + pagina)
        empezar(page)

        def esperar_enter():
            input("Rellena el formulario, envíalo y después pulsa ENTER aquí para terminar.\n")
            parar.set()

        threading.Thread(target=esperar_enter, daemon=True).start()
        while not parar.is_set():
            page.wait_for_timeout(200)

        workflow = terminar(page)
        navegador.close()

    print(f"Workflow guardado en {guardar(workflow)}")
    print("Para que el agente lo encuentre, ejecuta: python -m rag.index_procedures")


if __name__ == "__main__":
    main()
