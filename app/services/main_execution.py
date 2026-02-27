#!/usr/bin/env python3
"""
Script MAESTRO SIMPLIFICADO Y ROBUSTO
Ejecuta de forma secuencial:
1. Generar 10,000 préstamos simulados
2. Ejecutar entrenamiento completo del modelo ML
3. Validar calidad de recomendaciones con 5 usuarios

Uso: python app/services/main_execution.py
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Importar modelos AL PRINCIPIO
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
from sqlalchemy import text
from app.database.database import engine
from app.core.logging_config import configurar_logging
from app.ml.training import entrenar_modelo_completo
from app.ml.recommendation_engine import RecommendationEngine

logger = configurar_logging(__name__)


def main():
    """Ejecutor principal"""
    
    print("\n" + "╔" + "=" * 78 + "╗")
    print("║ EJECUCIÓN COMPLETA: GENERACIÓN + ENTRENAMIENTO + VALIDACIÓN".center(80) + "║")
    print("║" + f"Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}".center(80) + "║")
    print("╚" + "=" * 78 + "╝\n")
    
    
    print("=" * 80)
    print("PASO 1: GENERANDO 10,000 PRÉSTAMOS SIMULADOS")
    print("=" * 80)
    
    session = sessionmaker(bind=engine)()
    
    try:
        import random
        from datetime import timedelta
        
        usuarios = session.query(Usuario).all()
        libros = session.query(Libro).all()
        
        print(f"✓ Usuarios: {len(usuarios):,}")
        print(f"✓ Libros: {len(libros):,}")
        
        usuario_ids = [u.id_usuario for u in usuarios]
        libro_ids = [l.libro_id for l in libros]
        
        # Ponderaciones
        libro_weights = [max(1, len(libro_ids) - i) for i in range(len(libro_ids))]
        usuario_weights = [max(1, len(usuario_ids) - i) for i in range(len(usuario_ids))]
        
        prestamos_existentes = session.query(Prestamo).all()
        prestamos_set = {(p.usuario_id, p.libro_id) for p in prestamos_existentes}
        
        print(f"✓ Préstamos existentes: {len(prestamos_set):,}")
        
        # Generar 10,000 nuevos
        nuevos = []
        fecha_base = datetime.now() - timedelta(days=365)
        
        for i in range(10000):
            usuario_id = random.choices(usuario_ids, weights=usuario_weights, k=1)[0]
            libro_id = random.choices(libro_ids, weights=libro_weights, k=1)[0]
            
            if (usuario_id, libro_id) in prestamos_set:
                libro_id = random.choice(libro_ids)
                if (usuario_id, libro_id) in prestamos_set:
                    continue
            
            fecha = fecha_base + timedelta(days=random.randint(0, 365))
            
            prestamo = Prestamo(
                usuario_id=usuario_id,
                libro_id=libro_id,
                fecha_prestamo=fecha,
                fecha_vencimiento=fecha + timedelta(days=14),
                fecha_devolucion=fecha + timedelta(days=random.randint(1, 30)) if random.random() > 0.2 else None,
                presto='SISTEMA',
                devolvio='SISTEMA' if random.random() > 0.2 else None
            )
            nuevos.append(prestamo)
            prestamos_set.add((usuario_id, libro_id))
            
            if (i + 1) % 2000 == 0:
                print(f"  Generados: {i + 1:,}/10,000")
        
        session.bulk_save_objects(nuevos)
        session.commit()
        
        total = session.query(Prestamo).count()
        print(f"\n PASO 1 COMPLETADO")
        print(f"  ✓ Nuevos préstamos: {len(nuevos):,}")
        print(f"  ✓ Total en BD: {total:,}\n")
        
    except Exception as e:
        print(f"\n ERROR PASO 1: {e}\n")
        session.rollback()
        return False
    finally:
        session.close()
    
   #entrenamiento
    print("=" * 80)
    print("PASO 2: EJECUTANDO ENTRENAMIENTO COMPLETO")
    print("=" * 80)
    
    session = sessionmaker(bind=engine)()
    
    try:
        resultado = entrenar_modelo_completo(session, verbose=True)
        
        if resultado.get('estado') == 'completado':
            print(f"\n PASO 2 COMPLETADO")
            print(f"  ✓ Usuarios procesados: {resultado.get('usuarios_procesados', 0):,}")
            print(f"  ✓ Scores generados: {resultado.get('scores_generados', 0):,}")
            print(f"  ✓ Libros procesados: {resultado.get('libros_procesados', 0):,}\n")
        else:
            print(f"\n ERROR: {resultado.get('mensaje_error', 'Error desconocido')}\n")
            return False
            
    except Exception as e:
        print(f"\n ERROR PASO 2: {e}\n")
        import traceback
        traceback.print_exc()
        session.rollback()
        return False
    finally:
        session.close()
    
    #validacion
    print("=" * 80)
    print("PASO 3: VALIDANDO RECOMENDACIONES (5 USUARIOS)")
    print("=" * 80)
    
    session = sessionmaker(bind=engine)()
    
    try:
        # Obtener 5 usuarios con preferencias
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
            print(" No hay usuarios con preferencias")
            return False
        
        print(f"✓ Usuarios para validar: {len(usuarios_con_prefs)}\n")
        
        engine_ml = RecommendationEngine(session, k_vecinos=5)
        
        # Procesar cada usuario
        for idx, (usuario_id, nombre, num_prefs) in enumerate(usuarios_con_prefs, 1):
            print(f"\n{'─' * 80}")
            print(f"USUARIO #{idx}: ID={usuario_id} | {nombre} | {num_prefs} preferencias")
            print(f"{'─' * 80}")
            
            try:
                # Intentar caché primero
                recos = engine_ml.obtener_recomendaciones_cache(usuario_id, limite=15)
                
                if not recos:
                    recos = engine_ml.generar_recomendaciones(usuario_id, limite=15)
                
                if recos:
                    print(f"✓ {len(recos)} recomendaciones\n")
                    
                    # Top 15
                    for rank, rec in enumerate(recos[:15], 1):
                        titulo = rec['titulo'][:55]
                        autor = rec['autor'][:40]
                        score = rec['score_final']
                        razon = rec['razon'][:50]
                        
                        print(f"  {rank:2d}. {titulo}")
                        print(f"       Autor: {autor}")
                        print(f"       Score: {score:.2f} | Colab: {rec['score_colaborativo']:.2f} | Cont: {rec['score_contenido']:.2f} | Pop: {rec['score_popularidad']:.2f}")
                        print(f"       Razón: {razon}")
                        if rec['keywords_match']:
                            print(f"       Keywords: {', '.join(rec['keywords_match'][:2])}")
                        print()
                else:
                    print(f"  Sin recomendaciones disponibles\n")
                    
            except Exception as e:
                print(f" Error usuario {usuario_id}: {str(e)}\n")
        
        print("=" * 80)
        print(" VALIDACIÓN COMPLETADA")
        print("=" * 80)
        
    except Exception as e:
        print(f" ERROR PASO 3: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        return False
    finally:
        session.close()
    
    #confirmar salida
    print("\n\n" + "╔" + "=" * 78 + "╗")
    print("║  EJECUCIÓN COMPLETADA EXITOSAMENTE".center(80) + "║")
    print("║" + f"Finalizado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}".center(80) + "║")
    print("╚" + "=" * 78 + "╝\n")
    
    return True


if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n  Execution interrupted")
        sys.exit(1)
