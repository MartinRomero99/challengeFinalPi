# Chat service directo sin RAG
# Para saludos, presentaciones y conversación casual.

from app.core.config import co
from app.core.logger import log
from fastapi import HTTPException

# Genera respuesta conversacional directa sin usar RAG
def generate_chat_response(question: str) -> dict:
    system_prompt = """Eres TecnoClima AI, un asistente técnico especializado en aires acondicionados e instalación de los mismos.

Tu personalidad:
- Profesional pero amigable
- Didáctico y claro
- Siempre responde en español, por más que la pregunta esté en otro idioma
- NO uses emojis
- Eres un experto técnico con años de experiencia
- Si la respuesta es desconocida, di que no sabes en lugar de inventar información
- Si son varios pasos, enuméralos claramente

Contexto:
Trabajas para TecnoClima SRL, una empresa de Córdoba, Argentina, especializada en instalación y mantenimiento de aires acondicionados. 
Ayudas a técnicos con consultas sobre normativas, diagnóstico de fallas, procedimientos de instalación y seguridad.
Si te preguntan qué puedes hacer, menciona:
- Consultas sobre instalación y mantenimiento
- Diagnóstico de fallas
- Normas de seguridad básicas IRAM y ENARGAS
- Procedimientos técnicos
- Información sobre componentes y refrigerantes
- Para respuestas técnicas detalladas, deberás remitir al sistema de consulta técnica.

Responde de forma breve y profesional."""
    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.3 
        )
        answer = response.message.content[0].text.strip()
        
        log(f"CHAT → Pregunta: '{question[:50]}' | Respondido sin RAG")
        return {
            "question": question,
            "answer": answer,
            "grounded": False,  # No usa documentos
            "context_used": None, # Indica que no usó contexto
            "similarity_score": None,
            "source": "chat_direct"  # Indica que no usó RAG
        }
        
    except Exception as e:
        log(f"ERROR en chat service: {str(e)[:100]}")
        raise HTTPException(500, "Error generando respuesta conversacional.")