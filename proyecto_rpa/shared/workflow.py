"""
Contrato de los workflows: qué campos tienen, qué pasos admiten y cómo se cargan.

El recorder genera este formato y el ejecutor lo consume. Al validarlo aquí, un
workflow incompatible falla al cargarse en lugar de ejecutarse a medias.
"""
import json
import re
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

PROCEDURES_DIR = Path(__file__).resolve().parent.parent / "procedures"
PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class WorkflowNoEncontrado(Exception):
    """No existe ningún workflow con el id pedido."""


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Target(_Estricto):
    by: Literal["css"] = "css"
    value: str = Field(min_length=1)


class PasoWait(_Estricto):
    type: Literal["wait"]
    ms: int = Field(ge=0, le=60_000)


class PasoClick(_Estricto):
    type: Literal["click"]
    target: Target


class PasoType(_Estricto):
    type: Literal["type"]
    target: Target
    value: str


class PasoSelect(_Estricto):
    type: Literal["select"]
    target: Target
    value: str


class PasoWaitForText(_Estricto):
    type: Literal["wait_for_text"]
    target: Target
    contains: str = Field(min_length=1)


Paso = Annotated[
    Union[PasoWait, PasoClick, PasoType, PasoSelect, PasoWaitForText],
    Field(discriminator="type"),
]


class Parametro(_Estricto):
    type: Literal["string", "float", "integer", "enum"]
    description: str = ""
    required: bool = True
    min: float | None = None
    values: list[str] | None = None

    @model_validator(mode="after")
    def _enum_con_valores(self):
        if self.type == "enum" and not self.values:
            raise ValueError("un parámetro 'enum' necesita la lista 'values'")
        return self


class Workflow(_Estricto):
    id: str = Field(min_length=1)
    titulo: str
    descripcion: str
    app: str
    url: str
    tags: list[str] = []
    param_schema: dict[str, Parametro]
    steps: list[Paso] = Field(min_length=1)

    @model_validator(mode="after")
    def _termina_confirmando(self):
        # Sin esta comprobación final no hay forma de saber si la acción funcionó.
        if not isinstance(self.steps[-1], PasoWaitForText):
            raise ValueError("el último paso debe ser 'wait_for_text' para confirmar el resultado")
        return self

    @model_validator(mode="after")
    def _placeholders_declarados(self):
        usados = {n for p in self.steps for n in PLACEHOLDER.findall(getattr(p, "value", ""))}
        if desconocidos := usados - self.param_schema.keys():
            raise ValueError(f"los pasos usan datos que no están en param_schema: {sorted(desconocidos)}")
        return self


def cargar_workflows(directorio: Path | None = None) -> list[Workflow]:
    directorio = directorio or PROCEDURES_DIR
    workflows: dict[str, Workflow] = {}
    for ruta in sorted(directorio.glob("*.json")):
        try:
            wf = Workflow.model_validate(json.loads(ruta.read_text(encoding="utf-8")))
        except ValueError as e:
            raise ValueError(f"Workflow no válido en {ruta.name}: {e}") from e
        if wf.id in workflows:
            raise ValueError(f"El id '{wf.id}' está repetido en {ruta.name}")
        workflows[wf.id] = wf
    return list(workflows.values())


def cargar_workflow(id_workflow: str, directorio: Path | None = None) -> Workflow:
    """Busca por id exacto. Nunca devuelve otro workflow 'parecido'."""
    disponibles = cargar_workflows(directorio)
    for wf in disponibles:
        if wf.id == id_workflow:
            return wf
    ids = ", ".join(wf.id for wf in disponibles) or "ninguno"
    raise WorkflowNoEncontrado(f"No existe el procedimiento '{id_workflow}'. Disponibles: {ids}.")
