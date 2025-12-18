# Repositorio de documentos en memoria.
# Almacena los documentos cargados durante la sesión.

from typing import Dict

# Base de datos en memoria (se pierde al reiniciar)
DOCUMENTS_DB: Dict[str, Dict] = {}
# agregar un documento
def add_document(document_id: str, title: str, content: str):
    """Agrega un documento al repositorio."""
    DOCUMENTS_DB[document_id] = {
        "title": title,
        "content": content
    }
# obtener un documento por ID
def get_document(document_id: str):
    """Obtiene un documento por su ID."""
    return DOCUMENTS_DB.get(document_id)
# obtener todos los documentos
def get_all_documents():
    """Retorna todos los documentos como items (id, data)."""
    return DOCUMENTS_DB.items()
# contar documentos
def count_documents() -> int:
    """Cuenta total de documentos en memoria."""
    return len(DOCUMENTS_DB)