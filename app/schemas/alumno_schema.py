from pydantic import BaseModel
from typing import Optional

class AlumnoCreate(BaseModel):
    nombre: str
    correo: str
    password: str
    id_carrera: int
    num_control: str
    semestre: str
    fecha_creacion: str
    activo: bool

class AlumnoUpdate(BaseModel):
    nombre: Optional[str] = None
    correo: Optional[str] = None
    id_carrera: Optional[int] = None
    num_control: Optional[str] = None
    semestre: Optional[str] = None
    password: Optional[str] = None
    

class AlumnoResponse(BaseModel): 
    id: int
    nombre: str
    correo: str
    carrera: str
    id_carrera: int
    num_control: str
    semestre: str
    fecha_creacion: str
    activo: bool

    class Config:
        from_attributes = True