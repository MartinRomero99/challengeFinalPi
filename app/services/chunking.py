"""
Servicio de división de documentos en chunks.
Optimizado para documentos técnicos con metadata enriquecida.
"""

from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from app.core.config import CHUNK_SIZE, CHUNK_OVERLAP

# División simple de texto en chunks 
def chunk_text(text: str):
    """
    Args:
        text: Texto completo a dividir
    Returns:
        Lista de Documents (chunks) """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ".", " "]
    )
    docs = [Document(page_content=text)]
    return splitter.split_documents(docs)

# División de texto en chunks con metadata enriquecida
def chunk_text_with_metadata(
    text: str,
    pages_data: List[Dict],
    document_id: str,
    filename: str,
    doc_type: str
) -> List[Dict[str, any]]:
    """ Metadata incluye:
    - document_id: UUID del documento
    - filename: Nombre del archivo PDF
    - doc_type: Tipo de documento (manual, normativa, etc.)
    - page_range: Páginas que abarca el chunk
    - chunk_index: Posición del chunk en el documento
    - char_count: Longitud del chunk
    Args:
        text: Texto completo del documento
        pages_data: Lista con {page_number, text} de cada página
        document_id: UUID del documento
        filename: Nombre del archivo
        doc_type: Tipo clasificado del documento
    Returns:
        Lista de dicts con {id, text, metadata} """
    # Crear splitter optimizado
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " "],  # Prioridad: párrafos > líneas > oraciones
        length_function=len,
        is_separator_regex=False
    )
    # Dividir texto
    docs = [Document(page_content=text)]
    chunks = splitter.split_documents(docs)
    # Enriquecer cada chunk con metadata
    chunks_with_metadata = []
    for idx, chunk in enumerate(chunks):
        chunk_text = chunk.page_content
        # Determinar en qué páginas está este chunk
        page_range = estimate_page_range(chunk_text, pages_data)
        # Crear metadata completa
        metadata = {
            "document_id": document_id,
            "filename": filename,
            "doc_type": doc_type,
            "chunk_index": idx,
            "page_range": page_range,
            "char_count": len(chunk_text),
            "total_chunks": len(chunks)
        }
        # ID único para el chunk
        chunk_id = f"{document_id}_chunk_{idx}"
        chunks_with_metadata.append({
            "id": chunk_id,
            "text": chunk_text,
            "metadata": metadata
        })
    return chunks_with_metadata

# Función auxiliar para estimar rango de páginas de un chunk
def estimate_page_range(chunk_text: str, pages_data: List[Dict]) -> str:
    """
    Busca el texto del chunk en las páginas originales.
    Args:
        chunk_text: Texto del chunk
        pages_data: Datos de páginas originales
    Returns:
        String con rango de páginas (ej: "5-7" o "12")
    """
    # Tomar una porción única del chunk para buscar
    search_text = chunk_text[:100].strip()
    pages_found = []
    for page_data in pages_data:
        if search_text in page_data["text"]:
            pages_found.append(page_data["page_number"])
    if not pages_found:
        return "unknown"
    # Si aparece en una sola página
    if len(pages_found) == 1:
        return str(pages_found[0])
    # Si aparece en varias páginas consecutivas
    return f"{min(pages_found)}-{max(pages_found)}"