from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from app.database.base import Base

class MetodoAcceso(Base):
    __tablename__ = "metodos_acceso"

    id_metodo_acceso = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)