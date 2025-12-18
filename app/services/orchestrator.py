# Orquestador impulsado por LLM.
# Clasifica la intención del usuario y decide qué servicio usar.

# Este componente es clave para optimizar el uso de RAG:
# - Saludos/conversación → No necesitan búsqueda en documentos
# - Preguntas técnicas → Requieren RAG completo
# - Fuera de dominio → Mensaje de límites

# Esto ahorra tokens y mejora la experiencia de usuario.
from app.core.config import co
from app.core.logger import log
from fastapi import HTTPException

def classify_intent(question: str) -> str:
    """ Clasifica la intención de la pregunta usando un LLM.
    Args:
        question: Pregunta del usuario en lenguaje natural
    Returns:
        - "saludo": Saludos, despedidas, presentaciones, agradecimientos
        - "tecnica": Preguntas técnicas sobre HVAC/aires acondicionados
        - "fuera_dominio": Cualquier otro tema no relacionado
    Example:
         classify_intent("Hola, ¿cómo estás?")
        "saludo"
         classify_intent("¿Qué presión debe tener un circuito R32?")
        "tecnica"
         classify_intent("¿Cuál es la capital de Francia?")
        "fuera_dominio"
    """
    
    # Prompt diseñado para clasificación precisa y rápida
    classification_prompt = f"""Eres un clasificador de intenciones para TecnoClima AI, un asistente técnico especializado en aires acondicionados e instalación de los mismos.
IMPORTANTE: Responde con UNA SOLA PALABRA.

Clasifica la siguiente pregunta en una de estas 3 categorías:
1. "saludo" - Si es:
   - Saludo: "hola", "buenos días", "qué tal"
   - Despedida: "adiós", "chau", "hasta luego"
   - Presentación: "quién eres", "qué haces", "en qué puedes ayudarme"
   - Agradecimiento: "gracias", "muchas gracias"
   - Conversación casual: "cómo estás", "todo bien"

2. "tecnica" - Si es sobre:
   - Aires acondicionados y refrigeración
   - Instalación, mantenimiento, reparación
   - Componentes: compresor, evaporador, condensador, válvulas
   - Refrigerantes: R32, R410A, R22
   - Diagnóstico de fallas: ruidos, fugas, no enfría
   - Normas: IRAM, ENARGAS, seguridad eléctrica
   - Procedimientos técnicos
   - Herramientas y equipamiento

3. "fuera_dominio" - Si es sobre:
   - Cualquier otro tema NO relacionado con HVAC
   - Geografía, historia, matemática, entretenimiento
   - Otros electrodomésticos (heladeras, calefones, etc.)
   - Política, deportes, cocina, etc.

Responde SOLO con una palabra: saludo, tecnica o fuera_dominio

Pregunta del usuario:
{question}

Clasificación:"""
    try:
        # Llamada al LLM para clasificar
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": classification_prompt}],
            temperature=0.1  # Baja temperatura para respuestas consistentes
        )
        # Obtener y limpiar respuesta
        intent = response.message.content[0].text.strip().lower()
        # Normalizar respuesta (por si el LLM agrega texto extra)
        if "saludo" in intent:
            intent = "saludo"
        elif "tecnica" in intent or "técnica" in intent:
            intent = "tecnica"
        elif "fuera" in intent or "dominio" in intent:
            intent = "fuera_dominio"
        else:
            # Default: si no clasifica claramente, asumir técnica (más seguro)
            log(f"ORCHESTRATOR → Clasificación ambigua: '{intent}'. Usando 'tecnica' por defecto")
            intent = "tecnica"
        # Logging para monitoreo
        log(f"ORCHESTRATOR → Pregunta: '{question[:50]}' | Intent: {intent}")
        return intent
    except Exception as e:
        # Si falla el LLM, defaultear a técnica para no romper el flujo
        log(f"ERROR en clasificación: {str(e)[:100]}. Usando 'tecnica' por defecto")
        return "tecnica"