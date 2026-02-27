from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime, Index, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.base import Base


class ScoreLibro(Base):
    """
    Modelo para cachear los scores de recomendación de libros para cada usuario.
    Se calcula por el algoritmo k-NN colaborativo + filtro de contenido.
    Se regenera en entrenamientos automáticos (cada 24 horas).
    
    Score final es ponderado:
    - 60% score_colaborativo (k-NN)
    - 30% score_contenido (keywords matching)
    - 10% score_popularidad (frecuencia de préstamos)
    """
    __tablename__ = 'scores_libros'
    
    __table_args__ = (
        Index('idx_usuario_libro_scores', 'usuario_id', 'libro_id'),
        Index('idx_score_final_desc', 'score_final'),
    )

    id_score = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey('usuarios.id_usuario', ondelete='CASCADE'), nullable=False)
    libro_id = Column(Integer, ForeignKey('libros.libro_id', ondelete='CASCADE'), nullable=False)
    
    # Scores individuales (0-100)
    score_colaborativo = Column(Float, default=0.0)  # k-NN: similitud con usuarios parecidos
    score_contenido = Column(Float, default=0.0)     # Matching keywords usuario vs libro
    score_popularidad = Column(Float, default=0.0)   # Normalizado por frecuencia de préstamos
    
    # Score final híbrido ponderado 
    score_final = Column(Float, nullable=False)
    
    # Razón legible para el usuario
    razon_recomendacion = Column(Text, nullable=True)
    
    # Timestamps
    fecha_calculo = Column(DateTime, server_default=func.now())
    fecha_actualizacion = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relaciones
    usuario = relationship('Usuario', back_populates='scores_libros')
    libro = relationship('Libro')
