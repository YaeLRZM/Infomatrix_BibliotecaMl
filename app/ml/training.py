"""
Módulo de Entrenamiento e Índices ML
Ejecuta el entrenamiento completo del modelo y actualiza cachés
"""

import traceback
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.libro import Libro
from app.models.usuario import Usuario
from app.models.entrenamiento_ml import EntrenabilidadML
from app.ml.recommendation_engine import RecommendationEngine


def actualizar_frecuencia_prestamos(session: Session) -> int:
    """
    Actualiza el campo frecuencia_prestamos en cada libro
    basado en el conteo actual de préstamos.
    
    Args:
        session: SQLAlchemy session
        
    Returns:
        int: número de libros actualizados
    """
    from sqlalchemy import text
    
    # Obtener frecuencias directamente de la tabla de préstamos
    frecuencias = session.execute(text("""
        SELECT libro_id, COUNT(*) as freq
        FROM prestamos
        GROUP BY libro_id
    """)).fetchall()
    
    # Crear diccionario para búsqueda rápida
    freq_dict = {libro_id: freq for libro_id, freq in frecuencias}
    
    # Actualizar cada libro
    libros = session.query(Libro).all()
    count = 0
    
    for libro in libros:
        nueva_freq = freq_dict.get(libro.libro_id, 0)
        if libro.frecuencia_prestamos != nueva_freq:
            libro.frecuencia_prestamos = nueva_freq
            count += 1
    
    session.commit()
    return count


def calcular_popularidad_scores(session: Session) -> int:
    """
    Calcula y actualiza popularidad_score (0-100) para cada libro
    basado en frecuencia de préstamos.
    
    Formula: score = (frecuencia / max_frecuencia) * 100
    
    Args:
        session: SQLAlchemy session
        
    Returns:
        int: número de libros actualizados
    """
    libros = session.query(Libro).all()
    
    max_frecuencia = max([l.frecuencia_prestamos for l in libros]) if libros else 0
    count = 0
    
    for libro in libros:
        if max_frecuencia > 0:
            nuevo_score = int((libro.frecuencia_prestamos / max_frecuencia) * 100)
        else:
            nuevo_score = 0
        
        if libro.popularidad_score != nuevo_score:
            libro.popularidad_score = nuevo_score
            count += 1
    
    session.commit()
    return count


