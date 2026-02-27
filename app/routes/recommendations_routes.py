"""
Routes para las recomendaciones basadas en Machine Learning
Endpoints para:
1. Guardar preferencias del usuario (5 keywords)
2. Obtener recomendaciones personalizadas
3. Listar keywords disponibles
4. Ver estado del modelo ML
"""

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List

from app.database.database import get_db
from app.models.usuario import Usuario
from app.models.keyword import Keyword
from app.models.preferencia_usuario import PreferenciaUsuario
from app.models.entrenamiento_ml import EntrenabilidadML
from app.schemas.recomendacion_schema import (
    PreferenciaUsuarioRequest,
    RecomendacionesResponse,
    KeywordsDisponiblesResponse,
    KeywordDisponible,
    RecomendacionLibro,
    EntrenamillentoEstado,
    PreferenciaGuardada
)
from app.schemas.preferencia_schema import (
    VerificarPreferenciasResponse,
    PreferenciaDetalle
)
from app.ml.recommendation_engine import RecommendationEngine
from app.auth.dependencies import get_current_user


router = APIRouter(
    prefix="/api/v1",
    tags=["Recomendaciones & ML"]
)


@router.post(
    "/usuarios/{usuario_id}/preferencias",
    response_model=PreferenciaGuardada,
    status_code=status.HTTP_201_CREATED,
    summary="Guardar preferencias de keywords",
    description="Usuario selecciona 5 keywords ordenadas por preferencia (1=más importante)"
)
def guardar_preferencias(
    usuario_id: int,
    request: PreferenciaUsuarioRequest,
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Guarda las 5 keywords seleccionadas por el usuario como sus preferencias.
    
    - **usuario_id**: ID del usuario
    - **keyword_ids**: Array de exactamente 5 IDs de keywords ordenadas por preferencia
    
    Valida:
    - Usuario existe
    - Usuario actual tiene permisos (es el mismo o es admin)
    - Exactamente 5 keywords
    - Las keywords existen
    - Sin duplicados
    """
    
    # Validar que el usuario existe
    usuario = session.query(Usuario).filter(Usuario.id_usuario == usuario_id).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario {usuario_id} no encontrado"
        )
    
    # Validar permisos (usuario mismo o admin)
    if current_user.id_usuario != usuario_id:
        # TODO: Verificar si es admin
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para modificar las preferencias de otro usuario"
        )
    
    # Validar que no hay duplicados
    if len(set(request.keyword_ids)) != 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Las 5 keywords no pueden tener duplicados"
        )
    
    # Validar que existan las keywords
    keywords_reales = session.query(Keyword).filter(
        Keyword.keyword_id.in_(request.keyword_ids)
    ).all()
    
    if len(keywords_reales) != 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Algunas keywords no existen. Se encontraron {len(keywords_reales)}/5"
        )
    
    # Limpiar preferencias anteriores del usuario
    session.query(PreferenciaUsuario).filter(
        PreferenciaUsuario.usuario_id == usuario_id
    ).delete()
    
    # Crear nuevas preferencias
    preferencias_guardadas = []
    for orden, keyword_id in enumerate(request.keyword_ids, start=1):
        pref = PreferenciaUsuario(
            usuario_id=usuario_id,
            keyword_id=keyword_id,
            orden_preferencia=orden
        )
        session.add(pref)
        preferencias_guardadas.append(pref)
    
    session.commit()
    
    # Construir respuesta
    keyword_map = {k.keyword_id: k.palabra for k in keywords_reales}
    keywords_response = [
        {"id": kid, "palabra": keyword_map[kid], "orden": orden}
        for orden, kid in enumerate(request.keyword_ids, start=1)
    ]
    
    return PreferenciaGuardada(
        usuario_id=usuario_id,
        total_guardadas=5,
        keywords=keywords_response,
        mensaje="Preferencias guardadas exitosamente"
    )


@router.get(
    "/usuarios/{usuario_id}/preferencias",
    response_model=VerificarPreferenciasResponse,
    summary="Obtener preferencias del usuario",
    description="Devuelve las 5 keywords que el usuario seleccionó"
)
def obtener_preferencias(
    usuario_id: int,
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Obtiene las preferencias (keywords) guardadas del usuario.
    """
    
    usuario = session.query(Usuario).filter(Usuario.id_usuario == usuario_id).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario {usuario_id} no encontrado"
        )
    
    prefs = session.query(PreferenciaUsuario).filter(
        PreferenciaUsuario.usuario_id == usuario_id
    ).order_by(PreferenciaUsuario.orden_preferencia).all()
    
    preferencias = [
        PreferenciaDetalle(
            id=p.keyword.keyword_id,
            palabra=p.keyword.palabra,
            orden=p.orden_preferencia
        )
        for p in prefs
    ]
    
    return VerificarPreferenciasResponse(
        usuario_id=usuario_id,
        tiene_preferencias=len(prefs) > 0,
        total=len(prefs),
        preferencias=preferencias
    )


