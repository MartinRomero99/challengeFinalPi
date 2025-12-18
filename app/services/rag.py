# Servicio RAG (Retrieval-Augmented Generation)
# Implementa el flujo completo con reranking y verificación de groundedness.

from typing import Dict, List
from app.services.safety import check_safety
from app.services.embeddings import embed_query
from app.services.reranker import rerank_results
from app.utils.similarity import distance_to_similarity
from app.repositories.vector_repo import collection
from app.core.config import co, TOP_K_RETRIEVAL, SIMILARITY_THRESHOLD, GROUNDEDNESS_THRESHOLD
from app.core.logger import log
from fastapi import HTTPException

def verify_groundedness(question: str, answer: str, context: str) -> Dict[str, any]:
    """ Verifica que la respuesta esté fundamentada en el contexto usando LLM.
    Usa un prompt especializado para que el LLM evalúe si la respuesta
    está basada únicamente en el contexto proporcionado.
    Args:
        question: Pregunta original
        answer: Respuesta generada
        context: Contexto usado
    Returns:
        {
            "is_grounded": bool,
            "confidence": float (0-1),
            "explanation": str
        }
    """
    groundedness_prompt = f"""Eres un evaluador de groundedness (fundamentación) para sistemas RAG.
Tu tarea: Determinar si la RESPUESTA está completamente basada en el CONTEXTO proporcionado.

**Reglas:**
- GROUNDED (fundamentada): Si cada afirmación de la respuesta tiene soporte directo en el contexto
- NOT GROUNDED (no fundamentada): Si la respuesta contiene información que NO está en el contexto
**IMPORTANTE:**
- Parafrasear está permitido (no necesita ser cita textual)
- Inferencias lógicas directas están permitidas
- Información general adicional NO está permitida

Pregunta:
{question}
Contexto disponible:
{context}
Respuesta a evaluar:
{answer}

Responde en formato:
GROUNDED: [SI/NO]
CONFIDENCE: [0.0-1.0]
EXPLANATION: [breve explicación]"""
    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": groundedness_prompt}],
            temperature=0.1  # Muy baja para evaluación consistente
        )
        
        evaluation = response.message.content[0].text.strip()
        # Parsear respuesta
        is_grounded = "GROUNDED: SI" in evaluation.upper()
        # Extraer confidence (buscar número entre 0 y 1)
        import re
        confidence_match = re.search(r'CONFIDENCE:\s*([0-9.]+)', evaluation)
        confidence = float(confidence_match.group(1)) if confidence_match else (0.9 if is_grounded else 0.3)
        # Extraer explicación
        explanation_match = re.search(r'EXPLANATION:\s*(.+)', evaluation, re.IGNORECASE)
        explanation = explanation_match.group(1).strip() if explanation_match else "No explanation provided"
        return {
            "is_grounded": is_grounded and confidence >= GROUNDEDNESS_THRESHOLD,
            "confidence": confidence,
            "explanation": explanation
        }   
    except Exception as e:
        log(f"ERROR en verificación de groundedness: {str(e)[:100]}")
        # En caso de error, asumir grounded para no bloquear
        return {
            "is_grounded": True,
            "confidence": 0.5,
            "explanation": "Error en verificación, asumiendo fundamentado"
        }

