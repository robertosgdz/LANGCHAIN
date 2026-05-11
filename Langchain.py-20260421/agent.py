# Ya hemos visto chains y RAG con LangChain, ahora toca lo más interesante: AGENTES
# Un agente no sigue un flujo fijo como una chain. El agente DECIDE qué hacer:
# qué herramienta usar, con qué argumentos, y cuándo parar. Es el LLM "razonando en bucle".
#
# Flujo mental de un agente (ReAct = Reason + Act):
#   1. Recibe pregunta
#   2. Piensa: "¿necesito una tool? ¿cuál?"
#   3. Llama a la tool con unos argumentos
#   4. Recibe el resultado
#   5. Vuelve a pensar: "¿ya tengo la respuesta o necesito otra tool?"
#   6. Repite hasta tener respuesta final

from load_model import llm
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

print("1.- DEFINICIÓN DE TOOLS (herramientas)")
# Una tool es simplemente una función que el agente puede llamar.
# Con el decorador @tool, LangChain lee:
#   - el nombre de la función       -> nombre de la tool
#   - la docstring                  -> descripción que ve el LLM para decidir si usarla
#   - los type hints de los args    -> esquema de parámetros
#
# IMPORTANTE: la docstring es CRÍTICA. El modelo elige la tool leyendo esa descripción.
# Si está mal escrita, el agente no sabrá cuándo usarla.

@tool
def sumar(a: float, b: float) -> float:
    """Suma dos números y devuelve el resultado. Úsala siempre que haya que sumar."""
    return a + b

@tool
def multiplicar(a: float, b: float) -> float:
    """Multiplica dos números y devuelve el resultado."""
    return a * b

@tool
def longitud_texto(texto: str) -> int:
    """Devuelve el número de caracteres de un texto."""
    return len(texto)

# Las metemos en una lista, así se las pasaremos al agente
tools = [sumar, multiplicar, longitud_texto]

# Podemos inspeccionar cómo "ve" el LLM cada tool
print(tools[0].name)         # 'sumar'
print(tools[0].description)  # la docstring
print(tools[0].args)         # esquema de argumentos


print()
print("2.- BIND DE TOOLS AL MODELO")
# Antes de hacer el agente "completo", veamos el paso manual para entenderlo.
# bind_tools le dice al LLM: "estas son tus herramientas disponibles".
# El modelo NO las ejecuta, solo decide CUÁL llamar y con qué argumentos.

llm_con_tools = llm.bind_tools(tools)

respuesta = llm_con_tools.invoke("Cuánto es 12 por 7?")
# La respuesta no trae el resultado todavía, trae la INTENCIÓN de llamar a una tool
print("Contenido:", respuesta.content)           # normalmente vacío
print("Tool calls:", respuesta.tool_calls)       # [{'name': 'multiplicar', 'args': {'a': 12, 'b': 7}, ...}]

# Aquí queda claro el punto clave: el LLM solo PROPONE la llamada.
# Alguien tiene que ejecutarla. Eso lo hace el agente por nosotros.


print()
print("3.- AGENTE CON create_agent")
# En LangChain 1.0 la forma recomendada de crear un agente es create_agent.
# Antes existía create_react_agent en langgraph.prebuilt, pero ese import está deprecated.
# Por debajo create_agent sigue construyendo un grafo de LangGraph con el bucle ReAct:
#   LLM -> decide tool -> ejecuta tool -> LLM -> ... -> respuesta final
#
# Requiere: pip install -U langchain langgraph

from langchain.agents import create_agent

# Fíjate en los parámetros:
# - model: el LLM que razonará y decidirá qué tools usar
# - tools: la lista de herramientas disponibles
# - system_prompt: instrucciones de comportamiento (equivale al SystemMessage)
agente = create_agent(
    model=llm,
    tools=tools,
    system_prompt="Eres un asistente que usa herramientas cuando hace falta. Responde en español."
)

# Se invoca pasándole mensajes, igual que un chat.
# La clave del dict es "messages" porque internamente el agente gestiona un historial.
resultado = agente.invoke({
    "messages": [HumanMessage(content="¿Cuánto es 25 por 4, y luego súmale 10?")]
})

# resultado["messages"] contiene TODO el historial de la ejecución:
#   - HumanMessage:  la pregunta del usuario
#   - AIMessage:     el LLM decidiendo llamar a multiplicar(25, 4)
#   - ToolMessage:   el resultado 100
#   - AIMessage:     el LLM decidiendo llamar a sumar(100, 10)
#   - ToolMessage:   el resultado 110
#   - AIMessage:     la respuesta final en lenguaje natural
for m in resultado["messages"]:
    m.pretty_print()   # método útil para ver el flujo paso a paso


