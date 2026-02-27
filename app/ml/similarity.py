"""
Módulo de Cálculo de Similitud para k-NN Colaborativo
Implementa métricas de similitud entre usuarios y vectores.
"""

import numpy as np
from typing import List, Tuple
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances


class SimilarityCalculator:
    """
    Calcula similitud entre usuarios y entre usuarios y libros.
    Utiliza:
    - Similitud del coseno para perfiles de usuario (rápido, preciso)
    - Distancia euclidiana para scores k-NN
    """
    
    @staticmethod
    def similitud_coseno(vector1: np.ndarray, vector2: np.ndarray) -> float:
        """
        Calcula similitud del coseno entre dos vectores.
        Rango: [-1, 1], donde 1 = idéntico, -1 = opuesto, 0 = ortogonal
        
        En nuestro caso esperamos valores [0, 1] ya que vectores son no-negativos.
        
        Args:
            vector1: np.ndarray
            vector2: np.ndarray
            
        Returns:
            float en rango [0, 1]
        """
        norm1 = np.linalg.norm(vector1)
        norm2 = np.linalg.norm(vector2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        dot_product = np.dot(vector1, vector2)
        similarity = dot_product / (norm1 * norm2)
        
        # Normalizar a [0, 1]
        return (similarity + 1) / 2
    
    @staticmethod
    def distancia_euclidiana(vector1: np.ndarray, vector2: np.ndarray) -> float:
        """
        Calcula distancia euclidiana entre dos vectores.
        
        Args:
            vector1: np.ndarray
            vector2: np.ndarray
            
        Returns:
            float >= 0 (distancia)
        """
        return float(np.linalg.norm(vector1 - vector2))
    
    @staticmethod
    def distancia_a_similitud(distancia: float, max_distancia: float = 10.0) -> float:
        """
        Convierte distancia a similitud invertida.
        Menor distancia = mayor similitud
        
        Formula: similitud = 1 / (1 + distancia/max_distancia)
        
        Args:
            distancia: float
            max_distancia: float, parámetro de escala
            
        Returns:
            float en rango [0, 1]
        """
        return 1.0 / (1.0 + (distancia / max_distancia))
    
    @staticmethod
    def k_vecinos(
        usuario_vector: np.ndarray,
        usuarios_matriz: np.ndarray,
        usuario_ids: List[int],
        usuario_actual_id: int,
        k: int = 5
    ) -> List[Tuple[int, float]]:
        """
        Encuentra los k vecinos más cercanos en base a similitud coseno.
        
        Args:
            usuario_vector: np.ndarray del usuario actual
            usuarios_matriz: np.ndarray de shape (n_usuarios, n_features)
            usuario_ids: List[int] con IDs de usuarios
            usuario_actual_id: int, ID del usuario actual (se excluye)
            k: int, número de vecinos (default=5)
            
        Returns:
            List[Tuple[int, float]]: [(usuario_id, similitud), ...] ordenado por similitud desc
        """
        similitudes = []
        
        for i, uid in enumerate(usuario_ids):
            # No incluir al usuario actual
            if uid == usuario_actual_id:
                continue
            
            otro_vector = usuarios_matriz[i]
            similitud = SimilarityCalculator.similitud_coseno(usuario_vector, otro_vector)
            similitudes.append((uid, similitud))
        
        # Ordenar por similitud descendente y tomar top k
        similitudes.sort(key=lambda x: x[1], reverse=True)
        return similitudes[:k]
    
    @staticmethod
    def similitud_libro_usuario(
        libro_vector: np.ndarray,
        usuario_vector: np.ndarray
    ) -> float:
        """
        Calcula similitud entre un libro y un usuario.
        Se usa para content-based filtering.
        
        Usa dot product porque ambos son vectores de keywords
        normalizados en [0, 1].
        
        Args:
            libro_vector: np.ndarray binario (keywords del libro)
            usuario_vector: np.ndarray de preferencias del usuario
            
        Returns:
            float en rango [0, 1]
        """
        # Similitud: intersection / union (Jaccard modificado)
        intersection = np.sum(np.minimum(libro_vector, usuario_vector))
        union = np.sum(np.maximum(libro_vector, usuario_vector))
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    @staticmethod
    def matriz_similitudes(
        usuarios_matriz: np.ndarray,
        usuario_ids: List[int]
    ) -> np.ndarray:
        """
        Calcula matriz completa de similitud usuario-usuario.
        Útil para análisis y debugging.
        
        Args:
            usuarios_matriz: np.ndarray de shape (n_usuarios, n_features)
            usuario_ids: List[int]
            
        Returns:
            np.ndarray matriz simétrica de shape (n_usuarios, n_usuarios)
        """
        n = len(usuario_ids)
        matriz = np.zeros((n, n))
        
        for i in range(n):
            for j in range(i, n):
                sim = SimilarityCalculator.similitud_coseno(
                    usuarios_matriz[i],
                    usuarios_matriz[j]
                )
                matriz[i, j] = sim
                matriz[j, i] = sim
        
        return matriz
    
    @staticmethod
    def normalizar_scores(scores: np.ndarray) -> np.ndarray:
        """
        Normaliza un array de scores a rango [0, 100].
        
        Args:
            scores: np.ndarray
            
        Returns:
            np.ndarray normalizado a [0, 100]
        """
        min_val = scores.min()
        max_val = scores.max()
        
        if max_val - min_val == 0:
            return scores
        
        normalized = (scores - min_val) / (max_val - min_val) * 100
        return normalized
