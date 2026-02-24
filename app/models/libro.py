from sqlalchemy import Column, Integer, String, Text, Date, Numeric, Boolean, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database.base import Base

class Libro(Base):
    __tablename__ = "libros"

    # Identificadores
    libro_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    isbn = Column(String(20), unique=True)
    isbn13 = Column(String(20), unique=True)
    
    # Información básica
    titulo = Column(String(500), nullable=False)
    titulo_original = Column(String(500))
    subtitulo = Column(String(500))
    
    # Relaciones (IDs)
    autor_principal_id = Column(UUID(as_uuid=True), ForeignKey("autores.autor_id"))
    editorial_id = Column(UUID(as_uuid=True), ForeignKey("editoriales.editorial_id"))  # Asumiendo tabla editoriales
    
    # Metadatos descriptivos
    descripcion = Column(Text)
    sinopsis = Column(Text)
    paginas = Column(Integer)
    idioma = Column(String(50), server_default="español")
    
    # Fechas
    fecha_publicacion = Column(Date)
    fecha_edicion = Column(Date)
    
    # Identificadores externos
    google_books_id = Column(String(100))
    open_library_id = Column(String(100))
    goodreads_id = Column(String(100))
    
    # Calificaciones agregadas
    promedio_calificacion = Column(Numeric(3, 2), server_default="0.0")
    total_calificaciones = Column(Integer, server_default="0")
    total_resenas = Column(Integer, server_default="0")
    
    # Popularidad y métricas
    popularidad_score = Column(Numeric(5, 2), server_default="0.0")
    veces_recomendado = Column(Integer, server_default="0")
    veces_visto = Column(Integer, server_default="0")
    
    # Clasificación
    edad_recomendada = Column(String(50))  # 'adulto', 'joven', 'infantil'
    contenido_explicito = Column(Boolean, server_default="false")
    
    # Estado
    fuente_datos = Column(String(50), server_default="api")  # 'api', 'manual', 'usuario'
    verificado = Column(Boolean, server_default="false")
    activo = Column(Boolean, server_default="true")
    
    # Timestamps
    fecha_creacion = Column(Date, server_default=text("CURRENT_TIMESTAMP"))
    fecha_actualizacion = Column(Date, server_default=text("CURRENT_TIMESTAMP"))
    
    # Relaciones
    autor_principal = relationship("Autor", foreign_keys=[autor_principal_id])
    editorial = relationship("Editorial")
    portadas = relationship("LibroPortada", back_populates="libro", cascade="all, delete-orphan")
    autores_secundarios = relationship("LibroAutor", back_populates="libro", cascade="all, delete-orphan")
    generos = relationship("LibroGenero", back_populates="libro", cascade="all, delete-orphan")
    
    # Índices compuestos para búsqueda de texto completo
    __table_args__ = (
        Index('idx_libro_titulo', titulo),
        Index('idx_libro_autor', autor_principal_id),
        Index('idx_libro_popularidad', popularidad_score.desc()),
        Index('idx_libro_fecha', fecha_publicacion.desc()),
        Index('idx_libro_calificacion', promedio_calificacion.desc()),
        Index('idx_libros_busqueda', 
              text("to_tsvector('spanish', titulo || ' ' || COALESCE(descripcion, ''))"),
              postgresql_using='gin'),
    )


class LibroPortada(Base):
    __tablename__ = "libro_portadas"
    
    portada_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    libro_id = Column(UUID(as_uuid=True), ForeignKey("libros.libro_id", ondelete="CASCADE"))
    
    url_portada = Column(String(500))
    tamano = Column(String(20))  # 'pequena', 'mediana', 'grande'
    tipo = Column(String(50))    # 'thumbnail', 'small', 'medium', 'large'
    
    es_principal = Column(Boolean, server_default="false")
    
    # Relaciones
    libro = relationship("Libro", back_populates="portadas")
    
    # Índices
    __table_args__ = (
        Index('idx_libro_portadas', libro_id),
    )


