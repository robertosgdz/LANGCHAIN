"""Pruebas en un navegador real contra la aplicación web real."""
import json

import pytest
from playwright.sync_api import sync_playwright

import recorder
from agent import runner
from agent.runner import ejecutar_rpa
from shared.workflow import Workflow, cargar_workflow


def rpa(web, id_workflow, datos, **opciones):
    return ejecutar_rpa(id_workflow, datos, base_url=web.url, headless=True, **opciones)


@pytest.mark.parametrize("nombre", ["Camiseta Negra Roma", 'Camiseta "Roma"', "<b>Polo</b>"])
def test_alta(web, producto, nombre):
    r = rpa(web, "alta_producto_v1", {**producto, "nombre": nombre})
    assert r.ok, r.mensaje
    assert "Guardado" in r.ultimo_texto
    assert web.almacen.listar() == [{**producto, "nombre": nombre}]


def test_stock_y_baja(web, producto):
    web.almacen.alta(producto)
    assert rpa(web, "actualizar_stock_v1", {"nombre": producto["nombre"], "stock": 7}).ok
    assert web.almacen.listar()[0]["stock"] == 7
    assert rpa(web, "baja_producto_v1", {"nombre": producto["nombre"]}).ok
    assert web.almacen.listar() == []


def test_explica_el_error_que_muestra_la_web(web):
    r = rpa(web, "baja_producto_v1", {"nombre": "Fantasma"}, timeout_ms=1000)
    assert not r.ok and "No existe ningún producto llamado Fantasma" in r.mensaje


def test_los_datos_no_validos_no_abren_el_navegador(producto, monkeypatch):
    monkeypatch.setattr(runner, "sync_playwright", lambda: pytest.fail("no debía abrirse"))
    r = ejecutar_rpa("alta_producto_v1", {**producto, "precio": -5, "categoria": "zapatos"})
    assert not r.ok
    assert "precio" in r.mensaje and "categoria" in r.mensaje


def test_si_el_formulario_rechaza_los_datos_no_dice_que_ha_guardado(web, producto, monkeypatch):
    # Aunque nuestra validación fallara, manda lo que se ve en pantalla.
    monkeypatch.setattr(runner, "validar_parametros", lambda datos, _: datos)
    r = rpa(web, "alta_producto_v1", {**producto, "precio": -5}, timeout_ms=1000)
    assert not r.ok and r.paso_fallido == 6 and "precio" in r.mensaje
    assert web.almacen.listar() == []


def test_procedimiento_inexistente():
    r = ejecutar_rpa("devolucion_v1", {})
    assert not r.ok and "No existe" in r.mensaje


def test_web_apagada(producto):
    r = ejecutar_rpa("alta_producto_v1", producto, base_url="http://127.0.0.1:9/", headless=True)
    assert not r.ok and "No se pudo abrir" in r.mensaje


# ── Grabadores: lo que graban debe coincidir con los procedimientos del repositorio ──

GRABACIONES = [
    ("index.html", "alta_producto_v1", {"nombre": "Polo", "precio": "10", "stock": "3", "categoria": "camisetas"}),
    ("stock.html", "actualizar_stock_v1", {"nombre": "Gorra", "stock": "5"}),
    ("baja.html", "baja_producto_v1", {"nombre": "Gorra"}),
]


@pytest.fixture
def page(web, producto):
    web.almacen.alta({**producto, "nombre": "Gorra"})
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        yield navegador.new_page()
        navegador.close()


def rellenar(page, datos):
    for campo, valor in datos.items():
        (page.select_option if campo == "categoria" else page.fill)(f"#{campo}", valor)
    page.click("#btn_guardar")
    page.locator("#toast").wait_for()


def grabar_desde_la_web(page, datos):
    page.click("#btn_start")
    rellenar(page, datos)
    page.click("#btn_stop")
    with page.expect_download() as descarga:
        page.click("#btn_download")
    return Workflow.model_validate(json.loads(descarga.value.path().read_text(encoding="utf-8")))


def grabar_desde_python(page, datos):
    recorder.empezar(page)
    rellenar(page, datos)
    return recorder.terminar(page)


@pytest.mark.parametrize("grabar", [grabar_desde_la_web, grabar_desde_python])
@pytest.mark.parametrize("pagina, id_workflow, datos", GRABACIONES)
def test_grabadores(web, page, grabar, pagina, id_workflow, datos):
    page.goto(web.url + pagina)
    grabado = grabar(page, datos)
    assert grabado.model_dump(exclude={"url"}) == cargar_workflow(id_workflow).model_dump(exclude={"url"})
