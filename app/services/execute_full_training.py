#!/usr/bin/env python3
"""
Script MAESTRO para ejecutar:
1. Generar 10,000 préstamos simulados
2. Ejecutar entrenamiento completo del modelo ML
3. Validar calidad de recomendaciones con 5 usuarios
4. Mostrar Top 15 recomendaciones para cada usuario

Uso: python app/services/execute_full_training.py
"""

import sys
import os
import logging
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# ⚠️ IMPORTANTE: Importar todos los modelos primero para que SQLAlchemy
# configure correctamente las relaciones
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.models.carrera import Carrera
from app.models.rol import Rol
from app.models.permiso import Permiso
from app.models.usuario_rol import UsuarioRol
from app.models.rol_permiso import RolPermiso
from app.models.libro import Libro, Editorial, Clasificacion
from app.models.prestamo import Prestamo
from app.models.autor import Autor
from app.models.keyword import Keyword
from app.models.biblioteca import Biblioteca
from app.models.motivo import Motivo
from app.models.metodos_acceso import MetodoAcceso
from app.models.entrada_biblioteca import EntradaBiblioteca
from app.models.preferencia_usuario import PreferenciaUsuario
from app.models.score_libro import ScoreLibro
from app.models.entrenamiento_ml import EntrenabilidadML

from sqlalchemy.orm import sessionmaker
from app.database.database import engine
from app.core.logging_config import configurar_logging
from app.ml.training import entrenar_modelo_completo
from app.ml.recommendation_engine import RecommendationEngine

# Configurar logging
logger = configurar_logging(__name__)


