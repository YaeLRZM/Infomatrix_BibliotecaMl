from pydantic import BaseModel
from typing import Optional

class EntradaCreate(BaseModel):
    num_control: str
    id_metodo_acceso: int  
    id_motivo: Optional[int] = None 

class EntradaResponse(BaseModel):
    id_entrada: int
    num_control: str
    nombre_alumno: str
    metodo_acceso: str
    motivo: Optional[str]
    fecha_hora_entrada: str
    acceso_valido: bool

    class Config:
        from_attributes = True