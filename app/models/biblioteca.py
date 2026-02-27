from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.base import Base
from sqlalchemy.orm import relationship

class Biblioteca(Base):
    __tablename__ = "bibliotecas" 

    id_biblioteca = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)
    clave= Column(String, unique=True, index=True)
    direccion = Column(String)
    