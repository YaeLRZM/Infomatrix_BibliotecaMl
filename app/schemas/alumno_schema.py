from pydantic import BaseModel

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
    id_carrera: int
    num_control: str
    semestre: str

class AlumnoResponse(BaseModel): 
    id: int
    nombre: str
    correo: str
    carrera: str
    num_control: str
    semestre: str
    fecha_creacion: str
    activo: bool

    class Config:
        orm_mode = True