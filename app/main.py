# TecnoClima AI - Asistente Técnico para Aires Acondicionados
# Challenge Final - Get Talent Pi Data 2025

# Autor: Romero Martín Alejandro - 41815210

# Para ejecutar, primero se debe ejeutar en el CMD: 'python -m venv venv' para crear el entorno virtual
# Luego activar el entorno virtual con: 'call venv\Scripts\activate.bat'
# Seguido de crear el archivo .env con la API Key de Cohere
# Luego asegurarse de instalar las dependencias con: 'pip install -r requirements.txt'
# Hay que abrir 2 CMD, en el primero poner: 'python -m uvicorn app.main:app --reload'
# En el segundo poner: 'streamlit run frontend_streamlit.py'
# Una vez abierto el navegador, se puede interactuar con la IA.  :)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.repositories.document_repo import count_documents

# CONFIGURACIÓN DE LA APLICACIÓN

app = FastAPI(
    title="TecnoClima AI",
    description="""
    Sistema RAG (Retrieval-Augmented Generation) con orquestador inteligente 
    para consultas técnicas sobre instalación, mantenimiento y diagnóstico 
    de aires acondicionados.
    
    **Características de Producción:**
    - Ingestión automática de PDFs al inicio
    - Orquestador LLM que clasifica intenciones
    - Reranking de resultados con Cohere
    - Verificación de groundedness
    - Metadata enriquecida (fuente, página, tipo)
    - Respuestas técnicas basadas en documentación real
    - Cumple con IA Responsable
    - Arquitectura limpia y escalable
    """,
    version="1.0.0",
    contact={
        "name": "TecnoClima SRL",
        "email": "info@tecnoclima.com.ar"
    }
)

# MIDDLEWARE (CORS para desarrollo)
# Esto significa que cualquier frontend puede acceder a la API durante el desarrollo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite todos los orígenes en desarrollo
    allow_credentials=True,
    allow_methods=["*"],  # Permite todos los métodos (GET, POST, etc.)
    allow_headers=["*"],  # Permite todos los headers
    expose_headers=["*"]  # Expone todos los headers
)

# INCLUIR RUTAS
app.include_router(router)

# EVENTO DE INICIO - INGESTIÓN DE PDFs
@app.on_event("startup")
async def startup_event():
    
    print("\n" + "="*60)
    print("TecnoClima AI - Sistema RAG Iniciando")
    print("="*60)

    # Importar aquí para evitar errores de importación circular
    from app.services.pdf_ingestion import ingest_all_pdfs
    # INGESTIÓN AUTOMÁTICA DE PDFs
    try:
        print("\nVerificando documentos")
        ingestion_result = ingest_all_pdfs()
        
        # Mostrar resultado según el estado
        if ingestion_result["status"] == "all_up_to_date":
            print(f"\n {ingestion_result['message']}")
            print(f"   - Total PDFs: {ingestion_result['total']}")
            print(f"   - Arranque rápido: No se requiere reprocesamiento")
            
        elif ingestion_result["status"] == "completed":
            print(f"\n Ingestión completada:")
            print(f"   - PDFs nuevos procesados: {ingestion_result['processed']}")
            print(f"   - PDFs ya cargados: {ingestion_result['skipped']}")
            print(f"   - Total PDFs: {ingestion_result['total_pdfs']}")
            print(f"   - Chunks nuevos: {ingestion_result['total_chunks']}")
            
            if ingestion_result['failed'] > 0:
                print(f"\n PDFs con errores ({ingestion_result['failed']}):")
                for fail in ingestion_result.get('files_failed', []):
                    error_msg = fail.get("error", "PDF vacío o no procesable")
                    print(f"   - {fail['filename']}: {error_msg}")
                print("\nTip: Revisa logs.txt para más detalles")
                
        elif ingestion_result["status"] == "no_pdfs":
            print(f"\n {ingestion_result['message']}")
            print("   Coloca tus PDFs en la carpeta Docs/ y reinicia")
            
        elif ingestion_result["status"] == "directory_created":
            print(f"\n {ingestion_result['message']}")
            
    except Exception as e:
        print(f"\nERROR en verificación de PDFs: {str(e)}")
        print("El sistema continuará. Puedes cargar documentos manualmente.")
    
    # Información final
    print(f"\nEstado del sistema:")
    print(f"   - Documentos en memoria: {count_documents()}")
    print(f"   - API disponible en: http://127.0.0.1:8000")
    print(f"   - Documentación: http://127.0.0.1:8000/docs")
    print("="*60 + "\n")

# EVENTO DE CIERRE
@app.on_event("shutdown")
async def shutdown_event():
# Ejecuta al cerrar la aplicación.
    print("\n" + "="*60)
    print("TecnoClima AI - Sistema detenido")
    print("="*60 + "\n")