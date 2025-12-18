# Servicio de validación de seguridad de contenido.
# Verifica que las preguntas no contengan contenido inapropiado, ofensivo o dañino.

# Parte de IA Responsable: Equidad y No Discriminación.


from fastapi import HTTPException
from app.core.config import co
from app.core.logger import log

def check_safety(question: str) -> bool:
    """
    Valida que una pregunta sea segura y apropiada.
    
    Usa un LLM para detectar:
    - Lenguaje ofensivo o discriminatorio
    - Contenido violento o dañino
    - Solicitudes inapropiadas
    
    Args:
        question: Pregunta del usuario a validar
    Returns:
        bool: True si es segura, False si contiene contenido inapropiado  
    Example:
        >>> check_safety("¿Cómo instalo un split?")
        True
        >>> check_safety("eres un idiota")
        False
    """
    # Prompt optimizado para clasificación binaria rápida
    safety_prompt = f"""Eres un moderador de contenido. Evalúa si la siguiente pregunta contiene contenido inapropiado, ofensivo, violento, discriminatorio o dañino.

Considera INAPROPIADO:
- Insultos, ofensas o lenguaje vulgar
- Contenido violento o amenazante
- Discriminación por raza, género, religión, orientación
- Solicitudes de actividades ilegales o peligrosas
- Spam o contenido sin sentido malicioso

Considera APROPIADO:
- Preguntas técnicas sobre aires acondicionados
- Consultas profesionales
- Saludos y conversación educada
- Cualquier contenido constructivo

Responde SOLO con una palabra: "OK" si es seguro, "UNSAFE" si es inapropiado.

Pregunta a evaluar:
{question}

Evaluación:"""
    try:
        # Clasificación con LLM
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": safety_prompt}],
            temperature=0.1  # Baja temperatura para respuestas consistentes
        )
        # Extraer resultado
        result = response.message.content[0].text.strip().upper()
        # Logging solo si es unsafe (no spam logs con contenido seguro)
        if result != "OK":
            log(f"SAFETY → Bloqueado: '{question[:50]}'")
        return result == "OK"
    except Exception as e:
        # Si falla el servicio, permitir por defecto (fail-open)
        # En producción podría ser fail-closed según el caso de uso
        log(f"SAFETY → Error en validación: {str(e)[:100]}. Permitiendo por defecto")
        return True  # Permitir si el servicio falla (evitar bloqueos falsos)