def paso_1_generar_prestamos():
    """
    PASO 1: Generar 10,000 préstamos simulados
    """
    logger.info("=" * 80)
    logger.info("PASO 1: GENERANDO 10,000 PRÉSTAMOS SIMULADOS")
    logger.info("=" * 80)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        import random
        from datetime import timedelta
        
        # Obtener usuarios y libros
        usuarios = session.query(Usuario).all()
        libros = session.query(Libro).all()
        
        if not usuarios or not libros:
            logger.error("❌ No hay usuarios o libros en la base de datos")
            return False
        
        num_usuarios = len(usuarios)
        num_libros = len(libros)
        
        logger.info(f" Usuarios disponibles: {num_usuarios:,}")
        logger.info(f" Libros disponibles: {num_libros:,}")
        
        # Crear mapas
        usuario_ids = [u.id_usuario for u in usuarios]
        libro_ids = [l.libro_id for l in libros]
        
        # Distribuciones ponderadas (algunos más populares)
        libro_weights = [max(1, num_libros - i) for i in range(num_libros)]
        usuario_weights = [max(1, num_usuarios - i) for i in range(num_usuarios)]
        
        # Obtener préstamos existentes
        prestamos_existentes = session.query(Prestamo).all()
        prestamos_set = {(p.usuario_id, p.libro_id) for p in prestamos_existentes}
        
        logger.info(f" Préstamos existentes: {len(prestamos_set):,}")
        
        # Generar nuevos préstamos
        nuevos_prestamos = []
        fecha_base = datetime.now() - timedelta(days=365)
        duplicados = 0
        
        for i in range(10000):
            usuario_id = random.choices(usuario_ids, weights=usuario_weights, k=1)[0]
            libro_id = random.choices(libro_ids, weights=libro_weights, k=1)[0]
            
            if (usuario_id, libro_id) in prestamos_set:
                duplicados += 1
                libro_id = random.choice(libro_ids)
                if (usuario_id, libro_id) in prestamos_set:
                    continue
            
            dias = random.randint(0, 365)
            fecha_prestamo = fecha_base + timedelta(days=dias)
            
            prestamo = Prestamo(
                usuario_id=usuario_id,
                libro_id=libro_id,
                fecha_prestamo=fecha_prestamo,
                fecha_vencimiento=fecha_prestamo + timedelta(days=14),
                fecha_devolucion=fecha_prestamo + timedelta(
                    days=random.randint(1, 30)
                ) if random.random() > 0.2 else None,
                presto='SISTEMA',
                devolvio='SISTEMA' if random.random() > 0.2 else None
            )
            
            nuevos_prestamos.append(prestamo)
            prestamos_set.add((usuario_id, libro_id))
            
            if (i + 1) % 2000 == 0:
                logger.info(f"   Generados: {i + 1:,}/10,000")
        
        logger.info(f" Guardando {len(nuevos_prestamos):,} préstamos en BD...")
        session.bulk_save_objects(nuevos_prestamos, return_defaults=False)
        session.commit()
        
        # Estadísticas finales
        total_prestamos = session.query(Prestamo).count()
        
        logger.info(" PASO 1 COMPLETADO")
        logger.info(f"  ✓ Nuevos préstamos generados: {len(nuevos_prestamos):,}")
        logger.info(f"  ✓ Duplicados evitados: {duplicados:,}")
        logger.info(f"  ✓ Total de préstamos en BD: {total_prestamos:,}")
        
        return True
        
    except Exception as e:
        logger.error(f" Error en PASO 1: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        session.rollback()
        return False
    
    finally:
        session.close()


def paso_2_entrenar_modelo():
    """
    PASO 2: Ejecutar entrenamiento completo del modelo
    """
    logger.info("\n" + "=" * 80)
    logger.info("PASO 2: EJECUTANDO ENTRENAMIENTO COMPLETO DEL MODELO")
    logger.info("=" * 80)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        resultado = entrenar_modelo_completo(session, verbose=True)
        
        if resultado.get('estado') == 'completado':
            logger.info(" PASO 2 COMPLETADO")
            logger.info(f"  ✓ Estado: {resultado['estado']}")
            logger.info(f"  ✓ Usuarios procesados: {resultado.get('usuarios_procesados', 0):,}")
            logger.info(f"  ✓ Scores generados: {resultado.get('scores_generados', 0):,}")
            logger.info(f"  ✓ Libros procesados: {resultado.get('libros_procesados', 0):,}")
            return True
        else:
            logger.error(f" Error en entrenamiento: {resultado.get('mensaje_error', 'Error desconocido')}")
            return False
            
    except Exception as e:
        logger.error(f" Error en PASO 2: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        session.rollback()
        return False
    
    finally:
        session.close()


def paso_3_validar_recomendaciones():
    """
    PASO 3: Validar calidad de recomendaciones con 5 usuarios
    Mostrar Top 15 recomendaciones de cada usuario
    """
    logger.info("\n" + "=" * 80)
    logger.info("PASO 3: VALIDANDO RECOMENDACIONES (5 USUARIOS)")
    logger.info("=" * 80)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Seleccionar 5 usuarios con preferencias
        from sqlalchemy import text
        
        usuarios_con_prefs = session.execute(
            text("""
                SELECT DISTINCT u.id_usuario, p.nombre, COUNT(pu.id_preferencia) as num_prefs
                FROM usuarios u
                JOIN personas p ON u.id_persona = p.id_persona
                LEFT JOIN preferencias_usuario pu ON u.id_usuario = pu.usuario_id
                WHERE pu.id_preferencia IS NOT NULL
                GROUP BY u.id_usuario, p.nombre
                LIMIT 5
            """)
        ).fetchall()
        
        if not usuarios_con_prefs:
            logger.error(" No hay usuarios con preferencias para validar")
            return False
        
        logger.info(f" Usuarios seleccionados para validación: {len(usuarios_con_prefs)}")
        
        # Crear engine de recomendaciones
        engine_ml = RecommendationEngine(session, k_vecinos=5)
        
        # Procesar cada usuario
        for idx, (usuario_id, nombre, num_prefs) in enumerate(usuarios_con_prefs, 1):
            logger.info("")
            logger.info("-" * 80)
            logger.info(f"USUARIO #{idx}: ID={usuario_id} | Nombre={nombre} | Preferencias={num_prefs}")
            logger.info("-" * 80)
            
            try:
                # Obtener recomendaciones del caché
                recomendaciones = engine_ml.obtener_recomendaciones_cache(usuario_id, limite=15)
                
                if not recomendaciones:
                    logger.warning(f"  No hay recomendaciones en caché para usuario {usuario_id}")
                    # Intentar generar
                    recomendaciones = engine_ml.generar_recomendaciones(usuario_id, limite=15)
                
                if recomendaciones:
                    logger.info(f"✓ Generadas {len(recomendaciones)} recomendaciones")
                    logger.info("")
                    
                    # Mostrar Top 15
                    for rank, rec in enumerate(recomendaciones[:15], 1):
                        logger.info(f"  #{rank:2d}. {rec['titulo'][:60]}")
                        logger.info(f"       Autor: {rec['autor'][:60]}")
                        logger.info(f"       Score Final: {rec['score_final']} | Colab: {rec['score_colaborativo']} | Contenido: {rec['score_contenido']} | Popularidad: {rec['score_popularidad']}")
                        logger.info(f"       Razón: {rec['razon']}")
                        if rec['keywords_match']:
                            logger.info(f"       Keywords: {', '.join(rec['keywords_match'][:3])}")
                        logger.info("")
                else:
                    logger.warning(f" No se pudieron generar recomendaciones para usuario {usuario_id}")
                
            except Exception as e:
                logger.error(f" Error procesando usuario {usuario_id}: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
        
        logger.info(" PASO 3 COMPLETADO")
        return True
        
    except Exception as e:
        logger.error(f" Error en PASO 3: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False
    
    finally:
        session.close()


def main():
    """
    Ejecutor principal
    """
    logger.info("\n")
    logger.info("╔" + "=" * 78 + "╗")
    logger.info("║" + "EJECUCIÓN COMPLETA: GENERACIÓN DE PRÉSTAMOS + ENTRENAMIENTO ML + VALIDACIÓN".center(78) + "║")
    logger.info("║" + f"Iniciado: {datetime.now().isoformat()}".center(78) + "║")
    logger.info("╚" + "=" * 78 + "╝")
    
    # Paso 1: Generar préstamos
    if not paso_1_generar_prestamos():
        logger.error(" Abortando: Error en PASO 1")
        return False
    
    # Paso 2: Entrenar modelo
    if not paso_2_entrenar_modelo():
        logger.error(" Abortando: Error en PASO 2")
        return False
    
    # Paso 3: Validar recomendaciones
    if not paso_3_validar_recomendaciones():
        logger.error(" Abortando: Error en PASO 3")
        return False
    
    # Resumen final
    logger.info("\n")
    logger.info("╔" + "=" * 78 + "╗")
    logger.info("║" + " EJECUCIÓN COMPLETADA EXITOSAMENTE".center(78) + "║")
    logger.info("║" + f"Finalizado: {datetime.now().isoformat()}".center(78) + "║")
    logger.info("╚" + "=" * 78 + "╝")
    
    return True


if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\n  Execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f" Fatal error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)
