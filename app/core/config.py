# Configuración central de la aplicación
# Carga variables de entorno e inicializa servicios externos.

import os
import cohere
from dotenv import load_dotenv
from pathlib import Path

# Cargar variables de entorno desde .env
load_dotenv()

# COHERE API
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
if not COHERE_API_KEY:
    raise Exception("ERROR: No se encontró COHERE_API_KEY en .env")
# Inicializar cliente Cohere
co = cohere.ClientV2(api_key=COHERE_API_KEY)

# CONFIGURACIÓN DE PDFs
# Directorio donde están los PDFs
PDF_DIRECTORY = Path("Docs")

# Tipos de documentos (para metadata)
DOCUMENT_TYPES = {
    "manual": ["manual", "guia", "instructivo"],
    "normativa": ["norma", "iram", "enargas", "iec", "reglamento"],
    "teoria": ["fundamentos", "teoria", "ciclo", "refrigerante"],
    "seguridad": ["seguridad", "epp", "riesgo", "precaucion"]
}

# CONFIGURACIÓN DE CHUNKING
# Tamaño de chunks (optimizado para PDFs técnicos)
CHUNK_SIZE = 500     # Aumentado para mantener contexto técnico
CHUNK_OVERLAP = 100  # 20% overlap para no perder info

# CONFIGURACIÓN DE RAG
# Cantidad de chunks a recuperar
TOP_K_RETRIEVAL = 10  # Recuperar más para reranking 
# Cantidad de chunks después de reranking 
TOP_K_RERANKED = 3  # Top 3 más relevantes
# Umbral de similitud mínimo
SIMILARITY_THRESHOLD = 0.5
# Umbral de groundedness (0-1)
GROUNDEDNESS_THRESHOLD = 0.7