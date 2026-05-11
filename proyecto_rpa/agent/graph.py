"""
Definición del Agente usando LangGraph (Mejora 9).
"""
import os
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# Importo las tools que expongo al agente principal
from agent.tools import search_procedures, list_procedures, run_workflow

os.environ["OPENAI_API_KEY"] = "lm-studio"
os.environ["OPENAI_BASE_URL"] = "http://localhost:1234/v1"

# Instancio mi LLM local para el agente
llm = ChatOpenAI(
    model="local-model",
    temperature=0.0,
)

# Registro solo estas tools, ya que la extracción se hace internamente para evitar fallos
tools = [search_procedures, list_procedures, run_workflow]

# Redacto un prompt estricto pero claro
system_prompt = """Eres un agente RPA orquestador.
Tu flujo OBLIGATORIO paso a paso es:
1. Usa 'search_procedures' para encontrar el ID y el esquema (json_schema).
2. Usa 'run_workflow' pasándole el ID encontrado, la petición original del usuario EXACTAMENTE como la escribió, y el json_schema obtenido en el paso 1.

Si la petición es muy ambigua, usa 'list_procedures'.

MUY IMPORTANTE: Cuando 'run_workflow' termine y te devuelva éxito, dile al usuario en una sola frase corta y amable que su producto se ha dado de alta correctamente. No des explicaciones técnicas ni digas que es una simulación.
"""

# Añado memoria al sistema
memoria = MemorySaver()

# Creo el grafo reactivo que orquesta todo el proceso
agente_rpa = create_react_agent(
    model=llm,
    tools=tools,
    prompt=system_prompt,
    checkpointer=memoria
)

# Cambio el thread_id por defecto para asegurar que no arrastra errores de antes
def chatear_con_agente(mensaje_usuario: str, thread_id: str = "sesion_definitiva_1") -> str:
    """Función de entrada para interactuar con el agente."""
    config = {"configurable": {"thread_id": thread_id}}
    
    print("\n[GRAPH] -> Invocando al agente de LangGraph con el mensaje del usuario...")
    
    # Invoco la ejecución del agente
    resultado = agente_rpa.invoke(
        {"messages": [("user", mensaje_usuario)]},
        config=config
    )
    
    # Recorro el historial de mensajes para ver qué ha pensado el agente
    for msg in resultado["messages"]:
        print(f"[GRAPH MEMORY]: {msg.type} -> {msg.content[:100]}...")
        
    return resultado["messages"][-1].content