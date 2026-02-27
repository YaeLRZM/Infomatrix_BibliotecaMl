"""
Script para generar 10,000 préstamos simulados adicionales
Crea relaciones realistas entre usuarios y libros con distribución no uniforme
(simulando que algunos libros son más populares que otros)

Uso: python generate_10k_prestamos.py
"""

import sys
import os
import random
from datetime import datetime, timedelta
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database.database import get_db, engine
from app.models.usuario import Usuario
from app.models.libro import Libro
from app.models.prestamo import Prestamo

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def generar_prestamos_simulados(cantidad: int = 10000, verbose: bool = True):
    """
    Genera préstamos simulados de forma inteligente:
    1. Algunos usuarios son más activos que otros (distribución Zipf)
    2. Algunos libros son más populares que otros
    3. Evita duplicados (mismo usuario + libro en fecha cercana)
    
    Args:
        cantidad: número de préstamos a generar (default 10000)
        verbose: mostrar progreso
    
    Returns:
        dict con estadísticas de generación
    """
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Obtener usuarios y libros
        usuarios = session.query(Usuario).all()
        libros = session.query(Libro).all()
        
        if not usuarios or not libros:
            logger.error("No hay usuarios o libros en la base de datos")
            return {'error': 'Base de datos vacía'}
        
        num_usuarios = len(usuarios)
        num_libros = len(libros)
        
        logger.info(f"Generando {cantidad:,} préstamos simulados...")
        logger.info(f"  - Usuarios disponibles: {num_usuarios:,}")
        logger.info(f"  - Libros disponibles: {num_libros:,}")
        
        # Crear mapas para acceso rápido
        usuario_ids = [u.id_usuario for u in usuarios]
        libro_ids = [l.libro_id for l in libros]
        
        # Generar distribución no uniforme (algunos libros más populares)
        # Usar weighted selection: los primeros libros tienen probabilidad más alta
        libro_weights = [max(1, num_libros - i) for i in range(num_libros)]
        
        # Distribución de usuarios activos (Zipf-like)
        usuario_weights = [max(1, num_usuarios - i) for i in range(num_usuarios)]
        
        # Guardar préstamos existentes para evitar duplicados en fecha cercana
        prestamos_existentes = session.query(Prestamo).all()
        prestamos_set = {(p.usuario_id, p.libro_id) for p in prestamos_existentes}
        
        if verbose:
            logger.info(f"Préstamos existentes: {len(prestamos_set):,}")
        
        # Generar nuevo s préstamos
        nuevos_prestamos = []
        fechas_basadas = True  # Generar con fechas realistas
        fecha_base = datetime.now() - timedelta(days=365)  # Último año
        duplicados_evitados = 0
        
        for i in range(cantidad):
            # Seleccionar usuario con ponderación (algunos más activos)
            usuario_id = random.choices(usuario_ids, weights=usuario_weights, k=1)[0]
            
            # Seleccionar libro con ponderación (algunos más populares)
            libro_id = random.choices(libro_ids, weights=libro_weights, k=1)[0]
            
            # Evitar duplicados en período corto de tiempo
            if (usuario_id, libro_id) in prestamos_set:
                duplicados_evitados += 1
                # Intentar con otro libro
                libro_id = random.choice(libro_ids)
                if (usuario_id, libro_id) in prestamos_set:
                    continue
            
            # Generar fecha aleatoria en el último año
            if fechas_basadas:
                dias_offset = random.randint(0, 365)
                fecha_prestamo = fecha_base + timedelta(days=dias_offset)
            else:
                fecha_prestamo = datetime.now()
            
            # Crear registro
            prestamo = Prestamo(
                usuario_id=usuario_id,
                libro_id=libro_id,
                fecha_prestamo=fecha_prestamo,
                fecha_vencimiento=fecha_prestamo + timedelta(days=14),
                # Algunos devolvieron, otros no
                fecha_devolucion=fecha_prestamo + timedelta(
                    days=random.randint(1, 30)
                ) if random.random() > 0.2 else None,  # 80% devolvieron
                presto='SISTEMA',
                devolvio='SISTEMA' if random.random() > 0.2 else None
            )
            
            nuevos_prestamos.append(prestamo)
            prestamos_set.add((usuario_id, libro_id))
            
            if verbose and (i + 1) % 1000 == 0:
                logger.info(f"  Procesados: {i + 1:,}/{cantidad:,}")
        
        # Guardar en BD
        logger.info(f"Guardando {len(nuevos_prestamos):,} préstamos en BD...")
        session.bulk_save_objects(nuevos_prestamos, return_defaults=False)
        session.commit()
        
        # Estadísticas
        total_prestamos = session.query(Prestamo).count()
        
        logger.info("✓ Préstamos generados exitosamente")
        logger.info(f"  - Nuevos préstamos: {len(nuevos_prestamos):,}")
        logger.info(f"  - Duplicados evitados: {duplicados_evitados:,}")
        logger.info(f"  - Total préstamos en BD: {total_prestamos:,}")
        
        # Mostrar distribución
        dist_por_usuario = session.execute(
            """
            SELECT COUNT(prestamo_id) as cnt FROM prestamos 
            GROUP BY usuario_id 
            ORDER BY cnt DESC LIMIT 10
            """
        ).fetchall()
        
        if dist_por_usuario:
            logger.info("  - Top 10 usuarios más activos:")
            for idx, (cnt,) in enumerate(dist_por_usuario, 1):
                logger.info(f"    {idx}. {cnt} préstamos")
        
        dist_por_libro = session.execute(
            """
            SELECT COUNT(prestamo_id) as cnt FROM prestamos 
            GROUP BY libro_id 
            ORDER BY cnt DESC LIMIT 10
            """
        ).fetchall()
        
        if dist_por_libro:
            logger.info("  - Top 10 libros más populares:")
            for idx, (cnt,) in enumerate(dist_por_libro, 1):
                logger.info(f"    {idx}. {cnt} préstamos")
        
        return {
            'status': 'success',
            'nuevos_prestamos': len(nuevos_prestamos),
            'total_prestamos': total_prestamos,
            'duplicados_evitados': duplicados_evitados
        }
        
    except Exception as e:
        logger.error(f"Error generando préstamos: {str(e)}")
        import traceback
        traceback.print_exc()
        session.rollback()
        return {'error': str(e)}
    
    finally:
        session.close()


if __name__ == '__main__':
    resultado = generar_prestamos_simulados(10000, verbose=True)
    
    if 'error' in resultado:
        logger.error(f"Resultado: {resultado['error']}")
        sys.exit(1)
    else:
        logger.info(f"Generación completada: {resultado}")
        sys.exit(0)
