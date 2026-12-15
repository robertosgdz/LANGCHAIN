"""
Agente construido como un grafo de LangGraph.

                 ┌──────────────── consultar ◄──┐
                 ▼                              │ otras tools
    inicio ──► agente ──────────────────────────┤
                 ▲  │                           │ run_workflow
                 │  └──► fin                    ▼
                 ├──────── datos mal ──────── validar
                 ├──────── no confirma ────── confirmar (pausa: espera al usuario)
                 └──────── resultado ──────── ejecutar

El modelo decide qué tools usar y en qué orden. El grafo garantiza lo que no puede
depender del modelo: nada se ejecuta sin datos válidos y sin confirmación.
"""
import json
import logging
import threading
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt

from agent.tools import TOOLS_DE_CONSULTA, crear_llm, run_workflow
from shared.validation import ParametrosInvalidos, validar_parametros
from shared.workflow import WorkflowNoEncontrado, cargar_workflow

log = logging.getLogger("rpa.agente")

MAX_PASOS_POR_TURNO = 25

SYSTEM_PROMPT = """Eres un agente que realiza tareas en una aplicación web mediante procedimientos grabados.

Para realizar una acción, encadena estas tools sin hablar con el usuario entre medias:
1. 'search_procedures': elige el procedimiento cuya descripción hace lo que pide el usuario. Los procedimientos son genéricos: "Baja de producto" sirve para borrar cualquier producto.
2. 'extract_parameters': pásale TODO lo que ha dicho el usuario sobre esa acción, aunque esté en varios mensajes, y el param_schema del procedimiento.
3. 'run_workflow': úsala en cuanto no falte ningún dato obligatorio.

Reglas:
- No pidas confirmación ni preguntes si un dato es correcto: el sistema enseña los datos y pide confirmación después de 'run_workflow'.
- Pregunta al usuario solo por los datos que extract_parameters indique en 'faltan'. Pide únicamente ese dato.
- Si el usuario se refiere a algo anterior ("ese mismo producto"), sustitúyelo por su nombre.
- Si pide varias acciones, completa la primera y después empieza la siguiente desde el paso 1.
- Si ningún procedimiento hace lo que pide, díselo y no ejecutes nada.
- Di que una acción se ha realizado SOLO si 'run_workflow' devuelve ok=true. Si no, explica el motivo.
- Responde en español, con frases cortas y sin tecnicismos. No menciones las tools ni los procedimientos.

Ejemplo:
Usuario: apunta una bufanda de lana a 18 euros
→ search_procedures("dar de alta un producto")
→ extract_parameters("apunta una bufanda de lana a 18 euros", param_schema) devuelve faltan: [stock]
Agente: ¿Cuántas unidades hay de la bufanda de lana?
Usuario: 30
→ extract_parameters("apunta una bufanda de lana a 18 euros, 30 unidades", param_schema) devuelve faltan: []
→ run_workflow(id, datos)
"""


class Estado(MessagesState):
    # Acción ya validada, a la espera de confirmación: {id, titulo, parametros, etiquetas}
    pendiente: dict | None
    # El usuario ha respondido a la confirmación con un cambio
    corregir: bool


def _respuesta_de_tool(llamada: dict, contenido) -> ToolMessage:
    if not isinstance(contenido, str):
        contenido = json.dumps(contenido, ensure_ascii=False)
    return ToolMessage(contenido, name=llamada["name"], tool_call_id=llamada["id"])


def _pasos_del_turno(mensajes: list) -> int:
    """Veces que ha intervenido el modelo desde el último mensaje del usuario."""
    pasos = 0
    for m in reversed(mensajes):
        if isinstance(m, HumanMessage):
            break
        pasos += isinstance(m, AIMessage)
    return pasos


def interpretar_confirmacion(texto: str) -> bool | None:
    """True si acepta, False si cancela y None si dice otra cosa, como una corrección."""
    sin_tildes = unicodedata.normalize("NFD", texto.casefold())
    limpio = "".join(c for c in sin_tildes if c.isalpha() or c.isspace()).strip()
    if limpio in {"si", "ok", "vale", "confirmo", "confirmar", "adelante", "dale", "correcto", "si confirmo"}:
        return True
    if limpio in {"no", "cancela", "cancelar", "no gracias"}:
        return False
    return None


