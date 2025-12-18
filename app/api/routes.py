# Endpoints de la API TecnoClima AI
# Incluye orquestador inteligente que rutea según intención del usuario.
# Varios de los endpoints tienen un numeral para features futuras que por ahora están deshabilitadas.

import app
from fastapi import APIRouter #, HTTPException
from app.core.logger import log
from app.api.schemas import ( #UploadRequest, #GenerateEmbeddingsRequest, #SearchRequest, 
    AskRequest)
from app.repositories.document_repo import ( #add_document, #get_document, #get_all_documents,
    count_documents)
from app.services.orchestrator import classify_intent
from app.services.chat_service import generate_chat_response
from app.services.rag import answer_question as rag_answer
#from app.utils.similarity import distance_to_similarity
#from app.repositories.vector_repo import collection
#from app.services.chunking import chunk_text
#from app.services.embeddings import embed_text, embed_query
#from uuid import uuid4

router = APIRouter()

# Endpoint: / (Inicio)
@router.get("/", tags=["Sistema"])
def root():
    return {
        "message": "TecnoClima AI - Asistente de Instalación y Mantenimiento de Aires Acondicionados",
        "version": "1.0.0",
        "status": "Operacional",
        "documentos_cargados": count_documents(),
        "features": {
            "orchestrator": "Clasificador inteligente de intenciones",
            "rag": "Búsqueda semántica + generación contextual",
            "chat": "Respuestas conversacionales directas",
            "ia_responsable": "Implementado"
        },
        "endpoints": {
            "GET /": "Información del sistema",
            "GET /health": "Estado del sistema",
            "POST /ask": "Consulta con orquestador inteligente"
        }
    }

# ENDPOINT: /health (Chequeo de salud)
@router.get("/health", tags=["Sistema"])
def health_check():
    from app.core.config import COHERE_API_KEY
    return {
        "status": "healthy",
        "service": "TecnoClima AI",
        "version": "1.0",
        "documents_loaded": count_documents(),
        "cohere_connected": COHERE_API_KEY is not None,
        "features": {
            "orchestrator": True,
            "rag": True,
            "reranking": True,
            "groundedness": True,
            "chat": True,
            "safety": True,
            "pdf_ingestion": True
        }
    }

# ENDPOINT: /upload (Carga de documentos)
# @router.post("/upload", tags=["Documentos"])
# def upload_document(req: UploadRequest):
    """
    Carga un documento técnico en el sistema.
    
    El documento se almacena en memoria con un ID único UUID.
    Luego debe procesarse con /generate-embeddings.
    """
    # Validar campos no vacíos
    if not req.title.strip() or not req.content.strip():
        raise HTTPException(
            status_code=400, 
            detail="El título y contenido no pueden estar vacíos"
        )

    # Generar ID único
    document_id = str(uuid4())
    
    # Normalizar caracteres (evitar problemas de encoding)
    clean_title = req.title.encode("latin1", "ignore").decode("utf-8", "ignore") \
                  if "�" in req.title else req.title
    clean_content = req.content.encode("latin1", "ignore").decode("utf-8", "ignore") \
                    if "�" in req.content else req.content

    # Guardar en repositorio
    add_document(document_id, clean_title, clean_content)
    
    # Logging
    log(f"📄 UPLOAD → Doc: {document_id} | Título: '{clean_title[:50]}'")

    return {
        "message": "Documento cargado correctamente",
        "document_id": document_id,
        "title": clean_title,
        "content_length": len(clean_content)
    }

# ENDPOINT: /generate-embeddings (Individual)
#@router.post("/generate-embeddings", tags=["Embeddings"])
#def generate_embeddings(req: GenerateEmbeddingsRequest):
    """
    Embeddings para un documento específico.
    
    Proceso:
    1. Divide el documento en chunks
    2. Genera embeddings con Cohere
    3. Almacena en ChromaDB con metadata
    """
    # Verificar que existe el documento
    doc = get_document(req.document_id)
    if not doc:
        raise HTTPException(404, detail="Documento no encontrado")

    # Chunking: dividir texto en fragmentos
    chunks = chunk_text(doc["content"])
    chunk_texts = [c.page_content for c in chunks]

    # Generar embeddings con Cohere
    embeddings = embed_text(chunk_texts)

    # Preparar IDs únicos para cada chunk
    chunk_ids = [f"{req.document_id}_chunk_{i}" for i in range(len(chunks))]

    # Guardar en ChromaDB con metadata
    collection.add(
        ids=chunk_ids,
        embeddings=embeddings,
        documents=chunk_texts,
        metadatas=[
            {
                "document_id": req.document_id, 
                "title": doc["title"],
                "chunk_index": i
            } 
            for i in range(len(chunk_ids))
        ]
    )

    # Logging
    log(f"EMBEDDINGS → Doc: {req.document_id} | Chunks: {len(chunk_ids)}")

    return {
        "message": "Embeddings generados correctamente",
        "document_id": req.document_id,
        "chunks_created": len(chunk_ids),
        "embedding_model": "embed-multilingual-v3.0"
    }


