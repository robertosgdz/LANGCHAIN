"""
Acceso único a ChromaDB, compartido por el indexador y las tools del agente.
"""
import os
from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

CHROMA_DIR = Path(__file__).resolve().parent / "chroma_db"
MODELO_EMBEDDINGS = os.getenv("EMBEDDINGS_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")


@lru_cache(maxsize=1)
def obtener_vectorstore() -> Chroma:
    # Se carga al usarlo por primera vez: así importar el módulo es inmediato.
    return Chroma(
        collection_name="procedimientos",
        persist_directory=str(CHROMA_DIR),
        embedding_function=HuggingFaceEmbeddings(model_name=MODELO_EMBEDDINGS),
        collection_metadata={"hnsw:space": "cosine"},
    )
