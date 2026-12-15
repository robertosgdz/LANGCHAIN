import threading

import pytest

from web_form.server import crear_servidor


@pytest.fixture
def web():
    """La aplicación web real, en un puerto libre y sin productos."""
    servidor = crear_servidor(0)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    servidor.url = f"http://127.0.0.1:{servidor.server_port}/"
    yield servidor
    servidor.shutdown()
    servidor.server_close()


@pytest.fixture
def producto():
    return {"nombre": "Camiseta Negra Roma", "precio": 19.99, "stock": 25, "categoria": "camisetas"}
