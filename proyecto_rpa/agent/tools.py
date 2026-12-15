"""
Tools del agente. Los docstrings forman parte del prompt: explican cuándo usar cada una.
"""
import json
import os
import re
from typing import Annotated

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import InjectedState
from pydantic import BaseModel, Field

from agent.runner import ejecutar_rpa
from rag.store import obtener_vectorstore
from shared.workflow import cargar_workflows

LLM_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:1234/v1")
LLM_API_KEY = os.getenv("OPENAI_API_KEY", "lm-studio")
LLM_MODEL = os.getenv("LLM_MODEL", "local-model")


def crear_llm() -> ChatOpenAI:
    """LLM local compatible con la API de OpenAI (LM Studio por defecto)."""
    return ChatOpenAI(model=LLM_MODEL, temperature=0.0, base_url=LLM_BASE_URL, api_key=LLM_API_KEY)


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False)


@tool
def search_procedures(query: str) -> str:
    """
    Úsala como PRIMER PASO cuando el usuario pida realizar una acción.
    Devuelve los procedimientos más parecidos, con id, título, descripción, score (0 a 1)
    y param_schema. Son candidatos: lee la descripción y comprueba que alguno hace
    realmente lo que pide el usuario. Si ninguno encaja, no ejecutes nada y díselo.
    """
    resultados = obtener_vectorstore().similarity_search_with_relevance_scores(query, k=3)
    if not resultados:
        return _json({"error": "No hay procedimientos indexados."})
    candidatos = [
        {
            "id": doc.metadata["id_workflow"],
            "titulo": doc.metadata["titulo"],
            "descripcion": doc.metadata["descripcion"],
            "score": round(max(score, 0.0), 3),
            "param_schema": json.loads(doc.metadata["schema"]),
        }
        for doc, score in resultados
    ]
    return _json({
        "candidatos": candidatos,
        "siguiente": "Si uno sirve, llama ya a extract_parameters. No preguntes nada al usuario todavía.",
    })


def leer_json_del_llm(texto: str) -> dict:
    """Extrae el objeto JSON de una respuesta, aunque venga entre ``` o con texto alrededor."""
    encontrado = re.search(r"\{.*\}", texto, re.DOTALL)
    if not encontrado:
        raise ValueError("la respuesta no contiene JSON")
    datos = json.loads(encontrado.group(0))
    # Algunos modelos pequeños lo anidan: {"producto": {...}}
    if len(datos) == 1:
        unico = next(iter(datos.values()))
        if isinstance(unico, dict):
            return unico
    return datos


class ExtractParametersInput(BaseModel):
    peticion_usuario: str = Field(
        description="Lo que pidió el usuario, con sus palabras, más los datos que haya añadido o corregido después."
    )
    param_schema: dict = Field(description="El param_schema del procedimiento elegido, tal como lo dio search_procedures.")
    # Lo pone el grafo; el modelo no ve este argumento.
    mensajes: Annotated[list, InjectedState("messages")] = []


def _conversacion(mensajes: list, maximo: int = 8) -> str:
    """Últimos mensajes con texto, para entender referencias como "su stock" o "ese producto"."""
    lineas = [
        f"{'Usuario' if isinstance(m, HumanMessage) else 'Agente'}: {m.text}"
        for m in mensajes
        if isinstance(m, (HumanMessage, AIMessage)) and m.text
    ]
    return "\n".join(lineas[-maximo:])


@tool("extract_parameters", args_schema=ExtractParametersInput)
def extract_parameters(peticion_usuario: str, param_schema: dict, mensajes: list) -> str:
    """
    Úsala como SEGUNDO PASO, cuando ya has elegido un procedimiento.
    Devuelve los 'parametros' encontrados y los obligatorios que 'faltan'. No inventes los
    que falten: pídeselos al usuario.
    """
    prompt = PromptTemplate.from_template(
        "Extrae los datos de la petición de un usuario.\n\n"
        "Conversación previa:\n{conversacion}\n\n"
        "Petición: {peticion}\n"
        "Esquema: {schema}\n\n"
        "Responde solo con un objeto JSON plano cuyas claves sean las del esquema.\n"
        "- Cada valor es solo el dato, sin las palabras de la orden: en \"borra la gorra azul\", el nombre es \"gorra azul\".\n"
        "- Si la petición se refiere a algo anterior (\"su stock\", \"ese producto\"), búscalo en la conversación.\n"
        "- No uses datos de otro producto distinto.\n"
        "- Si un dato no aparece, pon null. No te inventes ningún valor."
    )
    respuesta = (prompt | crear_llm()).invoke({
        "conversacion": _conversacion(mensajes),
        "peticion": peticion_usuario,
        "schema": _json(param_schema),
    })
    try:
        datos = leer_json_del_llm(respuesta.content)
    except ValueError as e:
        return _json({"error": f"No se pudieron extraer los datos: {e}"})
    datos = {clave: datos.get(clave) for clave in param_schema}
    faltan = [k for k, regla in param_schema.items() if datos[k] is None and regla.get("required", True)]
    if faltan:
        siguiente = f"Revisa si el usuario ya dijo antes: {', '.join(faltan)}. Si no, pídeselo."
    else:
        siguiente = "Están todos los datos. Llama ya a run_workflow con estos parametros."
    return _json({"parametros": datos, "faltan": faltan, "siguiente": siguiente})


@tool
def list_procedures() -> str:
    """
    Devuelve todos los procedimientos disponibles con su id, título y descripción.
    Úsala si la petición es ambigua o si el usuario pregunta qué sabes hacer.
    """
    return _json([{"id": w.id, "titulo": w.titulo, "descripcion": w.descripcion} for w in cargar_workflows()])


class RunWorkflowInput(BaseModel):
    id_procedimiento: str = Field(description="Id exacto devuelto por search_procedures (ej: alta_producto_v1).")
    parametros: dict = Field(description="Los 'parametros' devueltos por extract_parameters.")


@tool("run_workflow", args_schema=RunWorkflowInput)
def run_workflow(id_procedimiento: str, parametros: dict) -> str:
    """
    Úsala como TERCER PASO para realizar la acción en el navegador, sin otras tools a la vez.
    El sistema pide confirmación al usuario por su cuenta: no la pidas tú.
    Devuelve 'ok' y 'mensaje'. La acción solo se ha realizado si ok es true.
    """
    # El grafo intercepta esta llamada para validar y pedir confirmación antes
    # de llegar aquí (ver agent/graph.py).
    return _json(ejecutar_rpa(id_procedimiento, parametros).to_dict())


TOOLS_DE_CONSULTA = [search_procedures, extract_parameters, list_procedures]
