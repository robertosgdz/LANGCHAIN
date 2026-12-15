"""
Aplicación web de ejemplo sobre la que trabaja el robot: alta, stock y baja de productos.
Uso, desde proyecto_rpa:  python web_form/server.py [puerto]

Los productos se guardan en memoria: al reiniciar el servidor se empieza de cero.
"""
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = 8090
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
CATEGORIAS = {"camisetas", "sudaderas", "pantalones", "accesorios"}


class ErrorDeNegocio(Exception):
    """Operación rechazada, con un mensaje para el usuario."""


class Almacen:
    def __init__(self):
        self._productos: dict[str, dict] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _clave(datos: dict) -> str:
        nombre = str(datos.get("nombre", "")).strip()
        if not nombre:
            raise ErrorDeNegocio("Falta el nombre del producto")
        return nombre.casefold()

    @staticmethod
    def _numero(datos: dict, campo: str, tipo):
        try:
            valor = tipo(datos[campo])
        except (KeyError, TypeError, ValueError):
            raise ErrorDeNegocio(f"El campo {campo} no es válido") from None
        if not 0 <= valor < float("inf"):
            raise ErrorDeNegocio(f"El campo {campo} no puede ser negativo")
        return valor

    def _existente(self, clave: str, datos: dict) -> dict:
        if clave not in self._productos:
            raise ErrorDeNegocio(f"No existe ningún producto llamado {datos['nombre']}")
        return self._productos[clave]

    def listar(self) -> list[dict]:
        with self._lock:
            return list(self._productos.values())

    def alta(self, datos: dict) -> str:
        clave = self._clave(datos)
        producto = {
            "nombre": str(datos["nombre"]).strip(),
            "precio": self._numero(datos, "precio", float),
            "stock": self._numero(datos, "stock", int),
            "categoria": datos.get("categoria"),
        }
        if producto["categoria"] not in CATEGORIAS:
            raise ErrorDeNegocio("La categoría no es válida")
        with self._lock:
            if clave in self._productos:
                raise ErrorDeNegocio(f"Ya existe un producto llamado {producto['nombre']}")
            self._productos[clave] = producto
        return "Producto Guardado correctamente"

    def stock(self, datos: dict) -> str:
        clave, unidades = self._clave(datos), self._numero(datos, "stock", int)
        with self._lock:
            self._existente(clave, datos)["stock"] = unidades
        return "Stock Actualizado correctamente"

    def baja(self, datos: dict) -> str:
        clave = self._clave(datos)
        with self._lock:
            self._existente(clave, datos)
            del self._productos[clave]
        return "Producto Eliminado correctamente"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def _responder(self, codigo: int, datos) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path == "/api/productos":
            self._responder(200, self.server.almacen.listar())
        else:
            super().do_GET()

    def do_POST(self):
        almacen = self.server.almacen
        accion = {"/api/alta": almacen.alta, "/api/stock": almacen.stock, "/api/baja": almacen.baja}.get(self.path)
        if not accion:
            return self._responder(404, {"mensaje": "No existe esa operación"})
        try:
            datos = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if not isinstance(datos, dict):
                raise ErrorDeNegocio("Se esperaba un objeto JSON")
            self._responder(200, {"mensaje": accion(datos)})
        except ErrorDeNegocio as e:
            self._responder(409, {"mensaje": str(e)})
        except ValueError:
            self._responder(400, {"mensaje": "JSON no válido"})

    def log_message(self, format, *args):
        print(f"[WebForm] {args[0]}")


class Servidor(ThreadingHTTPServer):
    # En Windows, reutilizar el puerto permitiría tener dos servidores a la vez
    # en el mismo, y no se sabría cuál de ellos responde.
    allow_reuse_address = os.name != "nt"


def crear_servidor(puerto: int) -> Servidor:
    servidor = Servidor(("127.0.0.1", puerto), Handler)
    servidor.almacen = Almacen()
    return servidor


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    try:
        servidor = crear_servidor(puerto)
    except OSError:
        sys.exit(f"El puerto {puerto} ya está en uso. Cierra el otro servidor o indica otro puerto.")
    with servidor as httpd:
        print(f"Formulario disponible en http://localhost:{puerto}/index.html")
        print("  Pulsa Ctrl+C para detener el servidor.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")


if __name__ == "__main__":
    main()
