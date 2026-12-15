"""
Chat con el agente desde la consola. Muestra qué tools usa en cada turno.
Uso, desde proyecto_rpa:  python app.py ["mensaje inicial"]
"""
import logging
import sys
import uuid

from openai import APIConnectionError

from agent.graph import Conversaciones


def main() -> None:
    for salida in (sys.stdout, sys.stderr):
        salida.reconfigure(errors="replace")
    logging.basicConfig(level=logging.WARNING, format="   [%(name)s] %(message)s")
    logging.getLogger("rpa").setLevel(logging.INFO)

    conversaciones, thread_id = Conversaciones(), uuid.uuid4().hex
    mensaje = " ".join(sys.argv[1:])
    print("Escribe 'salir' para terminar.")
    while True:
        try:
            mensaje = mensaje or input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if mensaje.casefold() == "salir":
            break
        if mensaje:
            try:
                print(f"\nAgente: {conversaciones.enviar(mensaje, thread_id).respuesta}")
            except APIConnectionError:
                print("\nNo hay conexión con el modelo. ¿Está arrancado el servidor de LM Studio?")
        mensaje = ""


if __name__ == "__main__":
    main()
