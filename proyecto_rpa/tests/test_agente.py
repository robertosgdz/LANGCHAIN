"""El grafo, las tools y la API, con un LLM guionizado y sin conexión."""
import json
from functools import partial

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_chroma import Chroma
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from openai import APIConnectionError

import api
from agent import tools
from agent.graph import MAX_PASOS_POR_TURNO, Conversaciones, crear_grafo, interpretar_confirmacion
from agent.runner import ejecutar_rpa
from rag.index_procedures import indexar_workflows
from shared.workflow import cargar_workflows


class LLMGuionizado(FakeMessagesListChatModel):
    """Responde con los mensajes indicados, en orden."""
    def bind_tools(self, *_, **opciones):
        return self.bind(**opciones)


def llama(tool, _id="1", **args):
    return AIMessage("", tool_calls=[{"name": tool, "id": _id, "args": args}])


def alta(producto, _id="1"):
    return llama("run_workflow", _id, id_procedimiento="alta_producto_v1", parametros=producto)


def conversar(*guion):
    return Conversaciones(crear_grafo(LLMGuionizado(responses=list(guion))))


@pytest.fixture
def robot(web, monkeypatch):
    """Conecta el agente con la web de pruebas."""
    monkeypatch.setattr(tools, "ejecutar_rpa", partial(ejecutar_rpa, base_url=web.url, headless=True, timeout_ms=1500))
    return web


@pytest.fixture
def sin_robot(monkeypatch):
    monkeypatch.setattr(tools, "ejecutar_rpa", lambda *_: pytest.fail("no debía ejecutarse"))


# ── Tools ──

@pytest.mark.parametrize("texto", [
    '{"nombre": "Polo"}',
    '```json\n{"nombre": "Polo"}\n```',
    'Aquí tienes: {"nombre": "Polo"} Un saludo.',
    '{"producto": {"nombre": "Polo"}}',
])
def test_lee_el_json_del_llm(texto):
    assert tools.leer_json_del_llm(texto) == {"nombre": "Polo"}


def test_la_extraccion_marca_lo_que_falta_y_descarta_lo_que_sobra(monkeypatch):
    llm = LLMGuionizado(responses=[AIMessage('{"nombre": "Polo", "color": "rojo"}')])
    monkeypatch.setattr(tools, "crear_llm", lambda: llm)
    r = tools.extract_parameters.invoke({"peticion_usuario": "un polo", "param_schema": {"nombre": {}, "stock": {}}, "mensajes": []})
    r = json.loads(r)
    assert r["parametros"] == {"nombre": "Polo", "stock": None} and r["faltan"] == ["stock"]


def test_reindexar_no_duplica_y_la_busqueda_devuelve_candidatos(tmp_path, monkeypatch):
    vs = Chroma("prueba", DeterministicFakeEmbedding(size=32), str(tmp_path),
                collection_metadata={"hnsw:space": "cosine"})
    assert indexar_workflows(vs) == indexar_workflows(vs) == len(vs.get()["ids"])

    monkeypatch.setattr(tools, "obtener_vectorstore", lambda: vs)
    candidatos = json.loads(tools.search_procedures.invoke({"query": "alta"}))["candidatos"]
    assert {c["id"] for c in candidatos} == {w.id for w in cargar_workflows()}
    assert {"titulo", "descripcion", "score", "param_schema"} <= candidatos[0].keys()


# ── Grafo ──

@pytest.mark.parametrize("texto, esperado", [
    ("Sí", True), ("sí!", True), ("vale.", True), ("Confirmo", True),
    ("no", False), ("Cancelar", False),
    ("sí, pero a 15 euros", None), ("¿qué precio has puesto?", None), ("", None),
])
def test_interpretar_confirmacion(texto, esperado):
    assert interpretar_confirmacion(texto) is esperado


def test_no_ejecuta_hasta_que_el_usuario_confirma(robot, producto):
    c = conversar(alta(producto), AIMessage("Hecho."))

    turno = c.enviar("Da de alta la camiseta", "t")
    assert turno.confirmacion["parametros"] == producto
    assert "Camiseta Negra Roma" in turno.respuesta
    assert robot.almacen.listar() == []

    turno = c.enviar("sí", "t")
    assert turno.confirmacion is None
    assert turno.respuesta == "✓ Alta de producto: Camiseta Negra Roma, 19.99, 25, camisetas\nHecho."
    assert [e["ok"] for e in turno.ejecuciones] == [True]
    assert robot.almacen.listar() == [producto]


def test_si_cancela_no_se_ejecuta(sin_robot, producto):
    c = conversar(alta(producto), AIMessage("De acuerdo, cancelado."))
    c.enviar("Da de alta la camiseta", "t")
    turno = c.enviar("no", "t")
    assert turno.respuesta == "De acuerdo, cancelado." and turno.ejecuciones == []


def test_una_correccion_vuelve_a_pedir_confirmacion(sin_robot, producto):
    c = conversar(alta(producto), alta({**producto, "precio": 15}, "2"))
    c.enviar("Da de alta la camiseta", "t")
    turno = c.enviar("sí, pero a 15 euros", "t")
    assert turno.confirmacion["parametros"]["precio"] == 15


