# models.py (fragmento de autor.py)
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base

# Tabla de asociación (muchos a muchos)
class libros_autores(Base):
    __tablename__ = 'libros_autores'
    libro_id = Column(Integer, ForeignKey('libros.libro_id', ondelete='CASCADE'), primary_key=True)
    autor_id = Column(Integer, ForeignKey('autores.autor_id', ondelete='CASCADE'), primary_key=True)
    orden = Column(Integer, default=1)


class Autor(Base):
    __tablename__ = 'autores'

    autor_id = Column(Integer, primary_key=True, autoincrement=True)
    nombre_normalizado = Column(String(200), unique=True, nullable=False)
    nombre_original = Column(String(500))

    # Relación muchos a muchos con Libro a través de la tabla asociativa
    libros = relationship('Libro', secondary='libros_autores', back_populates='autores')