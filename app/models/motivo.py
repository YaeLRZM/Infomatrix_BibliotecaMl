from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.base import Base

class Motivo(Base):
    __tablename__ = "motivos"

    id_motivo = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)
    descripcion = Column(String)