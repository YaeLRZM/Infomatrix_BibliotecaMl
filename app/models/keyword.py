from app.database.base import Base
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

class libros_keywords(Base):
    __tablename__ = 'libros_keywords'
    libro_id = Column(Integer, ForeignKey('libros.libro_id', ondelete='CASCADE'), primary_key=True)
    keyword_id = Column(Integer, ForeignKey('keywords.keyword_id', ondelete='CASCADE'), primary_key=True)

class Keyword(Base):
    __tablename__ = 'keywords'
    keyword_id = Column(Integer, primary_key=True, autoincrement=True)
    palabra = Column(String(100), unique=True, nullable=False)
    libros = relationship('Libro', secondary='libros_keywords', back_populates='keywords')