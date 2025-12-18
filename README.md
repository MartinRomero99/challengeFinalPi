# TecnoClima AI - Asistente Técnico HVAC

Sistema RAG (Retrieval-Augmented Generation) con orquestador inteligente para consultas técnicas sobre instalación y mantenimiento de aires acondicionados.

**Propósito:** Asistir a técnicos en formación y profesionales recién certificados durante sus primeros meses de trabajo, brindando respuestas fundamentadas en documentación técnica real.

---

## Tabla de Contenidos

- [Características](#-características)
- [Tecnologías Utilizadas](#-tecnologías-utilizadas)
- [Requisitos Previos](#-requisitos-previos)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [Uso](#-uso)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Flujo de Funcionamiento](#-flujo-de-funcionamiento)
- [API Endpoints](#-api-endpoints)
- [Troubleshooting](#-troubleshooting)
- [Contribuciones](#-contribuciones)
- [Licencia](#-licencia)

---

## Características

### Funcionalidades Core

- **Orquestador Inteligente:** Clasifica automáticamente las intenciones del usuario (saludo, consulta técnica, fuera de dominio)
- **RAG:** Búsqueda semántica + generación contextual basada en documentación real
- **Reranking con Cohere:** Mejora la relevancia de los resultados recuperados
- **Verificación de Groundedness:** Valida que las respuestas estén fundamentadas en los documentos
- **Ingestión Automática de PDFs:** Procesa documentos técnicos al iniciar el sistema
- **Base Vectorial Persistente:** ChromaDB mantiene los embeddings entre reinicios
- **Safety Checks:** Valida contenido inapropiado antes de procesar
- **IA Responsable:** Cumple con principios de equidad y no discriminación

### Casos de Uso

 Consultas sobre procedimientos de instalación  
 Diagnóstico de fallas comunes  
 Normativas de seguridad  
 Especificaciones técnicas de equipos  
 Mantenimiento preventivo y correctivo  
 Cálculo de frigorías y dimensionamiento  

---


### Flujo de una Consulta Técnica

![alt text](image.png)

---

## Tecnologías Utilizadas

### Backend
- **Python 3.11** - Lenguaje principal
- **FastAPI** - Framework web para APIs REST
- **Uvicorn** - Servidor ASGI de alto rendimiento
- **Pydantic** - Validación de datos

### Machine Learning & NLP
- **Cohere API** - Embeddings, Reranking y LLM
  - `embed-multilingual-v3.0` - Generación de vectores (español)
  - `rerank-multilingual-v3.0` - Reordenamiento semántico
  - `command-r-plus-08-2024` - Modelo de lenguaje (generación)

### Vector Database
- **ChromaDB** - Base de datos vectorial persistente
- Almacenamiento en disco local (`chroma_rag_db/`)

### PDF Processing
- **pypdf** - Extracción de texto de PDFs
- **langchain-text-splitters** - Chunking inteligente de documentos

### Frontend
- **Streamlit** - Interfaz web interactiva

### Configuración
- **python-dotenv** - Gestión de variables de entorno

---

## Requisitos Previos

- **Python 3.11 o superior**
- **Cuenta Cohere** (API Key gratuita o de pago)
- **4GB RAM mínimo** (8GB recomendado)
- **1GB espacio en disco** (para PDFs y ChromaDB)
- **Conexión a internet** (para llamadas a Cohere API)

---

## Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/MartinRomero99/challengeFinalPi
cd challengeFinalPi
```

### 2. Crear Entorno Virtual

```bash
# Windows
python -m venv venv

venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar Variables de Entorno

Crear archivo `.env` en la raíz:

```env
COHERE_API_KEY=tu_api_key_aqui
```

**Obtener API Key:**
1. Ir a https://cohere.com
2. Crear cuenta (gratis)
3. Dashboard → API Keys → Crear nueva
4. Copiar y pegar en `.env`

### 5. Agregar Documentos PDF

Colocar tus PDFs técnicos en la carpeta `Docs/`: (Opcional por si se desea cargar más información)

```bash
# Estructura recomendada
Docs/
├── manual_instalacion_split.pdf
├── norma_iram_2404.pdf
├── guia_mantenimiento_preventivo.pdf
├── especificaciones_refrigerante_r32.pdf
└── procedimientos_seguridad_enargas.pdf
```

**Requisitos de los PDFs:**
- Suma total mayor a 100,000 caracteres
- Texto extraíble (no imágenes escaneadas)
- Idioma: Español (preferentemente)

---

## Configuración

### Ajustar Parámetros en `app/core/config.py`

```python
# Tamaño de chunks (ajustar según tipo de documentos)
CHUNK_SIZE = 500          # Caracteres por chunk
CHUNK_OVERLAP = 100       # Overlap entre chunks

# Cantidad de resultados
TOP_K_RETRIEVAL = 10      # Candidatos iniciales
TOP_K_RERANKED = 3        # Después de reranking

# Thresholds
SIMILARITY_THRESHOLD = 0.5       # Mínimo de similitud
GROUNDEDNESS_THRESHOLD = 0.7     # Mínimo de fundamentación
```

### Clasificación de Documentos

Editar `DOCUMENT_TYPES` en `config.py` para mejorar metadata:

```python
DOCUMENT_TYPES = {
    "manual": ["manual", "guia", "instructivo"],
    "normativa": ["norma", "iram", "enargas", "iec"],
    "instalacion": ["instalacion", "montaje", "conexion"],
    "mantenimiento": ["mantenimiento", "limpieza", "revision"],
    "seguridad": ["seguridad", "epp", "riesgo"]
}
```

---

## Uso

### Iniciar el Sistema

**Terminal 1 - Backend:**
```bash
uvicorn app.main:app --reload
```

Verás:
```
============================================================
TecnoClima AI - Sistema RAG Iniciando...
============================================================
Verificando documentos...
Ingestión completada:
   - PDFs nuevos procesados: 5
   - Total PDFs: 5
   - Chunks nuevos: 847
Estado del sistema:
   - Documentos en memoria: 5
   - API disponible en: http://127.0.0.1:8000
============================================================
```

**Terminal 2 - Frontend:**
```bash
streamlit run frontend_streamlit.py
```

Se abrirá automáticamente en `http://localhost:8501`

### Ejemplos de Consultas

**Instalación:**
```
¿Qué distancia mínima debe haber entre la unidad interior y el techo?
¿Cómo calculo las frigorías necesarias para un ambiente de 20m²?
```

**Mantenimiento:**
```
¿Cada cuánto debo limpiar el filtro de aire?
```

**Diagnóstico:**
```
El compresor no arranca, ¿qué puede estar fallando?
¿Por qué se congela el evaporador?
```

---

## Estructura del Proyecto

```
challengeFinalPi/
│
├── app/                          # Backend FastAPI
│   ├── __init__.py
│   ├── main.py                   # Aplicación principal
│   │
│   ├── api/                      # Capa API
│   │   ├── __init__.py
│   │   ├── routes.py             # Endpoints
│   │   └── schemas.py            # Modelos Pydantic
│   │
│   ├── core/                     # Configuración
│   │   ├── __init__.py
│   │   ├── config.py             # Settings globales
│   │   └── logger.py             # Sistema de logs
│   │
│   ├── repositories/             # Capa de datos
│   │   ├── __init__.py
│   │   ├── document_repo.py      # Docs en memoria
│   │   └── vector_repo.py        # ChromaDB
│   │
│   ├── services/                 # Lógica de negocio
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # Clasificador de intenciones
│   │   ├── rag.py                # Pipeline RAG completo
│   │   ├── chat_service.py       # Respuestas sin RAG
│   │   ├── embeddings.py         # Generación de vectores
│   │   ├── reranker.py           # Reordenamiento
│   │   ├── chunking.py           # División de texto
│   │   ├── pdf_ingestion.py      # Ingestión automática
│   │   └── safety.py             # Validación de contenido
│   │
│   └── utils/                    # Utilidades
│       ├── __init__.py
│       └── similarity.py         # Conversión distancia/similitud
│
├── Docs/                         # PDFs 
│   ├── NormativaArgentina.pdf
│   └── ...
│
├── chroma_rag_db/                # Base vectorial 
│   └── [archivos ChromaDB]
│
├── venv/                         # Entorno virtual
│
├── frontend_streamlit.py         # Interfaz gráfica
├── .env                          # Variables de entorno
├── .gitignore                    # Archivos ignorados
├── requirements.txt              # Dependencias Python
├── pdf_tracking.json             # Tracking de PDFs procesados
├── logs.txt                      # Logs del sistema
├── README.md                     # Esta documentación
```

---

## Flujo de Funcionamiento

### Startup (Ingestión de PDFs)

```
1. Sistema inicia
2. Lee PDFs de Docs/
3. Verifica tracking (si ya están procesados)
4. Para cada PDF nuevo:
   a. Extrae texto página por página
   b. Limpia y normaliza texto
   c. Clasifica tipo de documento
   d. Divide en chunks (500 chars)
   e. Genera embeddings
   f. Guarda en ChromaDB con metadata
   g. Actualiza tracking
5. Backend listo en puerto 8000
```

### Runtime (Consulta de Usuario)

```
1. Usuario escribe pregunta en Streamlit
2. Frontend → POST /ask → Backend
3. ORQUESTADOR clasifica intención:
   
   ┌─ SALUDO → Chat directo → Respuesta amigable
   │
   ├─ TÉCNICA → RAG completo:
   │   1. Safety check
   │   2. Embed query
   │   3. Retrieve Top-10 (ChromaDB)
   │   4. Rerank Top-3 (Cohere)
   │   5. Generate (LLM + context)
   │   6. Verify groundedness
   │   7. Return respuesta + metadata
   │
   └─ FUERA DE DOMINIO → Mensaje de límites

4. Backend → JSON response → Frontend
5. Streamlit muestra respuesta + metadata
```

---

## API Endpoints

### `GET /`
Información del sistema

### `GET /health`
Health check completo

**Response:**
```json
{
  "status": "healthy",
  "documents_loaded": 5,
  "cohere_connected": true,
  "features": {
    "orchestrator": true,
    "rag": true,
    "reranking": true
  }
}
```

### `POST /ask`
Consulta principal con orquestador

**Request:**
```json
{
  "question": "¿Cómo instalo un split?"
}
```

**Response:**
```json
{
  "question": "¿Cómo instalo un split?",
  "answer": "Para instalar un equipo split...",
  "grounded": true,
  "groundedness_score": 0.85,
  "similarity_score": 0.78,
  "rerank_score": 0.92,
  "source": "rag",
  "sources": [
    {
      "filename": "manual_instalacion.pdf",
      "page_range": "12-14",
      "doc_type": "manual"
    }
  ]
}
```

---


## Troubleshooting

### "No documents found"
- Verificar que hay PDFs en `Docs/`
- Verificar que tienen texto extraíble
- Revisar `logs.txt` para errores de ingestión

### "Cohere API error"
- Verificar `COHERE_API_KEY` en `.env`
- Verificar límites de API (free tier: 1000 requests/mes)
- Verificar conexión a internet

### "ChromaDB error"
- Eliminar carpeta `chroma_rag_db/` y reiniciar
- Verificar permisos de escritura

### "PDF no se procesa"
- Verificar que el PDF no esté corrupto
- Intentar reducir `CHUNK_SIZE` en config
- Ver logs detallados en `logs.txt`

---

## Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork del repositorio
2. Crear branch: `git checkout -b feature/nueva-funcionalidad`
3. Commit: `git commit -m 'Agrega nueva funcionalidad'`
4. Push: `git push origin feature/nueva-funcionalidad`
5. Abrir Pull Request

---

## Licencia

Este proyecto está sin licencia, es un proyecto personal.

---

## Autor

**Tu Nombre**
- GitHub: [MartinRomero99](https://github.com/MartinRomero99)
- LinkedIn: [Martin Romero](https://www.linkedin.com/in/martin-romero-979799227/)
- Email: martin.rome99@gmail.com

---

## Agradecimientos

- Agradezco de corazón a **Pi Consulting** por el desafío Get Talent

---

**Versión:** 1.0.0  
**Última actualización:** Diciembre 2025