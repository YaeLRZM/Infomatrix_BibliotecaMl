from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.base import Base
from sqlalchemy.orm import relationship

class Alumno(Base):
    __tablename__ = "alumnos"

    id_alumno = Column(Integer, primary_key=True, index=True)
    id_persona = Column(Integer, ForeignKey("personas.id_persona"))
    id_carrera = Column(Integer, ForeignKey("carreras.id_carrera"))
    num_control = Column(String, unique=True, index=True)
    semestre = Column(String)

    carrera = relationship("Carrera")
    persona = relationship("Persona")