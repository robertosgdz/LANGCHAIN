"""
Definición de las tools del agente.
"""
import os
import json
import re
from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

# Configuro la conexión a ChromaDB para las tools de búsqueda
BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = BASE_DIR / "rag" / "chroma_db"

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
vectorstore = Chroma(persist_directory=str(CHROMA_DIR), embedding_function=embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

@tool
def search_procedures(query: str) -> str:
    """
    Úsala SIEMPRE como PRIMER PASO cuando el usuario pida dar de alta, registrar o actualizar algo. 
    Esta herramienta busca en la base de datos el procedimiento/workflow adecuado.
    Recibe la intención del usuario y devuelve el esquema JSON necesario.
    """
    docs = retriever.invoke(query)
    if not docs:
        return "No se ha encontrado ningún procedimiento para tu petición."
    
    # Devuelvo la info del mejor resultado
    mejor = docs[0]
    id_wf = mejor.metadata.get("id_workflow")
    schema = mejor.metadata.get("schema")
    
    return f"Procedimiento encontrado. ID: {id_wf}\nParámetros que necesitas pedir al usuario: {schema}"

# Defino el esquema para obligar al LLM a que me pase los datos correctos
class ExtractParametersInput(BaseModel):
    peticion_usuario: str = Field(description="La frase original del usuario que contiene los datos.")
    json_schema: str = Field(description="El esquema de parámetros devuelto por search_procedures.")

@tool("extract_parameters", args_schema=ExtractParametersInput)
def extract_parameters(peticion_usuario: str, json_schema: str) -> dict:
    """
    Tool de extracción de datos y limpieza de Markdown (utilizada internamente).
    Se asegura de que los datos coinciden con el esquema antes de enviarlos al RPA.
    """
    # Instancio mi propio LLM secundario exclusivo para limpiar los datos
    llm_extractor = ChatOpenAI(
        model="local-model",
        temperature=0.0,
        base_url="http://localhost:1234/v1",
        api_key="lm-studio"
    )
    
    prompt = PromptTemplate.from_template(
        "Eres un extractor de datos.\n"
        "Extrae los datos de esta frase: '{peticion}'\n"
        "Siguiendo estrictamente este esquema: '{schema}'\n"
        "IMPORTANTE: Devuelve un JSON PLANO (sin claves anidadas ni subobjetos como 'producto' o 'accion').\n"
        "Las claves deben ser EXACTAMENTE las que se piden en el esquema.\n"
        "Devuelve ÚNICAMENTE el JSON válido, sin comillas triples ni markdown."
    )
    chain = prompt | llm_extractor
    respuesta = chain.invoke({"peticion": peticion_usuario, "schema": json_schema})
    
    # Busco llaves de apertura y cierre para extraer el JSON purgado
    texto = respuesta.content.strip()
    match = re.search(r"\{.*\}", texto, re.DOTALL)
    
    # BLOQUE CORREGIDO (solo uno)
    if match:
        try:
            datos = json.loads(match.group(0))
            
            # PARCHE: Si el LLM ha anidado los datos dentro de "producto", los extraemos
            if "producto" in datos and isinstance(datos["producto"], dict):
                datos = datos["producto"]
                
            return datos
        except Exception:
            pass
            
    return {"error": "No se pudo extraer el JSON de forma válida."}

@tool
def list_procedures() -> str:
    """
    Devuelve la lista de todos los procedimientos/workflows disponibles en el sistema.
    Úsala si el usuario hace una petición ambigua o si te pregunta qué sabes hacer.
    """
    try:
        procedures_dir = BASE_DIR / "procedures"
        procedimientos = []
        for f in procedures_dir.glob("*.json"):
            with open(f, 'r', encoding='utf-8') as archivo:
                wf = json.load(archivo)
                procedimientos.append(f"- ID: {wf.get('id')} -> {wf.get('titulo')}")
        return "\n".join(procedimientos) if procedimientos else "No hay procedimientos grabados."
    except Exception as e:
        return f"Error al listar: {str(e)}"

# Defino el esquema para la tool final
class RunWorkflowInput(BaseModel):
    id_procedimiento: str = Field(description="ID del procedimiento (ej: alta_producto_v1)")
    peticion_original: str = Field(description="La frase original exacta que escribió el usuario.")
    json_schema: str = Field(description="El esquema devuelto por search_procedures.")

@tool("run_workflow", args_schema=RunWorkflowInput)
def run_workflow(id_procedimiento: str, peticion_original: str, json_schema: str) -> str:
    """
    Úsala como SEGUNDO PASO para ejecutar la automatización web.
    Recibe el ID del procedimiento, la frase original del usuario y el esquema de parámetros.
    """
    from agent.runner import ejecutar_rpa
    
    print(f"\n[TOOL] run_workflow invocado para el ID: {id_procedimiento}")
    
    # Llamo a mi tool extract_parameters internamente para evitar que LangGraph colapse
    parametros = extract_parameters.invoke({
        "peticion_usuario": peticion_original, 
        "json_schema": json_schema
    })
    
    if "error" in parametros:
        return f"Error en la extracción de parámetros: {parametros['error']}"
        
    print(f"[TOOL] Parámetros extraídos limpiamente: {parametros}")
    
    # Ejecuto la automatización RPA con Playwright/Selenium
    try:
        return ejecutar_rpa(id_procedimiento, parametros)
    except Exception as e:
        return f"Error al ejecutar RPA: {str(e)}"