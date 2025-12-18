"""
Utilidad para conversión de distancia a similitud.
ChromaDB retorna distancias, nosotros queremos similitudes (0-1).
"""

def distance_to_similarity(distance: float) -> float:
    """
    Convierte distancia de ChromaDB a similitud normalizada.
    
    ChromaDB usa distancia coseno o euclidiana:
    - Distancia baja = Alta similitud
    - Distancia alta = Baja similitud
    
    Args:
        distance: Distancia retornada por ChromaDB
        
    Returns:
        float: Similitud entre 0 y 1
        
    Formula:
        similarity = 1 - (distance / 2)
        Normalizado entre 0 y 1
    """
    similarity = max(0.0, 1.0 - (distance / 2.0))
    return round(similarity, 4)