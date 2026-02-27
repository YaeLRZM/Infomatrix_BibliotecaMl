"""
Schema Pydantic para Preferencias de Usuario
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class PreferenciaUsuarioSchema(BaseModel):
    """Schema para una preferencia individual de usuario"""
    id_preferencia: int
    usuario_id: int
    keyword_id: int
    orden_preferencia: int = Field(..., ge=1, le=5)
    fecha_creacion: datetime
    
    class Config:
        from_attributes = True


class GrabarPreferenciasRequest(BaseModel):
    """Request para grabar 5 keywords como preferencias"""
    keyword_ids: List[int] = Field(
        ...,
        min_items=5,
        max_items=5,
        description="Exactamente 5 IDs de keywords en orden de preferencia"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "keyword_ids": [1, 5, 12, 8, 23]
            }
        }


class PreferenciaDetalle(BaseModel):
    """Detalle de una preferencia guardada"""
    id: int
    palabra: str
    orden: int = Field(..., ge=1, le=5)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "palabra": "Machine Learning",
                "orden": 1
            }
        }


class VerificarPreferenciasResponse(BaseModel):
    """Response que devuelve preferencias actuales del usuario"""
    usuario_id: int
    tiene_preferencias: bool
    total: int
    preferencias: List[PreferenciaDetalle]
    
    class Config:
        json_schema_extra = {
            "example": {
                "usuario_id": 1,
                "tiene_preferencias": True,
                "total": 5,
                "preferencias": [
                    {"id": 1, "palabra": "Machine Learning", "orden": 1},
                    {"id": 5, "palabra": "Python", "orden": 2}
                ]
            }
        }
