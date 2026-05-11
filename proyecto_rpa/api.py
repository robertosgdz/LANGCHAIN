"""
Punto de entrada de FastAPI para conectar MAUI/Blazor con el Agente LangGraph.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from agent.graph import chatear_con_agente

app = FastAPI(title="RPA Agent API")

# --- SOLUCIÓN AL ERROR DE CORS EN SWAGGER Y MAUI ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite peticiones desde cualquier sitio (Swagger, MAUI, etc.)
    allow_credentials=True,
    allow_methods=["*"],  # Permite GET, POST, OPTIONS, etc.
    allow_headers=["*"],  # Permite todos los headers
)
# ---------------------------------------------------

class ChatRequest(BaseModel):
    mensaje: str
    thread_id: str = "sesion_1"

class ChatResponse(BaseModel):
    respuesta: str

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    print(f"\n[API] Recibido mensaje de {req.thread_id}: {req.mensaje}")
    
    # Llamamos al agente LangGraph
    respuesta_agente = chatear_con_agente(req.mensaje, req.thread_id)
    
    print(f"[API] Respuesta del agente: {respuesta_agente}")
    return ChatResponse(respuesta=respuesta_agente)

if __name__ == "__main__":
    print("Iniciando API del Agente en http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)