def _resumen(ejecucion: dict) -> str:
    """Lo que ha hecho el robot, sin pasar por el modelo."""
    datos = ", ".join(str(v) for v in ejecucion["datos"].values())
    if ejecucion["ok"]:
        return f"✓ {ejecucion['accion']}: {datos}"
    return f"✗ {ejecucion['accion']}: {datos}. No se ha hecho: {ejecucion['mensaje']}"


def crear_grafo(llm=None, checkpointer=None):
    llm = llm or crear_llm()
    todas = [*TOOLS_DE_CONSULTA, run_workflow]
    modelo = llm.bind_tools(todas)
    modelo_obligado = llm.bind_tools(todas, tool_choice="required")

    def agente(estado: Estado) -> dict:
        if _pasos_del_turno(estado["messages"]) >= MAX_PASOS_POR_TURNO:
            return {"messages": [AIMessage("No he conseguido completar la petición. ¿Puedes explicarla de otra forma?")]}
        # Tras una corrección tiene que volver a actuar. Si se le deja responder con
        # texto, a veces afirma que ya está hecho sin haber ejecutado nada.
        elegido = modelo_obligado if estado.get("corregir") else modelo
        respuesta = elegido.invoke([SystemMessage(SYSTEM_PROMPT), *estado["messages"]])
        return {"messages": [respuesta], "corregir": False}

    def decidir(estado: Estado) -> str:
        llamadas = estado["messages"][-1].tool_calls
        if not llamadas:
            return END
        return "validar" if any(c["name"] == run_workflow.name for c in llamadas) else "consultar"

    def validar(estado: Estado) -> dict:
        llamadas = estado["messages"][-1].tool_calls
        if len(llamadas) > 1:
            aviso = {"ok": False, "mensaje": "No se ha ejecutado nada. Llama a run_workflow sola y una vez por acción."}
            return {"pendiente": None, "messages": [_respuesta_de_tool(c, aviso) for c in llamadas]}
        llamada = llamadas[0]
        try:
            workflow = cargar_workflow(llamada["args"].get("id_procedimiento", ""))
            datos = validar_parametros(llamada["args"].get("parametros") or {}, workflow.param_schema)
        except (WorkflowNoEncontrado, ParametrosInvalidos) as e:
            return {"pendiente": None, "messages": [_respuesta_de_tool(llamada, {"ok": False, "mensaje": str(e)})]}
        return {"pendiente": {
            "id": workflow.id,
            "titulo": workflow.titulo,
            "parametros": datos,
            "etiquetas": {k: workflow.param_schema[k].description or k for k in datos},
        }}

    def confirmar(estado: Estado) -> dict:
        # interrupt() detiene el grafo aquí. Al reanudarlo, devuelve lo que dijo el usuario.
        respuesta = interrupt(estado["pendiente"])
        decision = interpretar_confirmacion(respuesta)
        if decision:
            return {}
        motivo = (
            "El usuario ha cancelado la acción. No la repitas."
            if decision is False
            else f"NO se ha ejecutado. En lugar de confirmar, el usuario dice: \"{respuesta}\". "
                 "Si cambia algún dato, vuelve a llamar a run_workflow con los datos cambiados. "
                 "Si pide una acción distinta, olvida esta y empieza por search_procedures."
        )
        llamada = estado["messages"][-1].tool_calls[0]
        return {
            "pendiente": None,
            "corregir": decision is None,
            "messages": [_respuesta_de_tool(llamada, {"ok": False, "mensaje": motivo})],
        }

    def ejecutar(estado: Estado) -> dict:
        accion, llamada = estado["pendiente"], estado["messages"][-1].tool_calls[0]
        try:
            # Se usan los datos validados y confirmados, no los que escribió el modelo.
            resultado = json.loads(
                run_workflow.invoke({"id_procedimiento": accion["id"], "parametros": accion["parametros"]})
            )
        except Exception as e:
            log.exception("Fallo inesperado al ejecutar %s", accion["id"])
            resultado = {"ok": False, "mensaje": f"Fallo inesperado: {e}"}
        resultado |= {
            "accion": accion["titulo"],
            "datos": accion["parametros"],
            "siguiente": "Cuenta solo el resultado de esta acción; lo que el usuario canceló o cambió antes no se "
                         "hizo. Si en su petición queda otra acción por hacer, empieza ya con search_procedures.",
        }
        return {"pendiente": None, "messages": [_respuesta_de_tool(llamada, resultado)]}

    def seguir_si_pendiente(siguiente: str):
        return lambda estado: siguiente if estado["pendiente"] else "agente"

    grafo = StateGraph(Estado)
    grafo.add_node("agente", agente)
    grafo.add_node("consultar", ToolNode(TOOLS_DE_CONSULTA, handle_tool_errors=True))
    grafo.add_node("validar", validar)
    grafo.add_node("confirmar", confirmar)
    grafo.add_node("ejecutar", ejecutar)

    grafo.add_edge(START, "agente")
    grafo.add_conditional_edges("agente", decidir, ["consultar", "validar", END])
    grafo.add_edge("consultar", "agente")
    grafo.add_conditional_edges("validar", seguir_si_pendiente("confirmar"), ["confirmar", "agente"])
    grafo.add_conditional_edges("confirmar", seguir_si_pendiente("ejecutar"), ["ejecutar", "agente"])
    grafo.add_edge("ejecutar", "agente")
    return grafo.compile(checkpointer=checkpointer or MemorySaver())


