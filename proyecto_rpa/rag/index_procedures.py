"""
Indexa los workflows de procedures/ en ChromaDB.
Uso, desde proyecto_rpa:  python -m rag.index_procedures
"""
import json

from langchain_core.documents import Document

from rag.store import CHROMA_DIR, obtener_vectorstore
from shared.workflow import Workflow, cargar_workflows


def _a_documento(wf: Workflow) -> Document:
    return Document(
        id=wf.id,
        page_content=f"Título: {wf.titulo}\nDescripción: {wf.descripcion}\nTags: {', '.join(wf.tags)}",
        metadata={
            "id_workflow": wf.id,
            "titulo": wf.titulo,
            "descripcion": wf.descripcion,
            "schema": json.dumps(
                {k: p.model_dump(exclude_none=True) for k, p in wf.param_schema.items()},
                ensure_ascii=False,
            ),
        },
    )


def indexar_workflows(vectorstore=None) -> int:
    """Deja el índice igual que la carpeta: sin duplicados ni workflows ya borrados."""
    documentos = [_a_documento(wf) for wf in cargar_workflows()]
    vectorstore = vectorstore or obtener_vectorstore()
    vectorstore.reset_collection()
    if documentos:
        vectorstore.add_documents(documentos, ids=[d.id for d in documentos])
    return len(documentos)


if __name__ == "__main__":
    print(f"Indexados {indexar_workflows()} procedimientos en {CHROMA_DIR}")
