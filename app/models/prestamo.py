# models.py
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Table, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.base import Base


class Prestamo(Base):
    __tablename__ = 'prestamos'

    prestamo_id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey('usuarios.id_usuario', ondelete='CASCADE'), nullable=False)
    libro_id = Column(Integer, ForeignKey('libros.libro_id', ondelete='CASCADE'), nullable=False)
    fecha_prestamo = Column(DateTime, server_default=func.now())
    fecha_vencimiento = Column(DateTime)
    fecha_devolucion = Column(DateTime)
    presto = Column(String(50))
    devolvio = Column(String(50))

    usuario = relationship('Usuario', back_populates='prestamos')
    libro = relationship('Libro', back_populates='prestamos')