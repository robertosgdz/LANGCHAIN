"""
API que conecta la interfaz con el agente.
Uso, desde proyecto_rpa:  python api.py
"""
import json
import logging
import queue
import threading
from functools import lru_cache

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import APIConnectionError
from pydantic import BaseModel, Field

from agent.graph import Conversaciones

log = logging.getLogger("rpa.api")

SIN_MODELO = "No hay conexión con el modelo. ¿Está arrancado el servidor de LM Studio?"

app = FastAPI(title="RPA Agent API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatRequest(BaseModel):
    mensaje: str = Field(min_length=1)
    thread_id: str = "sesion_1"


class Paso(BaseModel):
    id: str
    tool: str
    args: dict
    resultado: str | None


class Confirmacion(BaseModel):
    id: str
    titulo: str
    parametros: dict
    etiquetas: dict[str, str]


class Ejecucion(BaseModel):
    ok: bool
    accion: str
    datos: dict
    mensaje: str
    workflow: str = ""
    duracion_s: float = 0.0


class ChatResponse(BaseModel):
    respuesta: str  # todo en un texto: resultados, mensaje del modelo y confirmación
    texto: str      # solo el mensaje del modelo
    pasos: list[Paso]
    confirmacion: Confirmacion | None
    ejecuciones: list[Ejecucion]


@lru_cache(maxsize=1)
def obtener_conversaciones() -> Conversaciones:
    return Conversaciones()


# 'def' y no 'async def': el agente bloquea mientras trabaja, y así FastAPI lo
# ejecuta en otro hilo y la API sigue respondiendo.
@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, conversaciones: Conversaciones = Depends(obtener_conversaciones)):
    """
    Envía un mensaje al agente. Si la respuesta trae 'confirmacion', la acción aún no se ha
    hecho: el siguiente mensaje la acepta ("sí"), la cancela ("no") o la corrige.
    """
    try:
        turno = conversaciones.enviar(req.mensaje, req.thread_id)
    except APIConnectionError:
        raise HTTPException(503, SIN_MODELO)
    return ChatResponse.model_validate(turno, from_attributes=True)


@app.post("/chat/stream")
def chat_en_directo(req: ChatRequest, conversaciones: Conversaciones = Depends(obtener_conversaciones)):
    """
    Igual que /chat, pero envía los pasos según ocurren. Cada línea es un JSON con 'tipo':
    'paso' (dos veces: al empezar y al terminar), y al final 'respuesta' o 'error'.
    """
    eventos: queue.Queue[dict | None] = queue.Queue()

    # En un hilo aparte: si el cliente se desconecta, el turno termina igualmente y la
    # conversación no se queda a medias.
    def trabajar():
        try:
            turno = conversaciones.enviar(
                req.mensaje, req.thread_id, lambda paso: eventos.put({"tipo": "paso", "paso": paso})
            )
            respuesta = ChatResponse.model_validate(turno, from_attributes=True)
            eventos.put({"tipo": "respuesta", "respuesta": respuesta.model_dump()})
        except APIConnectionError:
            eventos.put({"tipo": "error", "detalle": SIN_MODELO})
        except Exception as e:
            log.exception("Fallo al atender un mensaje")
            eventos.put({"tipo": "error", "detalle": f"Fallo inesperado: {e}"})
        finally:
            eventos.put(None)

    def lineas():
        while (evento := eventos.get()) is not None:
            yield json.dumps(evento, ensure_ascii=False) + "\n"

    threading.Thread(target=trabajar, daemon=True).start()
    return StreamingResponse(lineas(), media_type="application/x-ndjson")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
    uvicorn.run(app, host="127.0.0.1", port=8000)
