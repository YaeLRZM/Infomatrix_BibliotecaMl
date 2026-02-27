"""
Módulo de Feature Engineering para Machine Learning
Convierte datos de usuarios y libros en vectores numéricos para cálculos de similitud.
"""

import numpy as np
from typing import Dict, List, Tuple, Set
from sqlalchemy.orm import Session
from app.models.usuario import Usuario
from app.models.libro import Libro
from app.models.prestamo import Prestamo
from app.models.preferencia_usuario import PreferenciaUsuario
from app.models.keyword import Keyword


class VectorizerML:
    """
    Crea vectores de características (features) para:
    1. Usuario-Keyword: matriz de preferencias del usuario
    2. Usuario-Préstamos: histórico de comportamiento
    3. Libro-Keyword: características del contenido
    
    Utiliza TF-IDF normalizado y vectorización one-hot.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.keywords_map: Dict[int, int] = {}  # keyword_id -> índice
        self.usuarios_map: Dict[int, int] = {}  # usuario_id -> índice
        self._build_maps()
    
    def _build_maps(self):
        """Construye mapeos de IDs a índices para vectorización"""
        keywords = self.session.query(Keyword).all()
        usuarios = self.session.query(Usuario).all()
        
        self.keywords_map = {k.keyword_id: i for i, k in enumerate(keywords)}
        self.usuarios_map = {u.id_usuario: i for i, u in enumerate(usuarios)}
    
    def vectorizar_preferencias_usuario(self, usuario_id: int) -> np.ndarray:
        """
        Convierte las preferencias de keywords de un usuario en vector.
        
        Vector: [keyword_1_score, keyword_2_score, ..., keyword_n_score]
        Score: 100 - (orden_preferencia * 20)
        Ej: Si eligió en orden 1,2,3,4,5 -> scores [100, 80, 60, 40, 20]
        
        Returns:
            np.ndarray de shape (n_keywords,) con valores [0, 100]
        """
        n_keywords = len(self.keywords_map)
        vector = np.zeros(n_keywords)
        
        prefs = self.session.query(PreferenciaUsuario).filter(
            PreferenciaUsuario.usuario_id == usuario_id
        ).all()
        
        for pref in prefs:
            if pref.keyword_id in self.keywords_map:
                idx = self.keywords_map[pref.keyword_id]
                # Mayor orden = menor score
                score = 100 - (pref.orden_preferencia * 20)
                vector[idx] = max(0, score)  # Evitar negativos
        
        return vector
    
    def vectorizar_prestamos_usuario(self, usuario_id: int) -> np.ndarray:
        """
        Crea vector de comportamiento basado en histórico de préstamos.
        Cuenta frecuencia de keywords en libros prestados.
        
        Vector: [keyword_1_freq, keyword_2_freq, ..., keyword_n_freq]
        (frecuencia normalizada 0-1)
        
        Returns:
            np.ndarray de shape (n_keywords,) normalizado [0, 1]
        """
        n_keywords = len(self.keywords_map)
        vector = np.zeros(n_keywords)
        
        # Obtener todos los libros que prestó el usuario
        prestamos = self.session.query(Prestamo).filter(
            Prestamo.usuario_id == usuario_id
        ).all()
        
        libro_ids = [p.libro_id for p in prestamos]
        if not libro_ids:
            return vector
        
        # Contar keywords en esos libros
        for libro_id in libro_ids:
            libro = self.session.query(Libro).filter(Libro.libro_id == libro_id).first()
            if libro:
                for keyword in libro.keywords:
                    if keyword.keyword_id in self.keywords_map:
                        idx = self.keywords_map[keyword.keyword_id]
                        vector[idx] += 1
        
        # Normalizar [0, 1]
        max_val = vector.max()
        if max_val > 0:
            vector = vector / max_val
        
        return vector
    
    def vectorizar_libro(self, libro_id: int) -> np.ndarray:
        """
        Convierte un libro a vector basado en sus keywords.
        
        Vector: [keyword_1_present, keyword_2_present, ..., keyword_n_present]
        Valores: 0 (no tiene) o 1 (tiene)
        
        Returns:
            np.ndarray de shape (n_keywords,) con valores binarios
        """
        n_keywords = len(self.keywords_map)
        vector = np.zeros(n_keywords)
        
        libro = self.session.query(Libro).filter(Libro.libro_id == libro_id).first()
        if not libro:
            return vector
        
        for keyword in libro.keywords:
            if keyword.keyword_id in self.keywords_map:
                idx = self.keywords_map[keyword.keyword_id]
                vector[idx] = 1
        
        return vector
    
    def matriz_usuario_keyword(self) -> Tuple[np.ndarray, List[int]]:
        """
        Crea matriz usuario-keyword: cada fila es un usuario, columnas son keywords.
        Valores son scores de preferencia + comportamiento histórico.
        
        Returns:
            (matriz de shape (n_usuarios, n_keywords), lista de usuario_ids)
        """
        usuarios = self.session.query(Usuario).all()
        usuario_ids = [u.id_usuario for u in usuarios]
        n_keywords = len(self.keywords_map)
        
        matriz = np.zeros((len(usuarios), n_keywords))
        
        for i, usuario in enumerate(usuarios):
            # Combinar preferencias (ponderacion 0.6) + comportamiento (0.4)
            prefs = self.vectorizar_preferencias_usuario(usuario.id_usuario)
            comportamiento = self.vectorizar_prestamos_usuario(usuario.id_usuario)
            
            matriz[i] = 0.6 * prefs + 0.4 * comportamiento
        
        return matriz, usuario_ids
    
    def matriz_libro_keyword(self) -> Tuple[np.ndarray, List[int]]:
        """
        Crea matriz libro-keyword: cada fila es un libro, columnas son keywords.
        Valores binarios (0 o 1).
        
        Returns:
            (matriz de shape (n_libros, n_keywords), lista de libro_ids)
        """
        libros = self.session.query(Libro).all()
        libro_ids = [l.libro_id for l in libros]
        n_keywords = len(self.keywords_map)
        
        matriz = np.zeros((len(libros), n_keywords))
        
        for i, libro in enumerate(libros):
            matriz[i] = self.vectorizar_libro(libro.libro_id)
        
        return matriz, libro_ids
    
    def obtener_n_keywords(self) -> int:
        """Retorna total de keywords en el sistema"""
        return len(self.keywords_map)
    
    def obtener_n_usuarios(self) -> int:
        """Retorna total de usuarios en el sistema"""
        return len(self.usuarios_map)
