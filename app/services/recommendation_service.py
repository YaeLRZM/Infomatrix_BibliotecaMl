"""
Servicio de Negocio para Recomendaciones
Capa de servicios entre routes y ML engine
"""

from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from app.models.usuario import Usuario
from app.models.preferencia_usuario import PreferenciaUsuario
from app.ml.recommendation_engine import RecommendationEngine


class RecommendationService:
    """
    Servicio que encapsula la lógica de recomendaciones.
    Permite reutilizar entre endpoints y tareas automáticas.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.engine = RecommendationEngine(session, k_vecinos=5)
    
    def validar_usuario_tiene_preferencias(self, usuario_id: int) -> bool:
        """
        Verifica si un usuario tiene 5 preferencias guardadas.
        
        Args:
            usuario_id: int
            
        Returns:
            bool
        """
        count = self.session.query(PreferenciaUsuario).filter(
            PreferenciaUsuario.usuario_id == usuario_id
        ).count()
        return count >= 5
    
    def obtener_o_generar_recomendaciones(
        self,
        usuario_id: int,
        forzar_recalculo: bool = False,
        limite: int = 15
    ) -> Optional[List[Dict]]:
        """
        Obtiene recomendaciones del caché o genera nuevas si es necesario.
        
        Lógica:
        1. Si forzar_recalculo=True, generar nuevas
        2. Si no, intentar obtener del caché
        3. Si caché vacío, generar nuevas
        4. Guardar en caché
        
        Args:
            usuario_id: int
            forzar_recalculo: bool
            limite: int
            
        Returns:
            List[Dict] con recomendaciones o None si no se pueden generar
        """
        
        if not self.validar_usuario_tiene_preferencias(usuario_id):
            return None
        
        recomendaciones = None
        
        # Intentar obtener del caché
        if not forzar_recalculo:
            recomendaciones = self.engine.obtener_recomendaciones_cache(
                usuario_id,
                limite=limite
            )
        
        # Si no hay caché, generar nuevas
        if not recomendaciones:
            recomendaciones = self.engine.generar_recomendaciones(
                usuario_id,
                limite=limite,
                verbose=False
            )
            
            # Guardar en caché
            if recomendaciones:
                self.engine.guardar_recomendaciones_cache(
                    usuario_id,
                    recomendaciones
                )
        
        return recomendaciones
    
    def limpiar_cache_usuario(self, usuario_id: int) -> int:
        """
        Elimina todas las recomendaciones en caché de un usuario.
        Útil cuando se actualizan preferencias.
        
        Args:
            usuario_id: int
            
        Returns:
            int: cantidad de registros eliminados
        """
        from app.models.score_libro import ScoreLibro
        
        count = self.session.query(ScoreLibro).filter(
            ScoreLibro.usuario_id == usuario_id
        ).delete()
        
        self.session.commit()
        return count
