# Práctica RPA + RAG + LangChain / LangGraph

Agente que recibe peticiones en lenguaje natural ("da de alta una Camiseta Negra Roma a 19,99, 25 unidades") y las realiza en una aplicación web. Busca el procedimiento grabado que corresponde, extrae los datos, los valida y lo reproduce en un navegador real. Todo funciona en local.

Sabe dar de alta productos, actualizar su stock y darlos de baja. Antes de hacer nada muestra los datos y pide confirmación, y el resultado de cada acción se comprueba en pantalla.

![App de chat: petición, corrección del precio, confirmación y resultado comprobado](proyecto_rpa/docs/app.png)

## 1. Instalación

Requisitos:
- Python 3.11 o superior.
- LM Studio con un modelo que soporte *tool calling* y su servidor activo en `http://localhost:1234/v1`. Probado con `qwen2.5-7b-instruct-1m` y 8192 tokens de contexto.

- Para la app de escritorio: Windows, .NET 9 y la carga de trabajo de .NET MAUI (incluida en Visual Studio 2022).

Todos los comandos se ejecutan desde la carpeta `proyecto_rpa`:

```bash
cd proyecto_rpa
pip install -r requirements.txt
playwright install chromium
python -m rag.index_procedures
```

El último comando indexa los workflows de `procedures/`. Hay que repetirlo cuando se añadan o cambien.

## 2. Arranque

Terminal 1, la aplicación web (http://localhost:8090/index.html). Los productos se guardan en memoria:
```bash
python web_form/server.py
```

Terminal 2, la API del agente (http://localhost:8000/docs):
```bash
python api.py
```

Terminal 3, la app de escritorio. También se puede abrir `maui/AgenteRpa.sln` en Visual Studio y pulsar F5:
```bash
dotnet run --project maui/AgenteRpa
```

Para hablar con el agente desde la consola, sin la API ni la app:
```bash
python app.py "Da de alta una Camiseta Negra Roma a 19,99, 25 unidades, camisetas"
```

| Variable | Por defecto | Para qué sirve |
|---|---|---|
| `RPA_HEADLESS` | `1` | Con `0` se ve el navegador mientras trabaja |
| `RPA_SLOW_MO` | `0` | Pausa en milisegundos entre acciones |
| `RPA_BASE_URL` | la del procedimiento | Dirección de la web, por ejemplo `http://localhost:8091/` |
| `OPENAI_BASE_URL` | `http://localhost:1234/v1` | Servidor del modelo |
| `LLM_MODEL` | `local-model` | Nombre del modelo |
| `EMBEDDINGS_MODEL` | `paraphrase-multilingual-MiniLM-L12-v2` | Modelo de la búsqueda. Hay que reindexar al cambiarlo |

## 3. Arquitectura

```text
 App MAUI ──► API (FastAPI) ──► Grafo (LangGraph) ──► Robot (Playwright) ──► Aplicación web
                                  │          │
                                  ▼          ▼
                          LLM (LM Studio)  ChromaDB
```

El agente es un grafo propio (`agent/graph.py`):

```mermaid
graph TD
    inicio([inicio]) --> agente
    agente -- otras tools --> consultar
    consultar --> agente
    agente -- run_workflow --> validar
    validar -- datos incorrectos --> agente
    validar -- datos correctos --> confirmar
    confirmar -- cancela o corrige --> agente
    confirmar -- acepta --> ejecutar
    ejecutar -- resultado --> agente
    agente -- respuesta --> fin([fin])
```

| Tool | Qué hace |
|---|---|
| `search_procedures` | Busca en ChromaDB los procedimientos más parecidos, con su puntuación y su esquema |
| `extract_parameters` | Extrae de la petición los datos que pide el esquema y marca los que faltan |
| `list_procedures` | Lista lo que sabe hacer, para peticiones ambiguas |
| `run_workflow` | Reproduce el procedimiento en el navegador y devuelve si se ha confirmado |

El modelo decide qué tools usar y en qué orden. El grafo intercepta `run_workflow` para garantizar lo que no debe depender del modelo.

### API

`POST /chat` devuelve la respuesta, los pasos del agente, la acción pendiente de confirmar (`confirmacion`) y el resultado real del robot (`ejecuciones`). Con una confirmación pendiente, el siguiente mensaje la acepta ("sí"), la cancela ("no") o la corrige ("sí, pero a 15 euros").

`POST /chat/stream` hace lo mismo, pero envía cada paso en cuanto ocurre (un JSON por línea). Es el que usa la app.

### App de escritorio

MAUI Blazor con MVVM, en `maui/AgenteRpa`:

| Carpeta | Responsabilidad |
|---|---|
| `Models/` | Contrato con la API y mensajes de la conversación |
| `Services/` | `AgenteService` habla con la API; el resto solo conoce `IAgenteService` |
| `ViewModels/` | `ChatViewModel`: estado y comandos del chat, sin saber nada de la interfaz ni de HTTP |
| `Components/` | Vistas Blazor: solo muestran el ViewModel y ejecutan sus comandos |

Enseña en directo los pasos del agente, y cada uno se despliega para ver la tool, los datos enviados y el resultado.

## 4. Grabar un procedimiento

- **Desde la web:** el panel *Recorder* de cada página (Start, Stop, Download JSON). El archivo se guarda en `procedures/`.
- **Desde Python:** `python recorder.py stock.html` abre un navegador, graba lo que se haga y guarda el procedimiento.

Ambos usan `web_form/recorder.js`, que deduce el esquema de datos de los campos del formulario.

## 5. Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Usan el formulario real en Chromium y un LLM simulado, así que no necesitan LM Studio.

### Pruebas con un modelo real

Con Qwen2.5-7B aparecieron fallos que un LLM simulado no muestra, y que se resolvieron en el grafo y no solo con instrucciones:

| Qué hacía el modelo | Cómo se evita |
|---|---|
| Tras "sí, pero a 22 euros", decir que ya estaba registrado sin ejecutar nada | Después de una corrección, el grafo le obliga a llamar a una tool |
| Tras "no, mejor deja su stock en 2", insistir en la baja añadiéndole el stock | Un dato que la acción no usa la bloquea |
| No saber a qué se refiere "pon su stock a 40" | La extracción recibe también la conversación |
| Contar acciones que no se habían hecho | Cada respuesta empieza con el resultado real del robot |

## 6. ¿Por qué LangGraph y no `create_agent`?

`create_agent` de LangChain resuelve bien el bucle "el modelo llama a una tool y lee el resultado". Aquí no basta, porque las acciones modifican datos:

- **Validación obligatoria:** con un agente prefabricado, revisar los datos depende de que el modelo siga las instrucciones. Como nodo del grafo, ocurre siempre.
- **Confirmación real:** `interrupt()` detiene el grafo, guarda su estado y lo reanuda en ese punto cuando el usuario responde, aunque sea en otra petición a la API.
- **Lo que se confirma es lo que se ejecuta:** los datos validados se guardan en el estado y el nodo `ejecutar` usa esos, no los que vuelva a escribir el modelo.
- **Memoria por conversación:** cada `thread_id` conserva su historial, así que se puede decir "ahora da de baja ese mismo producto".
