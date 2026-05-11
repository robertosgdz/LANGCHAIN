# Muesdtra de prompt template sin modelo, solo ejemplo
from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import SystemMessagePromptTemplate
from langchain_core.prompts import HumanMessagePromptTemplate

template = PromptTemplate(
    input_variables=["tema", "nivel"],
    template="""
    Eres un profesor experto. Explica el '{tema}' para un estudiante de nivel '{nivel}'.
    Usa ejemplos prácticos y lenguaje claro
    """
)
#Formatear el prompt con los valores (devuelve string)
prompt_str = template.format(tema="recursividad", nivel="Principiante")
print(prompt_str)

# Invocar directamente (Devuelve prompt value compatible con chains)

prompt_val = template.invoke({"tema": "recursividad", "nivel": "principiante"})

#Inferencia automatica de variables
template_2 = PromptTemplate.from_template(
    "Traduce '{texto}' del {origen} al {destino}. Solo la treaduccion." 
)

# LangChain detecta automaticamente las variables : input_variables = texto, origen, destino

print(template_2.input_variables)

# Fijar una variable para toda la sesion, variables fijas
template_base = PromptTemplate(
    input_variables=["idioma", "texto"],
    template="Responde siempre en {idioma}. Texto: {texto}"
)
# Creamos la version fija con español
template_es = template_base.partial(idioma="español")

# Ahora solo pasamos el texto
prompt_es = template_es.format(texto="What is machine learning?")
print(prompt_es)


# ChatPromptTemplate - Para modelos de chat

from langchain_core.prompts import ChatPromptTemplate

# Utilizamos tuplas -> ()
chat_template = ChatPromptTemplate.from_messages([
    ("system", "Eres un asistente experto en {especialidad}. Responde de forma concisa"),
    ("human", "Pregunta: {pregunta}")
])

#Formatear
mensajes = chat_template.format_messages(
    especialidad= "Python",
    pregunta="¿Que diferencia hay entre una lista y una tupla?"
)

# mensajes en unam lista de objetos HumanMessage / SystemMessage / AIMessage
for m in mensajes:
    print(type(m).__name__, "->", m.content)
    
# Ademas, podemos añadir el historiald e conversacion con MessagesPlaceHolder
from langchain_core.prompts import MessagesPlaceholder

chat_template_hist = ChatPromptTemplate([
    ("system", "Eres un asistente expero en {especialidad}. Responde de forma concisa"),
    MessagesPlaceholder(variable_name="historial"), #Aqui se inyecta el historial
    ("human", "Pregunta: {pregunta}")
])

# Asi podemos usarlo con el llm
from load_model import llm
from langchain_core.output_parsers import StrOutputParser

# El operador | ya gestiona internamente convertir los mensajes al formato que espera el LLM
chain = chat_template_hist | llm | StrOutputParser()

# Invocamos la cadena
respuesta = chain.invoke({
    "especialidad": "Python",
    "pregunta": "¿Que diferencia hay entre una lista y una tupla?",
    "historial": []   # ← lista vacía por ahora
})

print(respuesta)