def test_tras_una_correccion_el_modelo_esta_obligado_a_actuar(sin_robot, producto):
    # Qwen llegó a responder "registrado correctamente" sin haber ejecutado nada.
    usadas = []

    class Espia(LLMGuionizado):
        def _generate(self, *args, **kwargs):
            usadas.append(kwargs.get("tool_choice"))
            return super()._generate(*args, **kwargs)

    guion = [alta(producto), alta({**producto, "precio": 15}, "2"), AIMessage("Cancelado.")]
    c = Conversaciones(crear_grafo(Espia(responses=guion)))
    for mensaje in ("alta", "sí, pero a 15 euros", "no"):
        c.enviar(mensaje, "t")
    assert usadas == [None, "required", None]


def test_la_extraccion_recibe_la_conversacion(monkeypatch):
    vistos = []

    class Espia(LLMGuionizado):
        def _generate(self, messages, *args, **kwargs):
            vistos.append(messages[-1].text)
            return super()._generate(messages, *args, **kwargs)

    monkeypatch.setattr(tools, "crear_llm", lambda: Espia(responses=[AIMessage('{"nombre": "Polo Azul"}')]))
    extraer = llama("extract_parameters", peticion_usuario="bórralo", param_schema={"nombre": {}})
    c = conversar(AIMessage("Creado."), extraer, AIMessage("Vale."))
    c.enviar("crea el Polo Azul", "t")
    c.enviar("bórralo", "t")
    assert "Usuario: crea el Polo Azul" in vistos[-1]


@pytest.mark.parametrize("cambio, motivo", [({"precio": -5}, "precio"), ({"stock": None}, "falta")])
def test_datos_no_validos_vuelven_al_agente_sin_pedir_confirmacion(sin_robot, producto, cambio, motivo):
    turno = conversar(alta({**producto, **cambio}), AIMessage("Revisa los datos.")).enviar("alta", "t")
    assert turno.confirmacion is None and turno.respuesta == "Revisa los datos."
    assert motivo in turno.pasos[0]["resultado"]


def test_varias_acciones_a_la_vez_no_se_ejecutan(sin_robot, producto):
    dos = AIMessage("", tool_calls=alta(producto).tool_calls + alta(producto, "2").tool_calls)
    turno = conversar(dos, AIMessage("De una en una.")).enviar("dos altas", "t")
    assert turno.confirmacion is None
    assert all("No se ha ejecutado nada" in p["resultado"] for p in turno.pasos)


def test_si_el_robot_falla_se_informa_aunque_el_modelo_diga_lo_contrario(robot):
    baja = llama("run_workflow", id_procedimiento="baja_producto_v1", parametros={"nombre": "Fantasma"})
    c = conversar(baja, AIMessage("¡Eliminado!"))
    c.enviar("borra el fantasma", "t")
    turno = c.enviar("sí", "t")
    assert turno.ejecuciones[0]["ok"] is False
    assert turno.respuesta.startswith("✗ Baja de producto: Fantasma. No se ha hecho: No existe")


def test_un_modelo_en_bucle_se_detiene():
    turno = conversar(*[llama("list_procedures", str(i)) for i in range(MAX_PASOS_POR_TURNO + 5)]).enviar("hola", "t")
    assert "No he conseguido" in turno.respuesta


def test_las_conversaciones_son_independientes(sin_robot, producto):
    c = conversar(alta(producto), AIMessage("Hola."))
    assert c.enviar("alta", "ana").confirmacion
    assert c.enviar("sí", "luis").respuesta == "Hola."


# ── API ──

@pytest.fixture
def cliente():
    yield lambda conversaciones: (
        api.app.dependency_overrides.update({api.obtener_conversaciones: lambda: conversaciones}),
        TestClient(api.app),
    )[1]
    api.app.dependency_overrides.clear()


def test_alta_completa_por_la_api(robot, producto, cliente):
    http = cliente(conversar(llama("list_procedures", "0"), alta(producto), AIMessage("Hecho.")))

    r = http.post("/chat", json={"mensaje": "alta"}).json()
    assert r["confirmacion"]["id"] == "alta_producto_v1"
    assert [p["tool"] for p in r["pasos"]] == ["list_procedures", "run_workflow"]

    r = http.post("/chat", json={"mensaje": "sí"}).json()
    assert r["respuesta"].endswith("Hecho.") and r["ejecuciones"][0]["ok"]
    assert robot.almacen.listar() == [producto]


def test_sin_modelo_la_api_lo_explica(cliente):
    class SinConexion:
        def enviar(self, *_):
            raise APIConnectionError(request=httpx.Request("POST", "http://localhost"))

    r = cliente(SinConexion()).post("/chat", json={"mensaje": "hola"})
    assert r.status_code == 503 and "LM Studio" in r.json()["detail"]


def test_los_pasos_llegan_en_directo_y_al_final_la_respuesta(sin_robot, producto, cliente):
    http = cliente(conversar(llama("list_procedures", "0"), alta(producto)))
    r = http.post("/chat/stream", json={"mensaje": "alta"})
    eventos = [json.loads(linea) for linea in r.text.splitlines()]

    pasos = [(e["paso"]["tool"], e["paso"]["resultado"] is not None) for e in eventos[:-1]]
    assert pasos == [("list_procedures", False), ("list_procedures", True), ("run_workflow", False)]
    assert eventos[-1]["tipo"] == "respuesta"
    assert eventos[-1]["respuesta"]["confirmacion"]["parametros"] == producto


def test_en_directo_tambien_explica_que_falta_el_modelo(cliente):
    class SinConexion:
        def enviar(self, *_):
            raise APIConnectionError(request=httpx.Request("POST", "http://localhost"))

    r = cliente(SinConexion()).post("/chat/stream", json={"mensaje": "hola"})
    evento = json.loads(r.text)
    assert evento["tipo"] == "error" and "LM Studio" in evento["detalle"]
