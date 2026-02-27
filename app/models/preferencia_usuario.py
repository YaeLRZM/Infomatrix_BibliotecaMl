from sqlalchemy import Column, Integer, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.base import Base


class PreferenciaUsuario(Base):
    """
    Modelo para almacenar las preferencias de keywords de cada usuario.
    Un usuario selecciona hasta 5 keywords ordenadas por preferencia (1=más importante, 5=menos importante)
    """
    __tablename__ = 'preferencias_usuario'
    
    __table_args__ = (
        Index('idx_usuario_preferencias', 'usuario_id'),
    )

    id_preferencia = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey('usuarios.id_usuario', ondelete='CASCADE'), nullable=False)
    keyword_id = Column(Integer, ForeignKey('keywords.keyword_id', ondelete='CASCADE'), nullable=False)
    
    # Orden de preferencia 1-5 (1 = más importante)
    orden_preferencia = Column(Integer, nullable=False)
    
    # Timestamp
    fecha_creacion = Column(DateTime, server_default=func.now())
    fecha_actualizacion = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relaciones
    usuario = relationship('Usuario', back_populates='preferencias_keywords')
    keyword = relationship('Keyword')
