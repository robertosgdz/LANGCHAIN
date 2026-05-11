# Ya hemos montado un RAG con AnythingLLM, ahora toca hacerlo con LangChain
# Lo primero, y casi mas importante en un RAG, los documentos. Vamos a cargarlos.
from langchain_community.document_loaders import TextLoader
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.document_loaders import DirectoryLoader
from langchain_community.document_loaders import CSVLoader
from langchain_community.document_loaders import WebBaseLoader
# Tenemos muchos mas loades, vamos a usar los tipicos
from pathlib import Path
print("1.- CARGA DE DOCUMENTOS")
# Defino rutas
ruta_docs = Path(__file__).resolve().parent.parent / "docs"
ruta_txt = ruta_docs / "texto.txt"
ruta_pdf = ruta_docs / "manual.pdf"
ruta_con_txts = ruta_docs / "txts/"
ruta_web = "https://python.org/doc"


# Cargar un archivo txt
txt_loader = TextLoader(str(ruta_txt), encoding="utf-8")
# Cargar un PDF (requiere instalar pypdf)
pdf_loader = PyPDFLoader(str(ruta_pdf))
# Cargar tdos los txt de un directorio (valdria paar pdfs o cualqueir cosa)
dir_loader = DirectoryLoader(str(ruta_con_txts), glob="*.txt", loader_cls=TextLoader)
# Cargar una pagina web (requiere instalar pip install beautifulsoup4 para parsear html y lxml)
web_loader = WebBaseLoader(str(ruta_web))

# Todos los loaders se usan igual
# documents = loader.load() # Devuelve una lsita de documentos
# Asi cargamos todos los documentos

documents = []
documents.extend(txt_loader.load())
documents.extend(pdf_loader.load())
documents.extend(dir_loader.load())
documents.extend(web_loader.load())

# Cada document tiene:
print(documents[0].page_content) # texto del documento
print(documents[0].metadata) # dict con fuentes, pagina, etc

# Como sabeis, el archivo no se utiliza completo, si no que se divide en chunks, vamos a ello
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_text_splitters import CharacterTextSplitter

print("2.- CHUNKERIZACION")
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500, # Maximo de caracteres por chunck
    chunk_overlap=50, # Solapamiento para no perdr contexto en los cortes
    separators=["\n\n", "\n", ". ", " ", ""], # orden de preferencia para cortar
)
chunks = splitter.split_documents(documents)
# chunks es una lista de Document, cada uno con <= 500 caracteres
print(chunks[0])

# Perfecto! Ya tenemos los chunks, ¿Ahora que toca? CONVERTIR EL TEXTO A VECTORES
# Embedding, recordemos esa palabra
from langchain_huggingface import HuggingFaceEmbeddings
# Modelo local de embeddings (descarga ~90 MB la primera v
print("3.- EMBEDDINGS")
# Modelo local de embeddings (descarga 90MB la primera vez), debemos instalar pip install setntece-transformers
embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
)

# Ejemlo de uso manual (normalmente lo gestiona el VectorStore)
vector = embedding_model.embed_query("¿Que es Python?")
print("Dimension del vector:")
print(len(vector)) # Dimension del vector

# Como heanticipado ates, necesitamos la Base de datos vetorial, Usaremos Chroma, la base por defecto de LangChain 
# (guarda embedding en disco)
print()
print("4.- VectorStore. Chroma")
from langchain_chroma import Chroma

# Creamos la base e indexamos chunks
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embedding_model,
    persist_directory="./chroma_db" # guarda en disco
)

# Cargar una bbdd ya creada en una sesion posterior

vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embedding_model
)

# Busqueda manual de chunks mas similares
resultados = vectorstore.similarity_search_with_score("¿Que es un texto?", k=3) # k es los documentos parecidos, usamos with score 
for i , (doc, score) in enumerate(resultados, start=1): # Utilizamos enumerate para mostrar el orde, podemos hacer un for normal que itere resultados
    print(f"Resultado {i}:")
    print(score, doc.page_content) # Con score sacamos la similitud/distancia

print()
print("5.- RETRIEVER")
# Ahora del RAG, nos faltaria el Retriever, que es el buscador semantico, vamos con el
retriever = vectorstore.as_retriever(
    search_type="similarity", # o nmr (diversidad maxima)
    search_kwargs={"k": 3} # devuelve los 3 chunks mas relevantes
)
# Podemos usar el retriever directamente
docs = retriever.invoke("¿Que es LangChain?") # devuelve lista de Document

print(docs)

# AHORA que tenemos las bases, vamos a armar la chain de rag completa
print()
print("6.- RAG COMPLETA")
print()
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from load_model import llm

prompt_rag = PromptTemplate.from_template("""
Responde la pregunta ÚNICAMENTE con la informacion del contexto.
Si no está en el contexto, di que no lo sabes.
                                          
Contexto:
{contexto}
                                          
Pregunta: {query}

Respuesta:""")

# Esta función recibe una lista de documentos recuperados
# y une su contenido en un único texto grande separado por líneas
def formatear_docs(docs):
    return "\n\n---\n\n".join(doc.page_content for doc in docs)

chain_rag = (
    {
        # "contexto" se construye así:
        # 1) entra la pregunta del usuario
        # 2) retriever busca los chunks más parecidos a esa pregunta
        # 3) esos documentos recuperados se pasan a formatear_docs
        # 4) el resultado final es un único texto con el contexto
        "contexto": retriever | formatear_docs,

        # RunnablePassthrough() hace que la entrada pase tal cual
        # Es decir, la pregunta del usuario no se transforma:
        # entra "¿Qué es Python?" y sale "¿Qué es Python?"
        "query": RunnablePassthrough()
    }

    # Con ese diccionario ya construido:
    # {"contexto": "...", "query": "..."}
    # se rellenan los huecos del prompt
    | prompt_rag

    # El prompt final se manda al modelo
    | llm

    # La respuesta del modelo se convierte a string normal
    | StrOutputParser()
)
respuesta = chain_rag.invoke("¿Que es LangChain?") # Esta es la pregunta que va entrando a traves de toda la chain, por eso retriever la recibe
print(respuesta)