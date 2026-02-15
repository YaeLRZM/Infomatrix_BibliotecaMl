from pydantic import BaseModel, Field

class CarreraCreate(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=100)
    codigo: str = Field(..., min_length=2, max_length=10)

class CarreraResponse(BaseModel):
    id_carrera: int
    nombre: str
    codigo: str

    class Config:
        from_attributes = True