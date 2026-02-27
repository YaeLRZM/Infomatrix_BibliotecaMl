"""
Paquete de Machine Learning - Motor de Recomendaciones k-NN Colaborativo
"""

from app.ml.vectorizer import VectorizerML
from app.ml.similarity import SimilarityCalculator
from app.ml.recommendation_engine import RecommendationEngine
from app.ml.training import entrenar_modelo_completo, obtener_estado_entrenamiento

__all__ = [
    'VectorizerML',
    'SimilarityCalculator',
    'RecommendationEngine',
    'entrenar_modelo_completo',
    'obtener_estado_entrenamiento'
]