@dataclass
class Turno:
    """Lo ocurrido tras un mensaje del usuario."""
    respuesta: str = ""                                   # todo en un texto, para la consola
    texto: str = ""                                       # solo lo que dice el modelo
    pasos: list[dict] = field(default_factory=list)       # tools usadas: {id, tool, args, resultado}
    confirmacion: dict | None = None                      # acción que espera un sí o un no
    ejecuciones: list[dict] = field(default_factory=list)  # resultados reales del robot


class Conversaciones:
    def __init__(self, grafo=None):
        self._grafo = grafo or crear_grafo()
        # Una petición cada vez: evita ejecutar dos veces por un doble clic en "confirmar".
        self._lock = threading.Lock()

    def enviar(self, mensaje: str, thread_id: str, al_paso: Callable[[dict], None] | None = None) -> Turno:
        """`al_paso` recibe cada paso al empezar y otra vez, ya con 'resultado', al terminar."""
        with self._lock:
            return self._enviar(mensaje, thread_id, al_paso or (lambda paso: None))

    def _enviar(self, mensaje: str, thread_id: str, al_paso: Callable[[dict], None]) -> Turno:
        config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 150}
        if self._grafo.get_state(config).interrupts:
            entrada = Command(resume=mensaje)
        else:
            entrada = {"messages": [HumanMessage(mensaje)], "pendiente": None, "corregir": False}

        turno = Turno()
        for evento in self._grafo.stream(entrada, config=config, stream_mode="updates"):
            for nodo, cambios in evento.items():
                if nodo == "__interrupt__":
                    turno.confirmacion = cambios[0].value
                    continue
                for m in (cambios or {}).get("messages", []):
                    self._anotar(turno, nodo, m, al_paso)

        turno.respuesta = turno.texto
        if turno.confirmacion:
            datos = "\n".join(f"- {k}: {v}" for k, v in turno.confirmacion["parametros"].items())
            turno.respuesta = f"{turno.confirmacion['titulo']}:\n{datos}\n¿Lo confirmas?"
        # El modelo puede contar mal lo ocurrido: primero va siempre el resultado real.
        turno.respuesta = "\n".join([*map(_resumen, turno.ejecuciones), turno.respuesta])
        return turno

    @staticmethod
    def _anotar(turno: Turno, nodo: str, m, al_paso: Callable[[dict], None]) -> None:
        if isinstance(m, AIMessage):
            turno.texto = m.text
            for c in m.tool_calls:
                log.info("El agente llama a %s(%s)", c["name"], json.dumps(c["args"], ensure_ascii=False))
                turno.pasos.append({"id": c["id"], "tool": c["name"], "args": c["args"], "resultado": None})
                al_paso(dict(turno.pasos[-1]))
        elif isinstance(m, ToolMessage):
            log.info("%s devuelve: %s", m.name, m.content)
            for paso in turno.pasos:
                if paso["id"] == m.tool_call_id:
                    paso["resultado"] = m.content
                    al_paso(dict(paso))
            if nodo == "ejecutar":
                turno.ejecuciones.append(json.loads(m.content))
