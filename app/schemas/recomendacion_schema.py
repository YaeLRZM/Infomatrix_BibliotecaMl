"""
Schemas Pydantic para validación de request/response de recomendaciones
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class PreferenciaUsuarioRequest(BaseModel):
    """Request para guardar preferencias de keywords del usuario"""
    keyword_ids: List[int] = Field(
        ...,
        min_items=5,
        max_items=5,
        description="Exactamente 5 IDs de keywords ordenadas por preferencia (1=más importante)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "keyword_ids": [12, 5, 23, 8, 15]
            }
        }


class KeywordDisponible(BaseModel):
    """Respuesta para cada keyword disponible"""
    id: int
    palabra: str
    frecuencia: int
    
    class Config:
        from_attributes = True


class KeywordsDisponiblesResponse(BaseModel):
    """Response con lista de keywords disponibles"""
    total: int
    keywords: List[KeywordDisponible]
    
    class Config:
        json_schema_extra = {
            "example": {
                "total": 150,
                "keywords": [
                    {"id": 1, "palabra": "Machine Learning", "frecuencia": 234},
                    {"id": 2, "palabra": "Python", "frecuencia": 567}
                ]
            }
        }


class RecomendacionLibro(BaseModel):
    """Detalle de un libro recomendado"""
    libro_id: int
    titulo: str
    autor: str
    url_imagen: Optional[str] = None
    score_final: float = Field(..., ge=0, le=100, description="Score final 0-100")
    score_colaborativo: float = Field(ge=0, le=100)
    score_contenido: float = Field(ge=0, le=100)
    score_popularidad: float = Field(ge=0, le=100)
    razon: str = Field(..., description="Razón legible porla recomendación")
    keywords_match: List[str] = Field(default=[], description="Keywords que hacen match")
    fecha_generacion: Optional[str] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "libro_id": 45,
                "titulo": "Machine Learning Mastery",
                "autor": "John Doe",
                "url_imagen": "https://...",
                "score_final": 92,
                "score_colaborativo": 95,
                "score_contenido": 88,
                "score_popularidad": 85,
                "razon": "Usuarios similares también leyeron este libro",
                "keywords_match": ["Machine Learning", "Python"],
                "fecha_generacion": "2026-02-27T10:30:00"
            }
        }


class RecomendacionesResponse(BaseModel):
    """Response con lista de recomendaciones"""
    usuario_id: int
    total: int
    recomendaciones: List[RecomendacionLibro]
    fecha_generacion: str
    desde_cache: bool = Field(default=False, description="True si viene de caché, False si fue recalculado")
    
    class Config:
        json_schema_extra = {
            "example": {
                "usuario_id": 1,
                "total": 15,
                "recomendaciones": [...],
                "fecha_generacion": "2026-02-27T10:30:00",
                "desde_cache": False
            }
        }


class EntrenamillentoEstado(BaseModel):
    """Estado actual del modelo ML"""
    estado: str = Field(..., description="Estado: 'en_progreso', 'completado', 'error'")
    fecha_inicio: Optional[str] = None
    fecha_fin: Optional[str] = None
    libros_procesados: int = 0
    usuarios_procesados: int = 0
    scores_generados: int = 0
    precision: Optional[float] = None
    version_algoritmo: str
    siguiente_entrenamiento: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "estado": "completado",
                "fecha_inicio": "2026-02-27T00:00:00",
                "fecha_fin": "2026-02-27T00:15:30",
                "libros_procesados": 1250,
                "usuarios_procesados": 348,
                "scores_generados": 5220,
                "precision": 0.87,
                "version_algoritmo": "1.0",
                "siguiente_entrenamiento": "2026-02-28T00:00:00"
            }
        }


class PreferenciaGuardada(BaseModel):
    """Response al guardar preferencias"""
    usuario_id: int
    total_guardadas: int
    keywords: List[dict]
    mensaje: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "usuario_id": 1,
                "total_guardadas": 5,
                "keywords": [
                    {"id": 12, "palabra": "Machine Learning", "orden": 1},
                    {"id": 5, "palabra": "Python", "orden": 2}
                ],
                "mensaje": "Preferencias guardadas exitosamente"
            }
        }
