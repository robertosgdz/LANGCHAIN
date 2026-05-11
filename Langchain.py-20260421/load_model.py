from langchain_community.llms import LlamaCpp
from langchain_community.chat_models import ChatLlamaCpp

# NOTA SOBRE init_chat_model (por si lo veis en la documentación de LangChain):
# ----------------------------------------------------------------------------
# LangChain tiene una función "fábrica" llamada init_chat_model que se usa así:
#
#     from langchain.chat_models import init_chat_model
#     llm = init_chat_model("gpt-4o-mini", model_provider="openai")
#     llm = init_chat_model("llama3.1", model_provider="ollama")
#
# Lo que hace es, dado un nombre de modelo y un proveedor, devolverte ya
# instanciada la clase correcta (ChatOpenAI, ChatOllama, ChatAnthropic...).
# Es un atajo cómodo para no tener que importar la clase específica de cada
# proveedor y para poder cambiar de modelo cambiando solo un string.
#
# ¿Por qué NO lo usamos aquí?
# Porque init_chat_model está pensado para hablar con modelos que ya están
# corriendo en algún sitio: APIs cloud (OpenAI, Anthropic, Google...) o
# servidores locales tipo Ollama o LM Studio.
# Nosotros cargamos un archivo .gguf directamente en memoria con llama.cpp,
# y para eso no hay provider en init_chat_model. La única forma es instanciar
# ChatLlamaCpp a mano, que es lo que hacemos debajo.
#
# Regla rápida:
#   - Modelo en API (cloud o Ollama/LM Studio corriendo aparte) -> init_chat_model
#   - Modelo .gguf cargado en el propio proceso Python          -> ChatLlamaCpp
# ----------------------------------------------------------------------------

print("1. Importación OK")

# Usaré ChatLlamaCpp para asegurar la carga del modelo para una conversación tipo Chat.
# También se podría cargar con LlamaCpp (no-chat), pero ChatLlamaCpp gestiona mejor
# los roles system/human/ai y es lo que espera LangChain cuando usamos agentes o chains
# de chat.
llm = ChatLlamaCpp(
    model_path="/Users/maxi/Documents/dev/profe/qwen/qwen2.5-7b-instruct-q3_k_m.gguf",
    max_tokens=512,
    temperature=0.3,
    n_gpu_layers=-1,   # -1 = usa todas las capas en GPU. Ideal para Apple Silicon (Metal)
    n_ctx=8192,        # tamaño de la ventana de contexto en tokens
    verbose=False      # en True vemos toda la salida de llama.cpp al cargar el modelo
)
# Con stop=, podemos definir si queremos que el modelo deje de generar la respuesta
# en el momento en que aparezcan ciertas palabras. Si vemos que se pone a divagar solo,
# por ejemplo: stop=["Human:", "AI:"] hará que el modelo pare al generar "Human:" o "AI:".

print("2. Modelo cargado OK")

# IMPORTANTE: protegemos la ejecución de ejemplo dentro de if __name__ == "__main__".
# Así, cuando otros scripts hagan "from load_model import llm", no se ejecutará el
# stream de prueba; solo se ejecuta si corremos ESTE archivo directamente.
#
# Además, fíjate en la ventaja de haber hecho el objeto `llm` "intercambiable":
# si mañana quisiéramos usar OpenAI, Ollama o LM Studio, solo tendríamos que
# reescribir la línea de `llm = ...` usando init_chat_model, y el resto del
# proyecto (chains, RAG, agentes) seguiría funcionando sin tocar nada.
if __name__ == "__main__":
    for chunk in llm.stream("Explica qué es Python en tres líneas:"):
        print(chunk, end="", flush=True)
    print()
    print("\n3. Fin")