print()
print("4.- VIENDO EL RAZONAMIENTO EN STREAMING")
# En vez de esperar al resultado final, podemos ir viendo cada paso del agente en vivo.
# Muy útil para enseñar: se ve cómo el agente piensa, llama la tool, recibe el resultado
# y vuelve a pensar hasta dar la respuesta final.
#
# stream_mode="values" emite el estado COMPLETO del grafo tras cada paso.
# Por eso cogemos siempre el último mensaje: es lo nuevo que se ha añadido en ese paso.

for paso in agente.stream(
    {"messages": [HumanMessage(content="Dime la longitud de la palabra 'murcielago' multiplicada por 3")]},
    stream_mode="values"
):
    ultimo = paso["messages"][-1]
    ultimo.pretty_print()
    print("---")


print()
print("5.- AGENTE CON MEMORIA (checkpointer)")
# Por defecto el agente no recuerda nada entre invocaciones: cada .invoke() empieza de cero.
# Para darle memoria persistente entre llamadas, le pasamos un "checkpointer".
# El checkpointer guarda el estado del grafo (mensajes incluidos) tras cada paso.
# InMemorySaver guarda en RAM (se pierde al cerrar el programa). Para producción existen
# checkpointers basados en SQLite, Postgres, etc.

from langgraph.checkpoint.memory import InMemorySaver

memoria = InMemorySaver()

agente_con_memoria = create_agent(
    model=llm,
    tools=tools,
    checkpointer=memoria   # <- aquí le damos la memoria
)

# Al tener memoria, hay que identificar la conversación con un thread_id.
# Mismo thread_id = misma conversación. Cambias el id = empiezas una conversación nueva.
config = {"configurable": {"thread_id": "conversacion-1"}}

r1 = agente_con_memoria.invoke(
    {"messages": [HumanMessage(content="Hola, me llamo Maxi.")]},
    config=config
)
print(r1["messages"][-1].content)

r2 = agente_con_memoria.invoke(
    {"messages": [HumanMessage(content="¿Cómo me llamo?")]},
    config=config   # mismo thread_id -> el agente recuerda la conversación anterior
)
print(r2["messages"][-1].content)


print()
print("6.- AGENTE + RAG: el RAG como UNA tool más")
# Aquí conectamos con lo que ya montamos en el script anterior del RAG.
# En lugar de que el RAG sea el flujo principal, lo convertimos en una tool.
# Así el agente DECIDE si esta pregunta necesita buscar en documentos o no.

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# Reutilizamos la bbdd vectorial ya creada en el ejercicio de RAG
vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embedding_model
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

# Envolvemos el retriever dentro de una tool.
# El agente llamará a esta función SOLO cuando crea que la pregunta lo requiere,
# guiándose por la docstring (otra vez: la descripción es crítica).
@tool
def buscar_en_documentos(pregunta: str) -> str:
    """Busca información en los documentos internos del usuario (manuales, txts, pdfs).
    Úsala SIEMPRE que la pregunta parezca relacionada con documentación propia,
    Python, LangChain, o cualquier tema técnico que pueda estar en los docs."""
    docs = retriever.invoke(pregunta)
    if not docs:
        return "No se encontró información relevante en los documentos."
    return "\n\n---\n\n".join(d.page_content for d in docs)

# Agente que tiene tools de cálculo Y acceso al RAG
tools_completas = [sumar, multiplicar, longitud_texto, buscar_en_documentos]

agente_rag = create_agent(
    model=llm,
    tools=tools_completas,
    system_prompt=(
        "Eres un asistente experto. Tienes herramientas de cálculo y una tool "
        "'buscar_en_documentos' para consultar la documentación del usuario. "
        "Si la pregunta es sobre Python, LangChain o temas técnicos, úsala SIEMPRE "
        "antes de responder. Responde en español y de forma breve."
    )
)

resultado = agente_rag.invoke({
    "messages": [HumanMessage(content="¿Qué es LangChain según mis documentos?")]
})
for m in resultado["messages"]:
    m.pretty_print()

# Fíjate en la diferencia clave respecto al RAG puro del script anterior:
# - En el RAG de antes, SIEMPRE se llamaba al retriever, incluso si preguntabas "cuánto es 2+2".
# - Aquí el agente DECIDE:
#       pregunta sobre docs   -> usa buscar_en_documentos
#       pregunta de cálculo   -> usa sumar / multiplicar
#       charla general        -> responde directo sin tools
#
# Eso es lo que diferencia una chain de un agente:
#   - La chain es un raíl fijo (siempre pasa por los mismos pasos).
#   - El agente es un LLM tomando decisiones en un bucle.


