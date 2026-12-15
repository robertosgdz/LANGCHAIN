"""
Sustitución de los placeholders {{nombre}} de un workflow por los datos reales.
"""
import re

from shared.workflow import PLACEHOLDER, Workflow


def inyectar_parametros(workflow: Workflow, parametros: dict) -> Workflow:
    """
    Devuelve una copia del workflow con los valores puestos.

    Se sustituye en cada campo 'value' y no en el JSON convertido a texto, así las
    comillas o barras de un dato no pueden romper ni alterar el workflow.
    """
    def sustituir(m: re.Match) -> str:
        nombre = m.group(1)
        if nombre in parametros:
            return str(parametros[nombre])
        regla = workflow.param_schema.get(nombre)
        if regla and not regla.required:
            return ""
        raise KeyError(f"El workflow '{workflow.id}' necesita el dato '{nombre}'")

    copia = workflow.model_copy(deep=True)
    for paso in copia.steps:
        if hasattr(paso, "value"):
            paso.value = PLACEHOLDER.sub(sustituir, paso.value)
    return copia