class Autor(Base):
    __tablename__ = "autores"
    
    autor_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    nombre = Column(String(200), nullable=False)
    nombre_completo = Column(String(500))
    
    # Biografía
    biografia = Column(Text)
    fecha_nacimiento = Column(Date)
    fecha_fallecimiento = Column(Date)
    lugar_nacimiento = Column(String(500))
    
    # Identificadores externos
    wikipedia_id = Column(String(100))
    goodreads_autor_id = Column(String(100))
    
    # Estadísticas
    total_libros = Column(Integer, server_default="0")
    seguidores = Column(Integer, server_default="0")
    popularidad_score = Column(Numeric(5, 2), server_default="0.0")
    
    # Metadatos
    activo = Column(Boolean, server_default="true")
    fecha_creacion = Column(Date, server_default=text("CURRENT_TIMESTAMP"))
    
    # Relaciones
    libros_principales = relationship("Libro", foreign_keys="Libro.autor_principal_id")
    libros_secundarios = relationship("LibroAutor", back_populates="autor", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index('idx_autor_nombre', nombre),
        Index('idx_autor_popularidad', popularidad_score.desc()),
        Index('idx_autores_busqueda',
              text("to_tsvector('spanish', nombre || ' ' || COALESCE(biografia, ''))"),
              postgresql_using='gin'),
    )


class LibroAutor(Base):
    __tablename__ = "libro_autores"
    
    libro_autor_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    libro_id = Column(UUID(as_uuid=True), ForeignKey("libros.libro_id", ondelete="CASCADE"))
    autor_id = Column(UUID(as_uuid=True), ForeignKey("autores.autor_id", ondelete="CASCADE"))
    
    tipo_autor = Column(String(50), server_default="principal")  # 'principal', 'coautor', 'traductor'
    orden = Column(Integer, server_default="1")
    
    # Relaciones
    libro = relationship("Libro", back_populates="autores_secundarios")
    autor = relationship("Autor", back_populates="libros_secundarios")
    
    # Índices y constraints
    __table_args__ = (
        Index('idx_libro_autor', libro_id, autor_id),
        Index('idx_autor_libro', autor_id, libro_id),
        Index('idx_libro_autor_tipo', libro_id, tipo_autor),
    )


class Genero(Base):
    __tablename__ = "generos"
    
    genero_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text)
    
    # Jerarquía de géneros
    genero_padre_id = Column(UUID(as_uuid=True), ForeignKey("generos.genero_id"))
    nivel = Column(Integer, server_default="1")
    
    # Popularidad
    total_libros = Column(Integer, server_default="0")
    popularidad_score = Column(Numeric(5, 2), server_default="0.0")
    
    # Metadata
    activo = Column(Boolean, server_default="true")
    
    # Relaciones
    genero_padre = relationship("Genero", remote_side=[genero_id])
    libros = relationship("LibroGenero", back_populates="genero", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index('idx_genero_nombre', nombre),
        Index('idx_genero_jerarquia', genero_padre_id, nivel),
    )


class LibroGenero(Base):
    __tablename__ = "libro_generos"
    
    libro_genero_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    libro_id = Column(UUID(as_uuid=True), ForeignKey("libros.libro_id", ondelete="CASCADE"))
    genero_id = Column(UUID(as_uuid=True), ForeignKey("generos.genero_id", ondelete="CASCADE"))
    
    relevancia = Column(Numeric(3, 2), server_default="1.0")  # 0.0 a 1.0
    fuente = Column(String(50), server_default="api")  # 'api', 'manual', 'ia'
    
    # Relaciones
    libro = relationship("Libro", back_populates="generos")
    genero = relationship("Genero", back_populates="libros")
    
    # Índices y constraints
    __table_args__ = (
        Index('idx_libro_genero', libro_id, genero_id),
        Index('idx_genero_libro', genero_id, libro_id),
    )

class Editorial(Base):
    __tablename__ = 'editoriales'
    editorial_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    nombre = Column(String(200), nullable=False, unique=True)