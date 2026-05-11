# LCEL (LangChain Expression Language) Encadenar componentes con el operador |
# Estrctura basica de una chain
# chain = prompt | llm | output_parser
# Equivale conceptualmente a:
# resultado = output_parser( llm( prompt(input) ) )
# respuesta = chain.invoke({"variable": "valor"})

#Outpu Parsers - Convierten la respuesta cruda del LLM al formato que necesitas
from langchain_core.output_parsers import StrOutputParser
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.output_parsers import CommaSeparatedListOutputParser
# StrOutputParser: devuelve la respuesta como string limpio (el más usado)
parser_str = StrOutputParser()
# CommaSeparatedListOutputParser: convierte "a, b, c" en ["a", "b", "c"]
parser_list = CommaSeparatedListOutputParser()
# JsonOutputParser: parsea JSON de la respuesta
parser_json = JsonOutputParser()

# Esto seria el ejemplo de una chain simple -> Resumen de texto
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from load_model import llm

prompt = PromptTemplate.from_template(
    "Resume este texto en 2 frases: \n\n{texto}\n\nResumen:"
)
chain = prompt | llm | StrOutputParser()

resultado = chain.invoke({
    "texto": """Un texto es una composición de signos codificados en un sistema de escritura que forma una unidad de sentido. 
    También es una composición de caracteres imprimibles generados por un algoritmo de cifrado que, aunque no tienen sentido para cualquier persona, sí puede ser descifrado por su destinatario original."""
})
print(resultado)

llm.client.reset()  # ← limpia el KV cache antes de la siguiente llamada

# RunnablePasstrought -- Pasar datos sin transformar
from langchain_core.runnables import RunnablePassthrough

# Estructura típica en RAG:
# - "contexto" pasa por el retriever
# - "pregunta" se pasa tal cual (sin transformar)

# Creo las variables vacias, solo es para enseñar estructura
# chain = (
#     {
#         "contexto": retriever | formatear_docs,
#         "pregunta": RunnablePassthrough()
#     } 
#     | prompt_rag
#     | llm
#     | StrOutputParser()
# )
# respuesta_run = chain.invoke("Que es LangChain?")

# RunnableLambda — insertar una función Python en la chain
from langchain_core.runnables import RunnableLambda

# Creamos una funcion normald e Python
def convertir_mayus(texto: str) -> str:
    return texto.upper()

# La convertimos en un Runnable para usarla en una chain
paso_mayus = RunnableLambda(convertir_mayus)

# Insertarla en la chain
chain_lamb = prompt | llm | StrOutputParser() | paso_mayus
resultado_mayus = chain_lamb.invoke({"texto": "Python es un lenguaje interpretado."})
print(resultado_mayus)

llm.client.reset()  # ← limpia el KV cache antes de la siguiente llamada

# Podemos insertarla directamente con el operador |
chain_lamb_2 = prompt | llm | StrOutputParser() | (lambda t: t.upper())
resultado_lamb2 = chain_lamb_2.invoke({"texto": "Java es un lenguaje compilado."})
print(resultado_lamb2)

llm.client.reset()  # ← limpia el KV cache antes de la siguiente llamada

# batch() — procesar múltiples inputs
inputs = [
    {"texto": "Python es un lenguaje interpretado."},
    {"texto": "Java es un lenguaje compilado."},
    {"texto": "Rust garantiza seguridad de memoria."},
]

# Ejecuta la chain sobre todos los inputs
# resultados = chain.invoke(inputs) # un solo input
resultados = chain.batch(inputs) # lista de inputs → lista de resultados

for res in resultados:
    print(res)
    
