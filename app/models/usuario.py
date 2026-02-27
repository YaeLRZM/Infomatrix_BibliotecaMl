from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from app.database.base import Base
from sqlalchemy.orm import relationship


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    id_persona = Column(Integer, ForeignKey("personas.id_persona"))
    password = Column(String)
    activo = Column(Boolean, default=True)

    # Relaciones
    prestamos = relationship('Prestamo', back_populates='usuario')
    preferencias_keywords = relationship('PreferenciaUsuario', back_populates='usuario', cascade='all, delete-orphan')
    scores_libros = relationship('ScoreLibro', back_populates='usuario', cascade='all, delete-orphan')