# ENDPOINT: /generate-embeddings/all (Batch)
#@router.post("/generate-embeddings/all", tags=["Embeddings"])
#def generate_embeddings_all():
    """
    Genera embeddings para TODOS los documentos cargados.
    Útil para procesar múltiples documentos de una vez.
    """
    # Obtener todos los documentos
    docs = dict(get_all_documents())
    
    if not docs:
        raise HTTPException(400, detail="No hay documentos cargados")

    total_chunks = 0
    processed_docs = []

    # Procesar cada documento
    for document_id, doc in docs.items():
        # Chunking
        chunks = chunk_text(doc["content"])
        chunk_texts = [c.page_content for c in chunks]
        # Embeddings
        embeddings = embed_text(chunk_texts)
        # Preparar datos
        chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
        
        # Guardar en ChromaDB
        collection.add(
            ids=chunk_ids,
            embeddings=embeddings,
            documents=chunk_texts,
            metadatas=[
                {
                    "document_id": document_id, 
                    "title": doc["title"],
                    "chunk_index": i
                } 
                for i in range(len(chunk_ids))
            ]
        )
        
        total_chunks += len(chunks)
        processed_docs.append({
            "document_id": document_id,
            "title": doc["title"],
            "chunks": len(chunks)
        })
        
        log(f"EMBEDDINGS BATCH → Doc: {document_id} | Chunks: {len(chunks)}")

    return {
        "message": "Embeddings generados para todos los documentos",
        "documentos_procesados": len(docs),
        "chunks_totales": total_chunks,
        "detalles": processed_docs
    }

# ENDPOINT: /search (Búsqueda semántica)
#@router.post("/search", tags=["Búsqueda"])
#def search_documents(req: SearchRequest):
    """
    Búsqueda semántica en la base de documentos.
    Retorna los 5 chunks más relevantes con sus scores de similitud.
    """
    # Generar embedding de la consulta
    query_embedding = embed_query(req.query)
    
    # Buscar en ChromaDB
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5  # Top 5 resultados
    )

    # Construir respuesta
    response = []
    if results["ids"] and len(results["ids"][0]) > 0:
        for i in range(len(results["ids"][0])):
            doc_id = results["metadatas"][0][i]["document_id"]
            doc = get_document(doc_id)
            # Skip si el documento fue eliminado de memoria
            if not doc:
                continue
            # Calcular similitud
            distance = results["distances"][0][i]
            similarity = distance_to_similarity(distance)
            # Agregar resultado
            response.append({
                "document_id": doc_id,
                "title": doc["title"],
                "content_snippet": results["documents"][0][i][:180] + "...",
                "similarity_score": similarity
            })

    # Logging
    log(f"🔍 SEARCH → Query: '{req.query[:50]}' | Resultados: {len(response)}")
    return {
        "query": req.query,
        "results_count": len(response),
        "results": response
    }

# ENDPOINT: /ask (Con orquestador inteligente)
@router.post("/ask", tags=["Consultas"])
def ask_question(req: AskRequest):
    """ Endpoint principal con orquestador.
    Flujo:
    1. Clasifica la intención usando LLM
    2. Rutea según intención:
       - "saludo" → Chat directo (sin RAG)
       - "tecnica" → RAG completo (búsqueda + generación)
       - "fuera_dominio" → Mensaje de límites
    Esto optimiza costos y mejora la experiencia de usuario.
    """
    # Paso 1: Clasificar intención con orquestador
    intent = classify_intent(req.question)
    # Paso 2: Rutear según intención clasificada
    if intent == "saludo":
        # Saludo: Chat conversacional directo (sin RAG)
        result = generate_chat_response(req.question)
        log(f"ASK [CHAT] → '{req.question[:50]}'")
    elif intent == "tecnica":
        # Técnica: RAG completo (búsqueda + generación contextual)
        result = rag_answer(req.question)
        log(f"ASK [RAG] → '{req.question[:50]}'")
    elif intent == "fuera_dominio":
        # Fuera de dominio: Mensaje educado de límites
        result = {
            "question": req.question,
            "answer": "Lo siento, solo puedo ayudarte con consultas técnicas sobre aires acondicionados, instalación, mantenimiento, diagnóstico de fallas y normativas. ¿Tienes alguna pregunta sobre estos temas?",
            "grounded": False,
            "context_used": None,
            "similarity_score": None,
            "source": "out_of_scope"
        }
        log(f"ASK [FUERA] → '{req.question[:50]}'")
    else:
        # Fallback: Si no clasifica bien, usar RAG por defecto
        result = rag_answer(req.question)
        log(f"ASK [FALLBACK] → '{req.question[:50]}'")
    return result