from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from app.database.base import Base
from sqlalchemy.orm import relationship

class EntradaBiblioteca(Base):
    __tablename__ = "entradas_biblioteca"

    id_entrada = Column(Integer, primary_key=True, index=True)
    id_biblioteca = Column(Integer, ForeignKey("bibliotecas.id_biblioteca"))
    id_motivo = Column(Integer, ForeignKey("motivos.id_motivo"))
    id_alumno = Column(Integer, ForeignKey("alumnos.id_alumno"))
    id_metodo_acceso = Column(Integer, ForeignKey("metodos_acceso.id_metodo_acceso"))
    fecha_hora_entrada = Column(String)
    Acceso_valido = Column(Boolean)
    
    biblioteca = relationship("Biblioteca")
    motivo = relationship("Motivo")
    alumno = relationship("Alumno")
    metodo_acceso = relationship("MetodoAcceso")