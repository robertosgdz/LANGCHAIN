"""
Utilidad para reemplazar los placeholders del workflow con los datos reales.
"""
import json

def inyectar_parametros(workflow_json: dict, parametros: dict) -> dict:
    # Convierto el dict a string para reemplazar todo de golpe de forma segura
    workflow_str = json.dumps(workflow_json, ensure_ascii=False)
    
    # Itero sobre las variables que el LLM ha extraído y sustituyo
    for llave, valor in parametros.items():
        # Busco el patrón {{llave}} y lo cambio por el valor
        placeholder = f"{{{{{llave}}}}}"
        # Aseguro que el valor se convierta a string sin inyectar comillas extrañas
        workflow_str = workflow_str.replace(placeholder, str(valor))
        
    return json.loads(workflow_str)