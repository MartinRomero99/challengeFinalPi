# Servicio de generación de embeddings con Cohere
# Convierte texto a vectores para búsqueda semántica.

from typing import List
from fastapi import HTTPException
from app.core.config import co
from app.core.logger import log

# Funciones de generación de embeddings
def embed_text(texts: List[str]) -> List[List[float]]:
    """ Args:
        texts: Lista de textos (chunks) a vectorizar
    Returns:
        Lista de vectores embeddings"""
    try:     
        response = co.embed(
            texts=texts,
            model="embed-multilingual-v3.0",  # Soporta español
            input_type="search_document",     # Optimizado para documentos
            embedding_types=["float"]
        )
        return response.embeddings.float_
    except Exception as e:
        log(f"ERROR generando embeddings: {str(e)[:100]}")
        raise HTTPException(
            status_code=500,
            detail="El servicio externo no pudo procesar la solicitud en este momento."
        )

# Función para generar embedding de consulta
def embed_query(query: str) -> List[float]:
    """ Args:
        query: Consulta del usuario
    Returns:
        Vector embedding de la consulta """
    try:       
        response = co.embed(
            texts=[query],
            model="embed-multilingual-v3.0",
            input_type="search_query",        # Optimizado para consultas
            embedding_types=["float"]
        )
        return response.embeddings.float_[0]
    except Exception as e:
        log(f"ERROR en embed_query: {str(e)[:100]}")
        raise HTTPException(
            status_code=500,
            detail="El servicio externo no pudo procesar la solicitud en este momento."
        )