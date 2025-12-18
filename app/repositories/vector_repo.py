# Repositorio de vectores (ChromaDB)
# Base de datos vectorial persistente para embeddings.

import chromadb
# Cliente persistente (guarda en disco)
client = chromadb.PersistentClient(path="./chroma_rag_db")
# Colección donde se almacenan los embeddings
collection = client.get_or_create_collection(name="rag_docs")