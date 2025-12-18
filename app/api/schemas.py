# Esquemas Pydantic para validación de datos de entrada/salida.
# Define la estructura de requests y responses de la API.
from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    #Modelo para consultas con orquestador. Acepta cualquier pregunta en lenguaje natural.
    question: str = Field(
        ..., 
        min_length=1,
        description="Pregunta del usuario en lenguaje natural",
        example="Cómo diagnostico un compresor que no arranca?"
    )

    class Config:
        json_schema_extra = {
            "examples": [
                {"question": "Hola, ¿cómo estás?"},
                {"question": "¿Qué causa que un evaporador se congele?"},
                {"question": "¿Cuál es la capital de Francia?"}
            ]
        }

# class UploadRequest(BaseModel):
#    """ Modelo para carga de documentos. """
#    title: str = Field(
#        ..., 
#        min_length=1,
#        description="Título del documento técnico",
#        example="Manual de Instalación Split BGH"
#    )
#    content: str = Field(
#        ..., 
#        min_length=1,
#        description="Contenido completo del documento",
#        example="El equipo split consta de dos unidades..."
#    )
#
#    class Config:
#        json_schema_extra = {
#            "example": {
#                "title": "Norma IRAM 2404 - Fragmento",
#                "content": "La distancia mínima entre unidad interior y techo debe ser de 15cm. El equipo debe instalarse a una altura mínima de 2.5 metros..."
#            }
#        }

# class GenerateEmbeddingsRequest(BaseModel):
#    """
#    Modelo para generación de embeddings individual.
#    """
#    document_id: str = Field(
#        ...,
#        description="UUID del documento a procesar",
#        example="a1b2c3d4-5e6f-7g8h-9i0j-k1l2m3n4o5p6"
#    )

#class SearchRequest(BaseModel):
#    """
#    Modelo para búsqueda semántica.
#    """
#    query: str = Field(
#        ..., 
#        min_length=1,
#        description="Consulta de búsqueda en lenguaje natural",
#        example="¿Cuál es la presión correcta para R410A?"
#    )
#
#    class Config:
#        json_schema_extra = {
#            "example": {
#                "query": "¿Qué medidas de seguridad debo tomar antes de soldar cañerías?"
#            }
#        }


