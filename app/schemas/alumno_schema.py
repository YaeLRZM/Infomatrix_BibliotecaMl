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