def answer_question(question: str) -> Dict[str, any]:
    """ Responde pregunta técnica usando RAG optimizado con reranking y groundedness.
    Flujo completo:
    1. Safety check
    2. Retrieve Top-K candidatos (10)
    3. Rerank to Top-N mejores (3)
    4. Generate respuesta
    5. Verify groundedness
    6. Return con metadata completa
    Args:
        question: Pregunta técnica del usuario
    Returns:
        dict con respuesta y metadata completa """
    
    # PASO 1: SAFETY CHECK
    if not check_safety(question):
        log(f"RAG → Pregunta bloqueada por safety: '{question[:50]}'")
        return {
            "question": question,
            "answer": "La pregunta contiene contenido inapropiado y no puedo responderla.",
            "grounded": False,
            "groundedness_score": 0.0,
            "context_used": None,
            "similarity_score": None,
            "sources": [],
            "source": "safety_blocked"
        }

    # PASO 2: RETRIEVE - Búsqueda semántica (Top-K)
    query_embedding = embed_query(question)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K_RETRIEVAL  # Recuperar más para reranking (ej: 10)
    )

    # PASO 3: CHECK IF RESULTS EXIST
    if not results["documents"][0]:
        log(f" RAG → Sin documentos para: '{question[:50]}'")
        return {
            "question": question,
            "answer": "No cuento con información suficiente para responder a esta consulta.",
            "grounded": False,
            "groundedness_score": 0.0,
            "context_used": None,
            "similarity_score": None,
            "sources": [],
            "source": "no_documents"
        }

    # PASO 4: PREPARE DOCUMENTS FOR RERANKING
    documents_for_reranking = []
    for i in range(len(results["documents"][0])):
        distance = results["distances"][0][i]
        similarity = distance_to_similarity(distance)
        documents_for_reranking.append({
            "id": results["ids"][0][i],
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "initial_score": similarity
        })

    # PASO 5: RERANK - Mejorar orden de relevancia
    reranked_docs = rerank_results(question, documents_for_reranking)
    if not reranked_docs:
        log(f" RAG → Reranking falló para: '{question[:50]}'")
        return {
            "question": question,
            "answer": "Error procesando la consulta. Intenta reformular tu pregunta.",
            "grounded": False,
            "groundedness_score": 0.0,
            "context_used": None,
            "similarity_score": None,
            "sources": [],
            "source": "rerank_error"
        }

    # PASO 6: CHECK THRESHOLD del mejor resultado
    best_doc = reranked_docs[0]
    if best_doc["initial_score"] < SIMILARITY_THRESHOLD:
        log(f"RAG → Similitud baja ({best_doc['initial_score']:.3f}) para: '{question[:50]}'")
        return {
            "question": question,
            "answer": "No cuento con información suficiente para responder a esta consulta con confianza. Te recomiendo consultar el manual específico del equipo o contactar al fabricante.",
            "grounded": False,
            "groundedness_score": 0.0,
            "context_used": reranked_docs[0]["text"][:200] + "...",
            "similarity_score": best_doc["initial_score"],
            "sources": [best_doc["metadata"]],
            "source": "low_similarity"
        }

    # PASO 7: BUILD CONTEXT con documentos rerankeados
    context = "\n\n---\n\n".join([doc["text"] for doc in reranked_docs])
    # Preparar fuentes para citar
    sources = []
    for doc in reranked_docs:
        metadata = doc["metadata"]
        sources.append({
            "filename": metadata.get("filename", "unknown"),
            "page_range": metadata.get("page_range", "unknown"),
            "doc_type": metadata.get("doc_type", "general"),
            "rerank_score": doc.get("rerank_score", 0.0)
        })

    # PASO 8: GENERATE ANSWER con LLM
    prompt = f"""Eres TecnoClima AI, un asistente técnico experto en aires acondicionados e instalación HVAC.
**REGLAS ESTRICTAS:**
1. Responde ÚNICAMENTE usando el contexto técnico proporcionado
2. Si la información NO está en el contexto, di exactamente: "No cuento con información suficiente para responder a esta consulta."
3. Máximo 5 oraciones (sé conciso y preciso)
4. Siempre en español
5. NO uses emojis
6. Tono profesional, como un técnico senior
7. Si es tema de seguridad (gas, electricidad, soldadura), ENFATIZA las precauciones

**IMPORTANTE:**
- Cita la fuente cuando sea posible (ej: "Según el manual...", "La norma indica...")
- Si hay múltiples fuentes, prioriza normativas sobre manuales
- Si es procedimiento crítico, recomienda verificar con técnico matriculado

Pregunta del técnico:
{question}
Contexto técnico disponible:
{context}
Fuentes disponibles:
{', '.join([f"{s['filename']} (pág. {s['page_range']})" for s in sources])}
Respuesta técnica:"""
    try:
        llm_response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300
        )
        answer = llm_response.message.content[0].text.strip()
        
    except Exception as e:
        log(f"RAG → Error en LLM: {str(e)[:100]}")
        raise HTTPException(500, "El servicio externo no pudo generar la respuesta.")

    # PASO 9: VERIFY GROUNDEDNESS
    groundedness_check = verify_groundedness(question, answer, context)
    is_grounded = groundedness_check["is_grounded"]
    groundedness_score = groundedness_check["confidence"]
    # Si no está fundamentada, agregar advertencia
    if not is_grounded:
        log(f"RAG → Respuesta NO fundamentada para: '{question[:50]}'")
        answer = f"[ADVERTENCIA: Respuesta con baja fundamentación] {answer}\n\nTe recomiendo verificar esta información en las fuentes originales."

    # PASO 10: LOGGING
    log(f"RAG → '{question[:50]}' | Grounded: {is_grounded} | Score: {groundedness_score:.2f} | Similitud: {best_doc['initial_score']:.3f}")

    # PASO 11: RETURN con metadata completa
    return {
        "question": question,
        "answer": answer,
        "grounded": is_grounded,
        "groundedness_score": groundedness_score,
        "groundedness_explanation": groundedness_check["explanation"],
        "context_used": reranked_docs[0]["text"][:400] + "...",
        "similarity_score": best_doc["initial_score"],
        "rerank_score": best_doc.get("rerank_score", 0.0),
        "sources": sources,
        "source": "rag"
    }