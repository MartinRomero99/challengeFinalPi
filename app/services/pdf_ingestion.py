# Servicio de ingestión automática de PDFs con verificación inteligente.
# Solo procesa PDFs nuevos o modificados, evitando reprocesamiento innecesario.

# Características:
# - Verifica si un PDF ya fue procesado (usando hash del archivo)
# - Detecta cambios en PDFs existentes
# - Arranque rápido si todo está cargado
# - Metadata enriquecida (fuente, página, tipo de documento)

import re
import hashlib
import json
from pathlib import Path
from typing import List, Dict, Optional
from pypdf import PdfReader
from app.core.config import PDF_DIRECTORY, DOCUMENT_TYPES
from app.core.logger import log
from app.repositories.document_repo import add_document
from app.services.chunking import chunk_text_with_metadata
from app.services.embeddings import embed_text
from app.repositories.vector_repo import collection
from uuid import uuid4

# ARCHIVO DE TRACKING (para saber qué ya se procesó)
TRACKING_FILE = Path("pdf_tracking.json")
def load_tracking_data() -> Dict[str, str]:
    """ Carga el registro de PDFs ya procesados.
    Returns:
        Dict con {filename: file_hash}
    """
    if not TRACKING_FILE.exists():
        return {}
    try:
        with open(TRACKING_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log(f"Error leyendo tracking: {e}")
        return {}

# Guarda el registro de PDFs procesados
def save_tracking_data(tracking: Dict[str, str]):
    try:
        with open(TRACKING_FILE, "w", encoding="utf-8") as f:
            json.dump(tracking, indent=2, fp=f)
    except Exception as e:
        log(f"Error guardando tracking: {e}")

# Calcula hash MD5 del archivo (es hash genera una "huella digital" única de longitud fija (128 bits))
def calculate_file_hash(file_path: Path) -> str:
    """ Calcula hash MD5 del archivo para detectar cambios.
    Returns:
        Hash MD5 del contenido del archivo
    """
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        # Leer en chunks para no saturar memoria con archivos grandes
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

# Verifica si un PDF ya fue procesado y no ha cambiado
def is_pdf_already_processed(filename: str, file_hash: str, tracking: Dict[str, str]) -> bool:
    """ Verifica si un PDF ya fue procesado y no ha cambiado.
    Returns:
        True si ya está procesado y no cambió
    """
    if filename not in tracking:
        return False
    # Comparar hash para detectar cambios
    return tracking[filename] == file_hash

# FUNCIONES DE PROCESAMIENTO (sin cambios)
# Clasifica el tipo de documento basándose en nombre y contenido
def classify_document_type(filename: str, content: str) -> str:
    filename_lower = filename.lower()
    content_lower = content[:500].lower()
    for doc_type, keywords in DOCUMENT_TYPES.items():
        if any(keyword in filename_lower or keyword in content_lower for keyword in keywords):
            return doc_type
    return "general"

# Limpia el texto extraído del PDF
def clean_pdf_text(text: str) -> str:
    text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    text = re.sub(r'[^\w\s\náéíóúñÁÉÍÓÚÑ.,;:()°ø±\-/]', '', text)
    lines = text.split('\n')
    cleaned_lines = [line for line in lines if len(line.strip()) > 15 or not line.strip()]
    return '\n'.join(cleaned_lines).strip()

# Extrae texto de un PDF página por página
def extract_text_from_pdf(pdf_path: Path) -> List[Dict[str, any]]:
    try:
        reader = PdfReader(pdf_path)
        pages_data = []
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if len(text.strip()) > 50:
                cleaned_text = clean_pdf_text(text)
                if cleaned_text:
                    pages_data.append({
                        "page_number": page_num,
                        "text": cleaned_text
                    })
        return pages_data
    except Exception as e:
        log(f"ERROR extrayendo PDF {pdf_path.name}: {str(e)[:100]}")
        return []

# Procesa un solo PDF: extracción, chunking, embeddings, almacenamiento
def process_single_pdf(pdf_path: Path) -> Dict[str, any]:
    filename = pdf_path.name
    log(f"Procesando: {filename}")
    # Extraer texto
    pages_data = extract_text_from_pdf(pdf_path)
    if not pages_data:
        log(f"PDF vacío o no procesable: {filename}")
        return {"filename": filename, "status": "empty", "chunks": 0}
    # Combinar texto
    full_text = "\n\n".join([p["text"] for p in pages_data])
    # Clasificar tipo
    doc_type = classify_document_type(filename, full_text)
    # Crear documento en repositorio
    document_id = str(uuid4())
    add_document(document_id, filename, full_text)
    # Chunking con metadata
    chunks_with_metadata = chunk_text_with_metadata(
        text=full_text,
        pages_data=pages_data,
        document_id=document_id,
        filename=filename,
        doc_type=doc_type
    )
    # Generar embeddings
    chunk_texts = [chunk["text"] for chunk in chunks_with_metadata]
    embeddings = embed_text(chunk_texts)
    # Preparar datos
    chunk_ids = [chunk["id"] for chunk in chunks_with_metadata]
    metadatas = [chunk["metadata"] for chunk in chunks_with_metadata]
    # Almacenar en ChromaDB (PERSISTENTE)
    collection.add(
        ids=chunk_ids,
        embeddings=embeddings,
        documents=chunk_texts,
        metadatas=metadatas
    )
    log(f"Procesado: {filename} | Chunks: {len(chunks_with_metadata)} | Tipo: {doc_type}")
    return {
        "filename": filename,
        "document_id": document_id,
        "status": "success",
        "chunks": len(chunks_with_metadata),
        "type": doc_type,
        "pages": len(pages_data)
    }

# FUNCIÓN PRINCIPAL CON VERIFICACIÓN INTELIGENTE
# Procesa todos los PDFs en el directorio con verificación inteligente
def ingest_all_pdfs() -> Dict[str, any]:
    """
    Solo procesa:
    - PDFs nuevos (no están en tracking)
    - PDFs modificados (hash cambió)
    Si todo está actualizado, retorna rápidamente.
    Returns:
        Estadísticas de la ingestión
    """
    # Verificar directorio
    if not PDF_DIRECTORY.exists():
        log(f"Directorio {PDF_DIRECTORY} no existe. Creando...")
        PDF_DIRECTORY.mkdir(parents=True, exist_ok=True)
        return {
            "status": "directory_created",
            "message": "Directorio Docs/ creado. Agrega PDFs y reinicia.",
            "processed": 0,
            "skipped": 0,
            "total": 0
        }
    # Buscar PDFs
    pdf_files = list(PDF_DIRECTORY.glob("*.pdf"))
    if not pdf_files:
        log("No se encontraron PDFs en el directorio Docs/")
        return {
            "status": "no_pdfs",
            "message": "No hay PDFs en Docs/. Agrega documentos y reinicia.",
            "processed": 0,
            "skipped": 0,
            "total": 0
        } 
    # Cargar tracking de PDFs ya procesados
    tracking = load_tracking_data()
    # Verificar qué PDFs necesitan procesamiento
    pdfs_to_process = []
    pdfs_skipped = []
    
    for pdf_path in pdf_files:
        file_hash = calculate_file_hash(pdf_path)
        if is_pdf_already_processed(pdf_path.name, file_hash, tracking):
            pdfs_skipped.append(pdf_path.name)
            log(f"⏭SKIP: {pdf_path.name} (ya procesado)")
        else:
            pdfs_to_process.append((pdf_path, file_hash))
    
    # Si no hay nada que procesar, retornar rápido
    if not pdfs_to_process:
        log(f"\n{'='*60}")
        log(f"TODOS LOS PDFs YA ESTÁN PROCESADOS")
        log(f"   Total: {len(pdf_files)} PDFs")
        log(f"   No se requiere reprocesamiento")
        log(f"{'='*60}\n")
        return {
            "status": "all_up_to_date",
            "message": "Todos los PDFs ya están procesados y actualizados",
            "processed": 0,
            "skipped": len(pdfs_skipped),
            "total": len(pdf_files),
            "files_skipped": pdfs_skipped
        }
    # Procesar solo PDFs nuevos/modificados
    log(f"\n{'='*60}")
    log(f"INGESTIÓN DE PDFs")
    log(f"   Total: {len(pdf_files)} | Nuevos/Modificados: {len(pdfs_to_process)} | Ya procesados: {len(pdfs_skipped)}")
    log(f"{'='*60}")
    results = []
    total_chunks = 0
    for pdf_path, file_hash in pdfs_to_process:
        try:
            result = process_single_pdf(pdf_path)
            results.append(result)
            if result["status"] == "success":
                total_chunks += result["chunks"]
                # Actualizar tracking
                tracking[pdf_path.name] = file_hash
        except Exception as e:
            log(f"ERROR procesando {pdf_path.name}: {str(e)[:100]}")
            results.append({
                "filename": pdf_path.name,
                "status": "error",
                "error": str(e)[:100]
            })
    # Guardar tracking actualizado
    save_tracking_data(tracking)

    # Resumen
    successful = [r for r in results if r["status"] == "success"]
    summary = {
        "status": "completed",
        "total_pdfs": len(pdf_files),
        "processed": len(successful),
        "skipped": len(pdfs_skipped),
        "failed": len(results) - len(successful),
        "total_chunks": total_chunks,
        "files_processed": [r["filename"] for r in successful],
        "files_skipped": pdfs_skipped
    } 
    log(f"\n{'='*60}")
    log(f"INGESTIÓN COMPLETADA")
    log(f"   Procesados: {len(successful)} | Omitidos: {len(pdfs_skipped)} | Fallos: {summary['failed']}")
    log(f"   Chunks nuevos: {total_chunks}")
    log(f"{'='*60}\n")
    return summary