print()
print("7.- MIDDLEWARE: interceptar el flujo del agente")
# Un MIDDLEWARE es un "interceptor" que se ejecuta en puntos concretos del bucle del agente.
# Sirve para MODIFICAR, VIGILAR o LIMITAR lo que hace el agente sin tocar el agente en sí.
#
# Casos típicos de uso:
#   - Logging: registrar cada llamada a una tool.
#   - Seguridad: bloquear tools peligrosas según el usuario.
#   - Optimización: recortar el historial cuando se hace muy largo (ahorra tokens).
#   - Contexto dinámico: añadir info al prompt justo antes de llamar al modelo
#     (ej: hora actual, nombre del usuario, permisos...).
#   - Auditoría: guardar en BD qué ha hecho el agente.
#
# Los hooks más comunes son:
#   - before_model:  antes de llamar al LLM
#   - after_model:   después de recibir respuesta del LLM
#   - before_tool:   antes de ejecutar una tool
#   - after_tool:    después de ejecutar una tool
#
# Se crean heredando de AgentMiddleware y sobreescribiendo los hooks que necesitemos.

from langchain.agents.middleware import AgentMiddleware

class LoggingMiddleware(AgentMiddleware):
    """Middleware prueba: imprime por consola qué hace el agente en cada paso.
    En producción esto iría a un logger de verdad (logging, Loki, Datadog...)."""

    def before_model(self, state, runtime):
        # state["messages"] contiene todo el historial hasta este momento
        n_msgs = len(state["messages"])
        print(f"   [MIDDLEWARE] Voy a llamar al LLM. Mensajes en el historial: {n_msgs}")
        # Si devolvemos None, el flujo sigue normal.
        # Si devolviéramos un dict, modificaríamos el estado.
        return None

    def after_model(self, state, runtime):
        ultimo = state["messages"][-1]
        # Si el LLM ha decidido llamar a tools, lo vemos aquí
        if getattr(ultimo, "tool_calls", None):
            nombres = [tc["name"] for tc in ultimo.tool_calls]
            print(f"   [MIDDLEWARE] El LLM quiere llamar a las tools: {nombres}")
        else:
            print(f"   [MIDDLEWARE] El LLM ha dado respuesta final (sin más tools).")
        return None

# Construimos un agente nuevo pasándole el middleware.
# Fíjate que NO cambiamos nada del agente en sí: solo añadimos el interceptor.
agente_con_middleware = create_agent(
    model=llm,
    tools=tools,
    system_prompt="Eres un asistente que usa herramientas cuando hace falta. Responde en español.",
    middleware=[LoggingMiddleware()]
)

print("Ejecutando agente con middleware de logging:")
resultado = agente_con_middleware.invoke({
    "messages": [HumanMessage(content="Multiplica 8 por 9 y dime la longitud del resultado escrito como palabra 'setentaydos'")]
})
print("Respuesta final:", resultado["messages"][-1].content)


print()
print("8.- LOOP INTERACTIVO: chateamos con el agente en vivo")
# Hasta ahora hemos invocado el agente "a mano" con preguntas predefinidas.
# Ahora vamos a montar un bucle tipo chat para hablar con él por terminal.
#
# Puntos clave:
#   - Usamos el agente CON MEMORIA (checkpointer) para que recuerde la conversación.
#   - Usamos SIEMPRE el mismo thread_id durante el loop, para que sea una única charla.
#   - Añadimos las tools completas (cálculo + RAG) para que pueda hacer de todo.
#   - Salimos del loop si el usuario escribe 'salir', 'exit' o 'quit'.

# Creamos un agente final "todo en uno": tools + memoria + middleware
memoria_chat = InMemorySaver()

agente_chat = create_agent(
    model=llm,
    tools=tools_completas,  # cálculo + buscar_en_documentos
    system_prompt=(
        "Eres un asistente en español. Tienes herramientas de cálculo y una tool "
        "'buscar_en_documentos' para consultar la documentación del usuario. "
        "Úsalas cuando haga falta. Si no hace falta ninguna, responde directo. "
        "Sé breve y claro."
    ),
    checkpointer=memoria_chat,
    middleware=[LoggingMiddleware()]   # opcional: así vemos qué va haciendo
)

# Un único thread_id para toda la sesión del chat
config_chat = {"configurable": {"thread_id": "chat-interactivo"}}

print("Escribe tu mensaje. Usa 'salir' para terminar.\n")

while True:
    try:
        pregunta = input("Tú: ").strip()
    except (EOFError, KeyboardInterrupt):
        # Por si el usuario cierra con Ctrl+C o Ctrl+D
        print("\nHasta luego!")
        break

    if not pregunta:
        # Si pulsa Enter sin escribir nada, volvemos a pedir
        continue

    if pregunta.lower() in {"salir", "exit", "quit"}:
        print("Hasta luego!")
        break

    # Invocamos el agente. Al usar el mismo thread_id, cada mensaje se añade
    # a la conversación anterior sin tener que reenviar el historial manualmente:
    # de eso se encarga el checkpointer.
    respuesta = agente_chat.invoke(
        {"messages": [HumanMessage(content=pregunta)]},
        config=config_chat
    )

    # El último mensaje del historial es la respuesta final del agente
    print("Agente:", respuesta["messages"][-1].content)
    print()