# Para alamcenar memoria podemos haerlo nosotros manualmente
# De ésta manera, podemos elegir que mensajes o tipo de mensajes podriamos almacenar, dependiendo de la logica que queramos aplicar
# Ademas de ser nosotros quien decide cuantos mensajes (Hay que tener cuidado con el contexto, 
# puesto que podemos llenarlo si son muchos mensajes o mensajes demasiado largos)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from load_model import llm

prompt = ChatPromptTemplate.from_messages([
    ("system", "Eres un asistente útil. Responde de forma breve y concisa. No inventes información."),
    MessagesPlaceholder(variable_name="historial"),
    ("human", "{query}"),
])

chain = prompt | llm | StrOutputParser()

historial = [] # Lista que gestiona el DEV

#Turno 1
respuesta = chain.invoke({"historial": historial, "query": "Me llamo Diego"})
historial.append(HumanMessage(content="Me llamo Diego"))
historial.append(AIMessage(content=respuesta))

print(respuesta)

# Turno 2- El modelo ya sabe que te llamas diego
respuesta = chain.invoke({"historial":historial, "query": "¿Como me llamo?"})
print(respuesta)

# Otra manera, es dejar que LangChain sea quien gestiona el historial
# Aunque es necesario que le demos un "almacen"

from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory

# Almcen en memoria (un dict por session_id)
store = {}

def get_session_history(session_id: str):
    if session_id not in store:
        store[session_id] = ChatMessageHistory() # Si no existe historial para esta sesion, creamos uno nuevo
    return store[session_id]

chain_con_memoria = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="query",
    history_messages_key="historial" # Al usar el chain anterior, debemos de usar las mismas Keys cnfiguradas en el ChatPromptTemplate
)

# session_id permite tener varias conversaciones separadas
config = {"configurable": {"session_id": "usuario_1"}}

resp1 = chain_con_memoria.invoke({"query": "Me llamo Diego"}, config=config)
resp2 = chain_con_memoria.invoke({"query": "¿Como me llamo?"}, config=config)
print(resp2)

# Hay otras maneras que nos podemos encontrar para definir memoria auque ahora mismo estan algo desactualizadas
from langchain_classic.memory import ConversationBufferMemory
from langchain_classic.memory  import ConversationBufferWindowMemory
from langchain_classic.memory import ConversationSummaryMemory
from langchain_classic.memory  import ConversationChain