@router.get(
    "/recomendaciones/{usuario_id}",
    response_model=RecomendacionesResponse,
    summary="Obtener recomendaciones personalizadas",
    description="Devuelve top 15 libros recomendados usando k-NN colaborativo + content-based"
)
def obtener_recomendaciones(
    usuario_id: int,
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    recalcular: bool = False  # Query param para forzar recálculo
):
    """
    Obtiene recomendaciones personalizadas para el usuario.
    
    El algoritmo:
    1. Encuentra 5 usuarios más similares (k-NN colaborativo)
    2. Recopila libros que esos usuarios prestaron
    3. Calcula 3 scores: colaborativo, contenido, popularidad
    4. Hibridación: 60% colaborativo, 30% contenido, 10% popularidad
    5. Retorna top 15 ordenados por score final
    
    - **usuario_id**: ID del usuario
    - **recalcular**: fuerza a recalcular en lugar de usar caché
    """
    
    usuario = session.query(Usuario).filter(Usuario.id_usuario == usuario_id).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario {usuario_id} no encontrado"
        )
    
    # Verificar que tiene preferencias
    n_prefs = session.query(PreferenciaUsuario).filter(
        PreferenciaUsuario.usuario_id == usuario_id
    ).count()
    
    if n_prefs == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario debe seleccionar 5 keywords como preferencias primero. "
                   f"POST /api/v1/usuarios/{usuario_id}/preferencias"
        )
    
    # Crear engine de recomendaciones
    engine = RecommendationEngine(session, k_vecinos=5)
    
    recomendaciones = None
    desde_cache = False
    
    # Intentar obtener del caché si no se solicita recalcular
    if not recalcular:
        recomendaciones = engine.obtener_recomendaciones_cache(usuario_id, limite=15)
        if recomendaciones:
            desde_cache = True
    
    # Si no hay caché o se solicita recalcular, generar nuevas
    if not recomendaciones:
        recomendaciones = engine.generar_recomendaciones(
            usuario_id,
            limite=15,
            verbose=False
        )
        
        # Guardar en caché para próximas consultas
        if recomendaciones:
            engine.guardar_recomendaciones_cache(usuario_id, recomendaciones)
    
    # Convertir a modelo Pydantic
    recomendaciones_response = [
        RecomendacionLibro(
            libro_id=r['libro_id'],
            titulo=r['titulo'],
            autor=r['autor'],
            url_imagen=r.get('url_imagen'),
            score_final=r['score_final'],
            score_colaborativo=r['score_colaborativo'],
            score_contenido=r['score_contenido'],
            score_popularidad=r['score_popularidad'],
            razon=r['razon'],
            keywords_match=r.get('keywords_match', []),
            fecha_generacion=r.get('fecha_generacion')
        )
        for r in recomendaciones
    ]
    
    return RecomendacionesResponse(
        usuario_id=usuario_id,
        total=len(recomendaciones_response),
        recomendaciones=recomendaciones_response,
        fecha_generacion=datetime.now().isoformat(),
        desde_cache=desde_cache
    )


