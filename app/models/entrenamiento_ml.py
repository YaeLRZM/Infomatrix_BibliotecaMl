from sqlalchemy import Column, Integer, DateTime, String, Float, Text, Index
from sqlalchemy.sql import func
from app.database.base import Base


class EntrenabilidadML(Base):
    """
    Modelo para registrar y auditar cada entrenamiento del modelo de Machine Learning.
    Registra métricas y estado de cada ejecución del algoritmo k-NN colaborativo.
    
    Se ejecuta automáticamente cada 24 horas mediante APScheduler.
    """
    __tablename__ = 'entrenamientos_ml'
    
    __table_args__ = (
        Index('idx_fecha_inicio_desc', 'fecha_inicio'),
        Index('idx_estado', 'estado'),
    )

    id_entrenamiento = Column(Integer, primary_key=True, autoincrement=True)
    
    # Timestamps
    fecha_inicio = Column(DateTime, server_default=func.now())
    fecha_fin = Column(DateTime, nullable=True)
    
    # Estadísticas de procesamiento
    libros_procesados = Column(Integer, default=0)
    usuarios_procesados = Column(Integer, default=0)
    scores_generados = Column(Integer, default=0)
    
    # Métricas de calidad
    # Precisión se calcula validando recomendaciones vs. préstamos posteriores
    precision = Column(Float, nullable=True)  # 0-1
    recall = Column(Float, nullable=True)     # 0-1
    f1_score = Column(Float, nullable=True)   # 0-1
    
    # Estado del entrenamiento
    # Estados: 'en_progreso', 'completado', 'error'
    estado = Column(String(50), default='en_progreso')
    
    # Mensajes de error si aplica
    mensaje_error = Column(Text, nullable=True)
    
    # Detalles técnicos
    version_algoritmo = Column(String(50), default='1.0')
    k_vecinos_utilizado = Column(Integer, default=5)
    ponderaciones = Column(String(500), default='0.6_colab,0.3_contenido,0.1_popularidad')
