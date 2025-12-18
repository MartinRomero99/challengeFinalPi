# Servicio de Reranking usando Cohere Rerank API.
# El reranking mejora la calidad de los resultados al re-ordenar
# # los chunks recuperados según su relevancia real para la pregunta

# Flujo:
# 1. Búsqueda semántica recupera Top-N candidatos (ej: 10)
# 2. Reranker evalúa relevancia real de cada uno
# 3. Retorna Top-N más relevantes (ej: 3)
# Esto mejora significativamente la precisión del RAG.

from typing import List, Dict
from app.core.config import co, TOP_K_RERANKED
from app.core.logger import log
from fastapi import HTTPException

def rerank_results(query: str, documents: List[Dict[str, any]]) -> List[Dict[str, any]]:
    """
    Re-ordena documentos según relevancia usando Cohere Rerank.
    Args:
        query: Pregunta del usuario
        documents: Lista de documentos recuperados con estructura:
            [{"id": str, "text": str, "metadata": dict, "initial_score": float}]
    Returns:
        Lista reordenada de documentos con score de reranking
    Ej:
        docs = [{"id": "1", "text": "...", "initial_score": 0.75}, ...]
        reranked = rerank_results("¿Qué es R32?", docs)
        reranked[0]["rerank_score"]  # 0.95
    """
    
    if not documents:
        return []
    try:
        # Preparar textos para reranking
        texts = [doc["text"] for doc in documents]
        # Llamar a Cohere Rerank API
        response = co.rerank(
            query=query,
            documents=texts,
            top_n=min(TOP_K_RERANKED, len(documents)),  # Top 3 o menos si hay menos docs
            model="rerank-multilingual-v3.0"  # Soporta español
        )
        # Mapear resultados rerankeados con documentos originales
        reranked_docs = []
        for result in response.results:
            # result.index es la posición en la lista original
            original_doc = documents[result.index]
            # Agregar score de reranking
            reranked_doc = {
                **original_doc,
                "rerank_score": result.relevance_score,  # Score de Cohere (0-1)
                "rerank_index": result.index
            }
            reranked_docs.append(reranked_doc)
        # Log para monitoreo
        log(f"RERANK → Query: '{query[:50]}' | In: {len(documents)} → Out: {len(reranked_docs)}")
        # Log de mejora (si el mejor después de reranking no era el mejor antes)
        if reranked_docs and documents:
            best_after = reranked_docs[0]["id"]
            best_before = documents[0]["id"]
            if best_after != best_before:
                log(f"  Reranking mejoró orden: {best_before} → {best_after}")
        return reranked_docs
    except Exception as e:
        # Si falla reranking, retornar documentos originales (fallback)
        log(f"ERROR en reranking: {str(e)[:100]}. Usando orden original")
        # Retornar top N de los originales
        return documents[:TOP_K_RERANKED]

def calculate_combined_score(initial_score: float, rerank_score: float, alpha: float = 0.7) -> float:
    """
    Combina score de similitud inicial con score de reranking.
    Formula: combined = alpha * rerank + (1-alpha) * initial
    Args:
        initial_score: Score de similitud coseno (0-1)
        rerank_score: Score de reranking de Cohere (0-1)
        alpha: Peso del reranking (default 0.7 = 70% rerank, 30% inicial)
    Returns:
        Score combinado (0-1)
    """
    return alpha * rerank_score + (1 - alpha) * initial_score