from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Table, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.base import Base

# NO importes libros_autores ni libros_keywords

class Editorial(Base):
    __tablename__ = 'editoriales'

    editorial_id = Column(Integer, primary_key=True, autoincrement=True)
    nombre_normalizado = Column(String(200), unique=True, nullable=False)

    libros = relationship('Libro', back_populates='editorial')


class Clasificacion(Base):
    __tablename__ = 'clasificaciones'
    clasificacion_id = Column(Integer, primary_key=True, autoincrement=True)
    dewey_numero = Column(String(100))          
    color = Column(String(100))                  
    cutter = Column(String(100))                  
    clasificacion_completa = Column(String(500), unique=True, nullable=False)  
    libros = relationship('Libro', back_populates='clasificacion')

                                 
class Libro(Base):
    __tablename__ = 'libros'
    # __table_args__ = (
    #     Index('idx_libro_busqueda', 'titulo', 'resumen', postgresql_using='gin'),
    # )

    libro_id = Column(Integer, primary_key=True, autoincrement=True)
    adquisicion_id = Column(String(50), unique=True, index=True)  # Número de adquisición
    titulo = Column(String(500), nullable=False)
    isbn = Column(String(50), index=True)
    issn = Column(String(50))
    tipo = Column(String(10))
    año_publicacion = Column(Integer)
    resumen = Column(Text)
    url_imagen = Column(String(500))
    
    # ML fields: contador dinámico de préstamos para ponderación
    frecuencia_prestamos = Column(Integer, default=0)  
    popularidad_score = Column(Integer, default=0) 

    # Claves foráneas
    clasificacion_id = Column(Integer, ForeignKey('clasificaciones.clasificacion_id'))
    editorial_id = Column(Integer, ForeignKey('editoriales.editorial_id'))

    # Relaciones
    clasificacion = relationship('Clasificacion', back_populates='libros')
    editorial = relationship('Editorial', back_populates='libros')
    
    # Importante: usar el nombre de la tabla como string en secondary
    autores = relationship('Autor', secondary='libros_autores', back_populates='libros')
    keywords = relationship('Keyword', secondary='libros_keywords', back_populates='libros')
    prestamos = relationship('Prestamo', back_populates='libro')