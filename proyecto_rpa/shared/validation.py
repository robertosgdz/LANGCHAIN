"""
Validación de los datos extraídos por el LLM antes de abrir el navegador.
"""
import math

from shared.workflow import Parametro


class ParametrosInvalidos(Exception):
    """Faltan datos o no cumplen el esquema. `errores` es {parametro: motivo}."""

    def __init__(self, errores: dict[str, str]):
        self.errores = errores
        super().__init__("; ".join(f"{k}: {v}" for k, v in errores.items()))


def _convertir(valor, regla: Parametro):
    if isinstance(valor, (bool, dict, list)):
        raise ValueError(f"valor no válido ({valor!r})")

    if regla.type == "string":
        return str(valor).strip()

    if regla.type == "enum":
        for opcion in regla.values:
            if opcion.casefold() == str(valor).strip().casefold():
                return opcion
        raise ValueError(f"'{valor}' no es una opción. Opciones: {', '.join(regla.values)}")

    # En español es habitual escribir 19,99
    texto = str(valor).strip().replace(",", ".")
    try:
        numero = float(texto)
    except ValueError:
        raise ValueError(f"'{valor}' no es un número") from None
    if not math.isfinite(numero):
        raise ValueError(f"'{valor}' no es un número")
    if regla.min is not None and numero < regla.min:
        raise ValueError(f"debe ser como mínimo {regla.min:g}")
    if regla.type == "integer":
        if not numero.is_integer():
            raise ValueError("debe ser un número entero")
        return int(numero)
    return numero


def validar_parametros(datos: dict, esquema: dict[str, Parametro]) -> dict:
    """Devuelve los datos convertidos a su tipo, o lanza ParametrosInvalidos con todos los fallos."""
    limpios = {}
    # Un dato de más suele indicar que se ha elegido la acción equivocada: no se ignora.
    errores = {k: "esta acción no usa ese dato" for k, v in datos.items() if k not in esquema and v is not None}
    for nombre, regla in esquema.items():
        valor = datos.get(nombre)
        if valor is None or str(valor).strip() == "":
            if regla.required:
                errores[nombre] = "falta este dato"
            continue
        try:
            limpios[nombre] = _convertir(valor, regla)
        except ValueError as e:
            errores[nombre] = str(e)
    if errores:
        raise ParametrosInvalidos(errores)
    return limpios
