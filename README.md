# Práctica RPA + RAG + LangChain / LangGraph

Este proyecto es un Agente Autónomo orquestador construido con **LangGraph**. Recibe peticiones en lenguaje natural del usuario, consulta una base de datos vectorial (ChromaDB) para buscar el procedimiento adecuado, extrae los parámetros necesarios y ejecuta una automatización web (RPA con Selenium) sobre un formulario de ejemplo.

## 1. Instrucciones de Instalación y Arranque

### Requisitos previos
- Python 3.11 o superior.
- LM Studio (con un modelo local como Qwen2.5-7B-Instruct o Llama-3.1-8B-Instruct) ejecutándose en `http://localhost:1234/v1`.
- Navegador Google Chrome instalado.

### Instalación de dependencias
Abre una terminal en la raíz del proyecto e instala las librerías necesarias:
```bash
pip install -r requirements.txt
```
*(Asegúrate de que `langchain`, `langgraph`, `selenium`, `chromadb` y `fastapi` están incluidos en tus dependencias).*

### Arranque del proyecto (3 comandos)

Para que el proyecto funcione al completo, necesitas levantar 3 terminales distintas:

**Terminal 1: El servidor web local (Formulario)**
```bash
python webform/server.py
```
*(Esto levantará el formulario en http://localhost:8080)*

**Terminal 2: La Base de Datos Vectorial (Solo la primera vez)**
```bash
python rag/index_procedures.py
```
*(Este script leerá el archivo `alta_producto_v1.workflow.json` de la carpeta `procedures` y lo indexará en ChromaDB).*

**Terminal 3: La API del Agente LangGraph**
```bash
python api.py
```
*(Levanta el backend en http://0.0.0.0:8000 para que la interfaz MAUI pueda conectarse).*

Una vez que los servidores estén corriendo, puedes abrir la solución de MAUI/Blazor y empezar a chatear con el Agente.

---

## 2. Diagrama de la Arquitectura (Agente + Tools)

El proyecto sigue una arquitectura reactiva donde el Agente actúa como cerebro central, decidiendo qué herramientas usar y en qué orden.

```text
 ┌─────────────────┐         ┌──────────────────────────┐
 │ Usuario (MAUI)  │ ──────► │ LLM (LM Studio / Qwen2)  │
 └─────────────────┘         └────────────┬─────────────┘
                                          │ LangGraph (MemorySaver)
                                          ▼
                         ┌─────────────────────────────────┐
                         │      AGENTE ORQUESTADOR         │
                         └───────┬───────────────┬─────────┘
                                 │               │
                 ┌───────────────▼┐             ┌▼────────────────┐
                 │ TOOL:          │             │ TOOL:           │
                 │ search_        │             │ run_workflow    │
                 │ procedures     │             └────────┬────────┘
                 └───────┬────────┘                      │
                         │                               │ (Internamente llama a)
                 ┌───────▼────────┐             ┌────────▼────────┐
                 │ ChromaDB       │             │ TOOL:           │
                 │ (RAG)          │             │ extract_        │
                 └────────────────┘             │ parameters      │
                                                └────────┬────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │ Runner RPA      │
                                                │ (Selenium)      │
                                                └─────────────────┘
```

**Descripción de las Tools:**
1. **`search_procedures`**: Puerta de entrada al RAG. Recibe la intención del usuario y devuelve el ID y el esquema (`param_schema`) del JSON correspondiente en ChromaDB.
2. **`run_workflow`**: Tool principal de ejecución. Recibe el ID y la frase original.
3. **`extract_parameters`** *(Tool interna)*: Es llamada por `run_workflow` para extraer un JSON plano estricto usando el LLM.
4. **`list_procedures`**: Tool auxiliar que el Agente invoca si la petición inicial es completamente ambigua.

---

## 3. Justificación: ¿Por qué LangGraph en lugar de LangChain Agent? (Mejora 9 implementada)

Para este proyecto, se ha implementado la mejora obligatoria sustituyendo `create_agent` (LangChain clásico) por `create_react_agent` de **LangGraph**.

**Motivos técnicos de la elección:**
1. **Gestión del Estado (Stateful):** LangGraph permite gestionar el estado de la conversación como un grafo. Con `MemorySaver` de LangGraph, la memoria no es un simple array de strings anexado a un prompt (como en las Chains lineales), sino un control real de turnos (Thread ID). Esto permite al Agente "pausar" su ejecución, preguntar al usuario los datos que faltan, y retomar la ejecución exactamente donde lo dejó sin alucinar.
2. **Robustez ante fallos (Loops controlados):** A diferencia de las cadenas estrictamente lineales de LangChain, LangGraph permite al Agente entrar en bucles de corrección. Si una tool devuelve un error (por ejemplo, si el LLM extrajo mal el esquema), el agente lee el error y reintenta usar la tool con parámetros diferentes.
3. **Flujos No Lineales:** Un sistema RPA completo requiere flexibilidad. Si el usuario pide algo ambiguo, el agente debe poder desviarse hacia la tool `list_procedures`, o detenerse por completo para pedir información al usuario antes de lanzar la automatización. El paradigma de Nodos y Edges de LangGraph es la herramienta perfecta para orquestar estas decisiones dinámicas.
