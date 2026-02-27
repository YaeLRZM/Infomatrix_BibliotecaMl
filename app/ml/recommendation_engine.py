"""
Motor Principal de Recomendaciones
Orquesta el algoritmo k-NN colaborativo + filtro de contenido
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.usuario import Usuario
from app.models.libro import Libro
from app.models.prestamo import Prestamo
from app.models.score_libro import ScoreLibro
from app.models.preferencia_usuario import PreferenciaUsuario
from app.ml.vectorizer import VectorizerML
from app.ml.similarity import SimilarityCalculator


class RecommendationEngine:
    """
    Motor híbrido de recomendación que combina:
    1. k-NN Colaborativo (60%): usuarios similares → libros que prestaron
    2. Content-Based (30%): keywords usuario vs keywords libro
    3. Popularidad (10%): frecuencia de préstamos
    
    Flujo:
    1. Obtener preferencias del usuario (5 keywords)
    2. Encontrar k=5 usuarios similares en base a preferencias + comportamiento
    3. Recopilar libros que han prestado (excluir ya prestados)
    4. Calcular 3 scores independientes
    5. Hibridar con ponderaciones
    6. Top 15 ordenados por score_final
    """
    
    def __init__(self, session: Session, k_vecinos: int = 5):
        self.session = session
        self.k = k_vecinos
        self.vectorizer = VectorizerML(session)
        self.similarity = SimilarityCalculator()
    
    def generar_recomendaciones(
        self,
        usuario_id: int,
        limite: int = 15,
        verbose: bool = False
    ) -> List[Dict]:
        """
        Genera recomendaciones personalizadas para un usuario.
        
        Args:
            usuario_id: int
            limite: int, número máximo de libros a retornar
            verbose: bool, para debugging
            
        Returns:
            List[Dict] con estructura:
            {
                'libro_id': int,
                'titulo': str,
                'autor': str,
                'url_imagen': str,
                'score_final': float,
                'score_colaborativo': float,
                'score_contenido': float,
                'score_popularidad': float,
                'razon': str,
                'keywords_match': List[str]
            }
        """
        
        # 1. Verificar que usuario existe y tiene preferencias
        usuario = self.session.query(Usuario).filter(
            Usuario.id_usuario == usuario_id
        ).first()
        
        if not usuario:
            if verbose:
                print(f"Usuario {usuario_id} no encontrado")
            return []
        
        prefs = self.session.query(PreferenciaUsuario).filter(
            PreferenciaUsuario.usuario_id == usuario_id
        ).count()
        
        if prefs == 0:
            if verbose:
                print(f"Usuario {usuario_id} no tiene preferencias guardadas")
            return []
        
        # 2. Vectorizar usuario
        usuario_vector = self.vectorizer.vectorizar_preferencias_usuario(usuario_id)
        usuario_vector_comportamiento = self.vectorizer.vectorizar_prestamos_usuario(usuario_id)
        vector_combinado = 0.6 * usuario_vector + 0.4 * usuario_vector_comportamiento
        
        # 3. Matriz de usuarios para k-NN
        usuarios_matriz, usuarios_ids = self.vectorizer.matriz_usuario_keyword()
        
        # 4. Encontrar k vecinos más similares
        k_vecinos_similares = self.similarity.k_vecinos(
            vector_combinado,
            usuarios_matriz,
            usuarios_ids,
            usuario_id,
            k=self.k
        )
        
        if verbose:
            print(f"k-vecinos encontrados: {len(k_vecinos_similares)}")
            for vid, sim in k_vecinos_similares:
                print(f"  Usuario {vid}: similitud={sim:.3f}")
        
        # 5. Obtener libros prestados por k-vecinos (excluir propios)
        usuario_libros_ids = set([
            p.libro_id for p in self.session.query(Prestamo).filter(
                Prestamo.usuario_id == usuario_id
            ).all()
        ])
        
        libros_vecinos = {}  # libro_id -> number_of_vecinos_con_prestamo
        
        for vecino_id, similitud in k_vecinos_similares:
            prestamos_vecino = self.session.query(Prestamo).filter(
                Prestamo.usuario_id == vecino_id
            ).all()
            
            for prestamo in prestamos_vecino:
                # No recomendar libros ya prestados por el usuario
                if prestamo.libro_id not in usuario_libros_ids:
                    libro_id = prestamo.libro_id
                    if libro_id not in libros_vecinos:
                        libros_vecinos[libro_id] = (0, [])
                    
                    count, similarity_list = libros_vecinos[libro_id]
                    libros_vecinos[libro_id] = (count + 1, similarity_list + [similitud])
        
        if verbose:
            print(f"Libros de vecinos: {len(libros_vecinos)}")
        
        # 6. Calcular scores para cada libro candidato
        recomendaciones = []
        libro_ids_candidatos = list(libros_vecinos.keys())
        
        # Obtener matriz libro-keyword
        libros_matriz, libros_ids_matriz = self.vectorizer.matriz_libro_keyword()
        
        for libro_id in libro_ids_candidatos:
            libro = self.session.query(Libro).filter(
                Libro.libro_id == libro_id
            ).first()
            
            if not libro:
                continue
            
            # Score Colaborativo: promedio ponderado de similitud de vecinos
            count_vecinos, similitudes = libros_vecinos[libro_id]
            score_colab = np.mean(similitudes) * 100 if similitudes else 0.0
            
            # Score Contenido: matching de keywords
            libro_vector = self.vectorizer.vectorizar_libro(libro_id)
            score_contenido = self.similarity.similitud_libro_usuario(
                libro_vector,
                usuario_vector  # Usar solo preferencias, no comportamiento
            ) * 100
            
            # Score Popularidad: normalizar frecuencia de préstamos
            frecuencia = libro.frecuencia_prestamos
            max_frecuencia = self.session.query(Libro).order_by(
                Libro.frecuencia_prestamos.desc()
            ).first()
            
            if max_frecuencia and max_frecuencia.frecuencia_prestamos > 0:
                score_popularidad = (frecuencia / max_frecuencia.frecuencia_prestamos) * 100
            else:
                score_popularidad = 0.0
            
            # Score Final: hibridación ponderada
            score_final = (
                0.6 * score_colab +
                0.3 * score_contenido +
                0.1 * score_popularidad
            )
            
            # Razon legible
            if count_vecinos >= 3:
                razon = f"Usuarios similares prestaron este libro ({count_vecinos} usuarios)"
            elif score_contenido > 60:
                razon = "Coincide con tus temas favoritos"
            else:
                razon = "Recomendado basado en tu perfil"
            
            # Keywords que hacen match
            prefs_obj = self.session.query(PreferenciaUsuario).filter(
                PreferenciaUsuario.usuario_id == usuario_id
            ).all()
            prefs_keywords = {p.keyword_id for p in prefs_obj}
            
            libro_keywords = [k.palabra for k in libro.keywords if k.keyword_id in prefs_keywords]
            
            recomendaciones.append({
                'libro_id': libro_id,
                'titulo': libro.titulo,
                'autor': ', '.join([a.nombre_normalizado for a in libro.autores]) if libro.autores else 'Desconocido',
                'url_imagen': libro.url_imagen,
                'score_final': round(score_final, 2),
                'score_colaborativo': round(score_colab, 2),
                'score_contenido': round(score_contenido, 2),
                'score_popularidad': round(score_popularidad, 2),
                'razon': razon,
                'keywords_match': libro_keywords,
                'fecha_generacion': datetime.now().isoformat()
            })
        
        # 7. Ordenar por score final descendente y tomar top N
        recomendaciones.sort(key=lambda x: x['score_final'], reverse=True)
        recomendaciones = recomendaciones[:limite]
        
        if verbose:
            print(f"Recomendaciones finales: {len(recomendaciones)}")
        
        return recomendaciones
    
    def guardar_recomendaciones_cache(
        self,
        usuario_id: int,
        recomendaciones: List[Dict]
    ) -> int:
        """
        Guarda las recomendaciones generadas en tabla scores_libros.
        Permite consultas rápidas sin recalcular.
        
        Args:
            usuario_id: int
            recomendaciones: List[Dict] generado por generar_recomendaciones
            
        Returns:
            int número de scores guardados
        """
        # Limpiar scores anteriores del usuario
        self.session.query(ScoreLibro).filter(
            ScoreLibro.usuario_id == usuario_id
        ).delete()
        
        count = 0
        for rec in recomendaciones:
            # Convertir valores numpy a float nativo de Python
            score_obj = ScoreLibro(
                usuario_id=usuario_id,
                libro_id=rec['libro_id'],
                score_colaborativo=float(rec['score_colaborativo']),
                score_contenido=float(rec['score_contenido']),
                score_popularidad=float(rec['score_popularidad']),
                score_final=float(rec['score_final']),
                razon_recomendacion=rec['razon']
            )
            self.session.add(score_obj)
            count += 1
        
        self.session.commit()
        return count
    
    def obtener_recomendaciones_cache(
        self,
        usuario_id: int,
        limite: int = 15
    ) -> Optional[List[Dict]]:
        """
        Obtiene recomendaciones del caché (scores_libros).
        
        Args:
            usuario_id: int
            limite: int
            
        Returns:
            List[Dict] o None si no hay cache
        """
        scores = self.session.query(ScoreLibro).filter(
            ScoreLibro.usuario_id == usuario_id
        ).order_by(ScoreLibro.score_final.desc()).limit(limite).all()
        
        if not scores:
            return None
        
        recomendaciones = []
        for score in scores:
            libro = self.session.query(Libro).filter(
                Libro.libro_id == score.libro_id
            ).first()
            
            if libro:
                recomendaciones.append({
                    'libro_id': libro.libro_id,
                    'titulo': libro.titulo,
                    'autor': ', '.join([a.nombre_normalizado for a in libro.autores]) if libro.autores else 'Desconocido',
                    'url_imagen': libro.url_imagen,
                    'score_final': score.score_final,
                    'score_colaborativo': score.score_colaborativo,
                    'score_contenido': score.score_contenido,
                    'score_popularidad': score.score_popularidad,
                    'razon': score.razon_recomendacion,
                    'keywords_match': [k.palabra for k in libro.keywords],
                    'fecha_generacion': score.fecha_calculo.isoformat() if score.fecha_calculo else None
                })
        
        return recomendaciones if recomendaciones else None