@router.get(
    "/keywords/disponibles",
    response_model=KeywordsDisponiblesResponse,
    summary="Listar todas las keywords disponibles",
    description="Devuelve lista de keywords del sistema con frecuencia de uso"
)
def listar_keywords(
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Retorna todas las keywords disponibles en el sistema.
    Cada keyword incluye su frecuencia de uso en libros.
    
    Útil para que el usuario vea qué keywords puede seleccionar.
    """
    
    keywords = session.query(Keyword).all()
    
    keywords_response = []
    for k in keywords:
        # Contar cuántos libros tienen esta keyword
        frecuencia = len(k.libros) if k.libros else 0
        
        keywords_response.append(
            KeywordDisponible(
                id=k.keyword_id,
                palabra=k.palabra,
                frecuencia=frecuencia
            )
        )
    
    # Ordenar por frecuencia descendente
    keywords_response.sort(key=lambda x: x.frecuencia, reverse=True)
    
    return KeywordsDisponiblesResponse(
        total=len(keywords_response),
        keywords=keywords_response
    )


@router.get(
    "/ml/status",
    response_model=EntrenamillentoEstado,
    summary="Estado del modelo ML",
    description="Información sobre el último entrenamiento y próximo"
)
def estado_modelo(
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Retorna el estado del uso del modelo de Machine Learning.
    
    Información incluida:
    - Estado del último entrenamiento
    - Fecha de próximo entrenamiento (si está configurado)
    - Métricas de rendimiento
    - Cantidad de datos procesados
    """
    
    ultimo_entrenamiento = session.query(EntrenabilidadML).order_by(
        EntrenabilidadML.fecha_inicio.desc()
    ).first()
    
    if not ultimo_entrenamiento:
        return EntrenamillentoEstado(
            estado="nunca_entrenado",
            version_algoritmo="1.0",
            siguiente_entrenamiento=None
        )
    
    # Calcular próximo entrenamiento (cada 24 horas)
    siguiente = None
    if ultimo_entrenamiento.fecha_fin:
        siguiente = (ultimo_entrenamiento.fecha_fin + timedelta(hours=24)).isoformat()
    
    return EntrenamillentoEstado(
        estado=ultimo_entrenamiento.estado,
        fecha_inicio=ultimo_entrenamiento.fecha_inicio.isoformat(),
        fecha_fin=ultimo_entrenamiento.fecha_fin.isoformat() if ultimo_entrenamiento.fecha_fin else None,
        libros_procesados=ultimo_entrenamiento.libros_procesados,
        usuarios_procesados=ultimo_entrenamiento.usuarios_procesados,
        scores_generados=ultimo_entrenamiento.scores_generados,
        precision=ultimo_entrenamiento.precision,
        version_algoritmo=ultimo_entrenamiento.version_algoritmo,
        siguiente_entrenamiento=siguiente
    )


@router.post(
    "/ml/entrenar",
    response_model=EntrenamillentoEstado,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Forzar entrenamiento del modelo (admin only)",
    description="Inicia inmediatamente el entrenamiento del modelo ML"
)
def forzar_entrenamiento(
    session: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Fuerza la ejecución inmediata del entrenamiento del modelo.
    
    NOTA: Esto debería restringirse a administradores únicamente.
    El proceso típicamente se ejecuta automáticamente cada 24 horas.
    
    - 202 Accepted: Entrenamiento iniciado (asincrónico)
    """
    
    # TODO: Verificar que current_user es admin
    
    from app.ml.training import entrenar_modelo_completo
    
    resultado = entrenar_modelo_completo(session, verbose=True)
    
    siguiente = (datetime.now() + timedelta(hours=24)).isoformat()
    
    return EntrenamillentoEstado(
        estado=resultado['estado'],
        fecha_inicio=resultado.get('fecha_inicio'),
        fecha_fin=resultado.get('fecha_fin'),
        libros_procesados=resultado.get('libros_procesados', 0),
        usuarios_procesados=resultado.get('usuarios_procesados', 0),
        scores_generados=resultado.get('scores_generados', 0),
        precision=None,
        version_algoritmo="1.0",
        siguiente_entrenamiento=siguiente
    )
