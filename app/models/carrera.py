from sqlalchemy import Column, Integer, String
from app.database.base import Base

class Carrera(Base):
    __tablename__ = "carreras"
    id_carrera = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)
    codigo = Column(String, unique=True, index=True)

    