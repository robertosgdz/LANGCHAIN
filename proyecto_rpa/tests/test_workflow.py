import pytest
from pydantic import ValidationError

from shared.templating import inyectar_parametros
from shared.validation import ParametrosInvalidos, validar_parametros
from shared.workflow import Workflow, WorkflowNoEncontrado, cargar_workflow

ALTA = cargar_workflow("alta_producto_v1")


def test_un_id_inexistente_no_devuelve_otro_workflow():
    with pytest.raises(WorkflowNoEncontrado, match="devolucion_v1"):
        cargar_workflow("devolucion_v1")


def test_rechaza_pasos_con_el_formato_antiguo():
    datos = ALTA.model_dump()
    datos["steps"][0] = {"type": "type", "selector": "#nombre", "value": "x"}
    with pytest.raises(ValidationError):
        Workflow.model_validate(datos)


def test_exige_un_paso_final_de_confirmacion():
    datos = ALTA.model_dump()
    datos["steps"].pop()
    with pytest.raises(ValidationError, match="wait_for_text"):
        Workflow.model_validate(datos)


def test_rechaza_placeholders_sin_declarar():
    datos = ALTA.model_dump()
    datos["steps"][0]["value"] = "{{color}}"
    with pytest.raises(ValidationError, match="color"):
        Workflow.model_validate(datos)


def test_convierte_los_datos_a_su_tipo():
    datos = {"nombre": " Polo ", "precio": "19,99", "stock": "25", "categoria": "Camisetas"}
    assert validar_parametros(datos, ALTA.param_schema) == {
        "nombre": "Polo", "precio": 19.99, "stock": 25, "categoria": "camisetas",
    }


@pytest.mark.parametrize("campo, valor", [
    ("nombre", None), ("nombre", "  "), ("precio", -5), ("precio", "caro"), ("precio", "nan"),
    ("stock", 2.5), ("stock", True), ("categoria", "zapatos"),
])
def test_rechaza_datos_no_validos(producto, campo, valor):
    with pytest.raises(ParametrosInvalidos) as e:
        validar_parametros({**producto, campo: valor}, ALTA.param_schema)
    assert list(e.value.errores) == [campo]


def test_un_dato_que_no_corresponde_a_la_accion_la_bloquea():
    # "da de baja X" → "no, mejor deja su stock en 2": no debe acabar en una baja
    baja = cargar_workflow("baja_producto_v1")
    with pytest.raises(ParametrosInvalidos, match="stock"):
        validar_parametros({"nombre": "Polo", "stock": 2}, baja.param_schema)


@pytest.mark.parametrize("nombre", ['Camiseta "Roma"', r"C:\nuevo", "{{precio}}"])
def test_los_caracteres_especiales_llegan_intactos(producto, nombre):
    resultado = inyectar_parametros(ALTA, {**producto, "nombre": nombre})
    assert resultado.steps[0].value == nombre
    assert ALTA.steps[0].value == "{{nombre}}", "no debe modificar el original"
