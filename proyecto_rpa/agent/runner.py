"""
Ejecutor RPA: reproduce un workflow en un navegador real con Playwright.

Solo devuelve ok=True si ha visto en pantalla el texto de confirmación. Cualquier
otro caso es un fallo explicado, nunca un éxito supuesto.

Variables de entorno:
    RPA_HEADLESS  "0" para ver el navegador (por defecto va oculto)
    RPA_SLOW_MO   pausa en ms entre acciones, útil para grabar demos
    RPA_BASE_URL  dirección de la web, si no es la que se grabó en el procedimiento
"""
import logging
import os
import time
from dataclasses import asdict, dataclass
from urllib.parse import urljoin, urlparse

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

from shared.templating import inyectar_parametros
from shared.validation import ParametrosInvalidos, validar_parametros
from shared.workflow import Workflow, WorkflowNoEncontrado, cargar_workflow

log = logging.getLogger("rpa.runner")


@dataclass
class ResultadoRPA:
    ok: bool
    workflow: str
    mensaje: str
    duracion_s: float = 0.0
    ultimo_texto: str = ""
    paso_fallido: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _ejecutar_paso(page: Page, paso) -> str:
    """Ejecuta un paso. Devuelve el texto observado si el paso espera uno."""
    if paso.type == "wait":
        page.wait_for_timeout(paso.ms)
        return ""

    elemento = page.locator(paso.target.value)
    if paso.type == "type":
        elemento.fill(paso.value)
    elif paso.type == "select":
        elemento.select_option(value=paso.value)
    elif paso.type == "click":
        elemento.click()
    elif paso.type == "wait_for_text":
        # Visible, no solo presente: el aviso ya está en el HTML antes de guardar.
        esperado = elemento.filter(has_text=paso.contains)
        esperado.wait_for(state="visible")
        return esperado.inner_text().strip()
    return ""


def _aviso_del_formulario(page: Page) -> str:
    """Motivo que muestra la página: un mensaje de error o un campo rechazado."""
    try:
        return page.evaluate(
            """() => {
                const error = document.querySelector('[role=alert]:not([hidden])');
                if (error?.textContent.trim()) return error.textContent.trim();
                const el = document.querySelector('input:invalid, select:invalid, textarea:invalid');
                return el ? `${el.name || el.id}: ${el.validationMessage}` : '';
            }"""
        )
    except PlaywrightError:
        return ""


def _reproducir(workflow: Workflow, headless: bool, slow_mo: int, timeout_ms: int) -> ResultadoRPA:
    inicio = time.perf_counter()
    texto, numero, page = "", 0, None

    def resultado(ok: bool, mensaje: str) -> ResultadoRPA:
        return ResultadoRPA(
            ok=ok,
            workflow=workflow.id,
            mensaje=mensaje,
            duracion_s=round(time.perf_counter() - inicio, 2),
            ultimo_texto=texto,
            paso_fallido=None if ok else numero,
        )

    with sync_playwright() as p:
        try:
            navegador = p.chromium.launch(headless=headless, slow_mo=slow_mo)
        except PlaywrightError as e:
            return resultado(False, f"No se pudo abrir el navegador: {e.message.splitlines()[0]}")
        try:
            page = navegador.new_page()
            page.set_default_timeout(timeout_ms)
            page.goto(workflow.url)
            for numero, paso in enumerate(workflow.steps, start=1):
                log.info("Paso %d/%d: %s", numero, len(workflow.steps), paso.type)
                texto = _ejecutar_paso(page, paso) or texto
            return resultado(True, f"Confirmado en pantalla: {texto}")
        except PlaywrightError as e:
            if numero == 0:
                detalle = f"No se pudo abrir {workflow.url}. ¿Está arrancado el formulario?"
            else:
                tipo = workflow.steps[numero - 1].type
                detalle = _aviso_del_formulario(page) or f"Falló el paso {numero} ({tipo}): {e.message.splitlines()[0]}"
            log.warning("Paso %d: %s", numero, detalle)
            return resultado(False, detalle)
        finally:
            navegador.close()


def ejecutar_rpa(
    id_workflow: str,
    parametros: dict,
    *,
    headless: bool | None = None,
    slow_mo: int | None = None,
    timeout_ms: int = 5_000,
    base_url: str | None = None,
) -> ResultadoRPA:
    """Valida los datos y reproduce el workflow. `base_url` permite apuntar a otro servidor."""
    try:
        workflow = cargar_workflow(id_workflow)
        datos = validar_parametros(parametros, workflow.param_schema)
    except WorkflowNoEncontrado as e:
        return ResultadoRPA(ok=False, workflow=id_workflow, mensaje=str(e))
    except ParametrosInvalidos as e:
        return ResultadoRPA(ok=False, workflow=id_workflow, mensaje=f"Datos no válidos. {e}")

    workflow = inyectar_parametros(workflow, datos)
    base_url = base_url or os.getenv("RPA_BASE_URL")
    if base_url:
        workflow.url = urljoin(base_url, urlparse(workflow.url).path)
    if headless is None:
        headless = os.getenv("RPA_HEADLESS", "1") != "0"
    if slow_mo is None:
        slow_mo = int(os.getenv("RPA_SLOW_MO", "0"))
    return _reproducir(workflow, headless, slow_mo, timeout_ms)
