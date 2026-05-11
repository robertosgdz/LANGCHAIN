"""
Motor RAG para indexar los workflows JSON en ChromaDB.
"""
import os
import json
from pathlib import Path
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

def indexar_workflows():
    # 1. Preparo las rutas absolutas para que no falle nunca
    base_dir = Path(__file__).resolve().parent.parent
    procedures_dir = base_dir / "procedures"
    chroma_dir = base_dir / "rag" / "chroma_db"

    # 2. Inicializo el modelo de embeddings local que recomendó el profesor
    print("Cargando modelo de embeddings (all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

    # 3. Leo todos los JSON de la carpeta procedures
    documents = []
    
    if not procedures_dir.exists():
        print(f"❌ Error: No existe la carpeta {procedures_dir}")
        return
        
    archivos_json = list(procedures_dir.glob("*.json"))
    if not archivos_json:
        print(f"❌ Error: No se encontraron workflows (.json) en {procedures_dir}")
        return
        
    for file_path in archivos_json:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                workflow = json.load(f)
                
                # Construyo el texto que el RAG va a analizar semánticamente
                contenido_texto = (
                    f"Título: {workflow.get('titulo', 'Sin título')}\n"
                    f"Descripción: {workflow.get('descripcion', '')}\n"
                    f"Tags: {', '.join(workflow.get('tags', []))}\n"
                )
                
                # Guardo el JSON entero en los metadatos para poder recuperarlo luego en las tools
                doc = Document(
                    page_content=contenido_texto,
                    metadata={
                        "id_workflow": str(workflow.get("id")), 
                        "schema": json.dumps(workflow.get("param_schema", {}))
                    }
                )
                documents.append(doc)
                print(f"✅ Leído workflow: {workflow.get('id')} desde {file_path.name}")
        except Exception as e:
            print(f"⚠️ Error leyendo {file_path.name}: {e}")

    if not documents:
        print("No se pudo extraer información válida de los JSON.")
        return

    # 4. Guardo en ChromaDB
    print(f"Indexando {len(documents)} documentos en ChromaDB...")
    
    # Creamos o sobreescribimos la base de datos vectorial
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=str(chroma_dir)
    )
    
    print(f"🎉 ¡Indexación completada! Los datos se han guardado en {chroma_dir}")

if __name__ == "__main__":
    indexar_workflows()