def entrenar_modelo_completo(session: Session, verbose: bool = False) -> dict:
    """
    Ejecuta entrenamiento completo del modelo:
    1. Actualizar frecuencia de préstamos
    2. Calcular scores de popularidad
    3. Recalcular recomendaciones para TODOS los usuarios
    4. Guardar scores en caché
    5. Registrar en entrenamientos_ml
    
    Este proceso debería ejecutarse cada 24 horas.
    
    Args:
        session: SQLAlchemy session
        verbose: bool para output de debugging
        
    Returns:
        dict con estadísticas de entrenamiento
    """
    
    # Registrar inicio
    entrenamiento = EntrenabilidadML(
        estado='en_progreso',
        fecha_inicio=datetime.now()
    )
    session.add(entrenamiento)
    session.commit()
    
    try:
        if verbose:
            print("=" * 60)
            print("INICIANDO ENTRENAMIENTO DEL MODELO ML")
            print("=" * 60)
        
        # 1. Actualizar frecuencias
        if verbose:
            print("\n[1/4] Actualizando frecuencias de préstamos...")
        libros_actualizados = actualizar_frecuencia_prestamos(session)
        if verbose:
            print(f"  ✓ {libros_actualizados} libros actualizados")
        
        # 2. Calcular popularidad
        if verbose:
            print("\n[2/4] Calculando scores de popularidad...")
        libros_pop = calcular_popularidad_scores(session)
        if verbose:
            print(f"  ✓ {libros_pop} libros con nuevo score")
        
        # 3. Recalcular recomendaciones
        if verbose:
            print("\n[3/4] Recalculando recomendaciones para todos los usuarios...")
        
        engine = RecommendationEngine(session, k_vecinos=5)
        usuarios = session.query(Usuario).all()
        
        usuarios_procesados = 0
        scores_generados = 0
        
        for usuario in usuarios:
            try:
                # Generar recomendaciones
                recomendaciones = engine.generar_recomendaciones(
                    usuario.id_usuario,
                    limite=15,
                    verbose=False
                )
                
                if recomendaciones:
                    # Guardar en caché
                    n_guardados = engine.guardar_recomendaciones_cache(
                        usuario.id_usuario,
                        recomendaciones
                    )
                    scores_generados += n_guardados
                
                usuarios_procesados += 1
                
                if verbose and usuarios_procesados % 10 == 0:
                    print(f"  Procesados: {usuarios_procesados}/{len(usuarios)}")
                    
            except Exception as e:
                if verbose:
                    print(f"  ⚠ Error procesando usuario {usuario.id_usuario}: {str(e)}")
        
        if verbose:
            print(f"  ✓ {usuarios_procesados} usuarios procesados")
            print(f"  ✓ {scores_generados} scores guardados en caché")
        
        # 4. Actualizar registro de entrenamiento
        if verbose:
            print("\n[4/4] Finalizando registro...")
        
        libros_totales = session.query(Libro).count()
        
        entrenamiento.fecha_fin = datetime.now()
        entrenamiento.estado = 'completado'
        entrenamiento.libros_procesados = libros_totales
        entrenamiento.usuarios_procesados = usuarios_procesados
        entrenamiento.scores_generados = scores_generados
        entrenamiento.version_algoritmo = '1.0'
        entrenamiento.k_vecinos_utilizado = 5
        
        session.commit()
        
        if verbose:
            print("\n" + "=" * 60)
            print("✓ ENTRENAMIENTO COMPLETADO EXITOSAMENTE")
            print("=" * 60)
        
        return {
            'estado': 'completado',
            'fecha_inicio': entrenamiento.fecha_inicio.isoformat(),
            'fecha_fin': entrenamiento.fecha_fin.isoformat(),
            'libros_procesados': libros_totales,
            'usuarios_procesados': usuarios_procesados,
            'scores_generados': scores_generados,
            'mensaje': 'Entrenamiento completado exitosamente'
        }
        
    except Exception as e:
        if verbose:
            print("\n" + "=" * 60)
            print(f"✗ ERROR DURANTE ENTRENAMIENTO: {str(e)}")
            print("=" * 60)
            traceback.print_exc()
        
        # Registrar error
        entrenamiento.fecha_fin = datetime.now()
        entrenamiento.estado = 'error'
        entrenamiento.mensaje_error = f"{type(e).__name__}: {str(e)}"
        session.commit()
        
        return {
            'estado': 'error',
            'fecha_inicio': entrenamiento.fecha_inicio.isoformat(),
            'fecha_fin': entrenamiento.fecha_fin.isoformat(),
            'mensaje_error': str(e),
            'tipo_error': type(e).__name__
        }


def obtener_estado_entrenamiento(session: Session) -> dict:
    """
    Obtiene estado del último entrenamiento realizado.
    
    Args:
        session: SQLAlchemy session
        
    Returns:
        dict con información del último entrenamiento
    """
    ultimo = session.query(EntrenabilidadML).order_by(
        EntrenabilidadML.fecha_inicio.desc()
    ).first()
    
    if not ultimo:
        return {
            'estado': 'nunca_entrenado',
            'mensaje': 'El modelo nunca ha sido entrenado'
        }
    
    return {
        'id_entrenamiento': ultimo.id_entrenamiento,
        'fecha_inicio': ultimo.fecha_inicio.isoformat(),
        'fecha_fin': ultimo.fecha_fin.isoformat() if ultimo.fecha_fin else None,
        'estado': ultimo.estado,
        'libros_procesados': ultimo.libros_procesados,
        'usuarios_procesados': ultimo.usuarios_procesados,
        'scores_generados': ultimo.scores_generados,
        'precision': ultimo.precision,
        'recall': ultimo.recall,
        'f1_score': ultimo.f1_score,
        'version_algoritmo': ultimo.version_algoritmo
    }
