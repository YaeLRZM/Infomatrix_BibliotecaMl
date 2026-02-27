#!/usr/bin/env python3
"""
Script SIMPLE: Ejecuta manualmente cada paso con control total
"""

import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Importar modelos
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.libro import Libro
from app.models.prestamo import Prestamo
from app.models.entrenamiento_ml import EntrenabilidadML
from app.models.preferencia_usuario import PreferenciaUsuario
from app.models.score_libro import ScoreLibro

# Otros modelos para que SQLAlchemy los registre
from app.models.alumno import Alumno
from app.models.carrera import Carrera
from app.models.rol import Rol
from app.models.permiso import Permiso
from app.models.usuario_rol import UsuarioRol
from app.models.rol_permiso import RolPermiso
from app.models.libro import Editorial, Clasificacion
from app.models.autor import Autor
from app.models.keyword import Keyword
from app.models.biblioteca import Biblioteca
from app.models.motivo import Motivo
from app.models.metodos_acceso import MetodoAcceso
from app.models.entrada_biblioteca import EntradaBiblioteca

from sqlalchemy.orm import sessionmaker
from sqlalchemy import text, func
from app.database.database import engine
from app.ml.recommendation_engine import RecommendationEngine
import random

print("\n" + "=" * 80)
print("INICIO: Generación de 10,000 préstamos + Entrenamiento + Validación")
print("=" * 80)

Session = sessionmaker(bind=engine)

# ======== PASO 1 ========
print("\n[1/3] Generando 10,000 préstamos simulados...")

session = Session()
try:
    usuarios = session.query(Usuario).all()
    libros = session.query(Libro).all()
    
    print(f"  Usuarios: {len(usuarios):,}, Libros: {len(libros):,}")
    
    usuario_ids = [u.id_usuario for u in usuarios]
    libro_ids = [l.libro_id for l in libros]
    
    libro_weights = [max(1, len(libro_ids) - i) for i in range(len(libro_ids))]
    usuario_weights = [max(1, len(usuario_ids) - i) for i in range(len(usuario_ids))]
    
    prestamos_existentes = session.query(Prestamo).count()
    prestamos_set = {(p.usuario_id, p.libro_id) for p in session.query(Prestamo).all()}
    
    print(f"  Préstamos actuales: {prestamos_existentes:,}")
    
    nuevos = []
    fecha_base = datetime.now() - timedelta(days=365)
    
    # for i in range(10000):
    #     usuario_id = random.choices(usuario_ids, weights=usuario_weights, k=1)[0]
    #     libro_id = random.choices(libro_ids, weights=libro_weights, k=1)[0]
        
    #     if (usuario_id, libro_id) in prestamos_set:
    #         libro_id = random.choice(libro_ids)
    #         if (usuario_id, libro_id) in prestamos_set:
    #             continue
        
    #     fecha = fecha_base + timedelta(days=random.randint(0, 365))
    #     prestamo = Prestamo(
    #         usuario_id=usuario_id,
    #         libro_id=libro_id,
    #         fecha_prestamo=fecha,
    #         fecha_vencimiento=fecha + timedelta(days=14),
    #         fecha_devolucion=fecha + timedelta(days=random.randint(1, 30)) if random.random() > 0.2 else None,
    #         presto='SISTEMA',
    #         devolvio='SISTEMA' if random.random() > 0.2 else None
    #     )
    #     nuevos.append(prestamo)
    #     prestamos_set.add((usuario_id, libro_id))
        
    #     if (i + 1) % 2000 == 0:
    #         print(f"    {i + 1:,}/10,000 generados")
    
    session.bulk_save_objects(nuevos)
    session.commit()
    
    total = session.query(Prestamo).count()
    print(f"   Paso 1 completado: {total:,} préstamos totales\n")
    
finally:
    session.close()

# ======== PASO 2 ========
print("[2/3] Entrenamiento del modelo ML...")
print("  Actualizando frecuencias de préstamos...")

session = Session()
try:
    # Actualizar frecuencias
    frecuencias = session.execute(text("""
        SELECT libro_id, COUNT(*) as freq FROM prestamos GROUP BY libro_id
    """)).fetchall()
    
    freq_dict = {libro_id: freq for libro_id, freq in frecuencias}
    libros = session.query(Libro).all()
    
    for libro in libros:
        libro.frecuencia_prestamos = freq_dict.get(libro.libro_id, 0)
    
    session.commit()
    libros_con_freq = session.query(Libro).filter(Libro.frecuencia_prestamos > 0).count()
    print(f"    ✓ {libros_con_freq:,} libros con frecuencia > 0")
    
    # Calcular popularidad
    print("  Calculando scores de popularidad...")
    libros = session.query(Libro).all()
    max_freq = max([l.frecuencia_prestamos for l in libros]) if libros else 0
    
    for libro in libros:
        if max_freq > 0:
            libro.popularidad_score = int((libro.frecuencia_prestamos / max_freq) * 100)
        else:
            libro.popularidad_score = 0
    
    session.commit()
    print(f"    ✓ Scores de popularidad calculados (máximo: {max_freq})")
    
    # Registrar entrenamiento
    print("  Generando recomendaciones...")
    entrenamiento = EntrenabilidadML(
        estado='en_progreso',
        fecha_inicio=datetime.now()
    )
    session.add(entrenamiento)
    session.commit()
    
    # Motor de recomendaciones
    engine_ml = RecommendationEngine(session, k_vecinos=5)
    usuarios = session.query(Usuario).limit(1).all()  
    usuarios_proc = 0
    scores_gen = 0
    
    print(f"    Procesando {len(usuarios)} usuarios...")
    
    for usuario in usuarios:
        try:
            prefs = session.query(PreferenciaUsuario).filter(
                PreferenciaUsuario.usuario_id == usuario.id_usuario
            ).count()
            
            if prefs > 0:
                recos = engine_ml.generar_recomendaciones(usuario.id_usuario, limite=15, verbose=False)
                
                if recos:
                    n = engine_ml.guardar_recomendaciones_cache(usuario.id_usuario, recos)
                    scores_gen += n
            
            usuarios_proc += 1
            
            if usuarios_proc % 10 == 0:
                print(f"    {usuarios_proc}/{len(usuarios)} usuarios procesados")
                
        except Exception as e:
            print(f"    Advertencia usuario {usuario.id_usuario}: {str(e)[:50]}")
            pass
    
    entrenamiento.fecha_fin = datetime.now()
    entrenamiento.estado = 'completado'
    entrenamiento.usuarios_procesados = usuarios_proc
    entrenamiento.libros_procesados = session.query(Libro).count()
    entrenamiento.scores_generados = scores_gen
    entrenamiento.version_algoritmo = '1.0'
    
    session.commit()
    
    print(f"   Paso 2 completado: {usuarios_proc:,} usuarios, {scores_gen:,} scores\n")
    
finally:
     session.close()

# # ======== PASO 3 ========
# print("[3/3] Validando recomendaciones (5 usuarios)...")

# session = Session()
# try:
#     usuarios_con_prefs = session.execute(
#         text("""
#             SELECT DISTINCT u.id_usuario, p.nombre, COUNT(pu.id_preferencia) as num_prefs
#             FROM usuarios u
#             JOIN personas p ON u.id_persona = p.id_persona
#             LEFT JOIN preferencias_usuario pu ON u.id_usuario = pu.usuario_id
#             WHERE pu.id_preferencia IS NOT NULL
#             GROUP BY u.id_usuario, p.nombre
#             LIMIT 5
#         """)
#     ).fetchall()
    
#     print(f"  Usuarios a validar: {len(usuarios_con_prefs)}\n")
    
#     engine_ml = RecommendationEngine(session, k_vecinos=5)
    
#     for idx, (usuario_id, nombre, num_prefs) in enumerate(usuarios_con_prefs, 1):
#         print(f"  USUARIO {idx}: ID={usuario_id} | {nombre} | {num_prefs} preferencias")
#         print("  " + "-" * 76)
        
#         recos = engine_ml.obtener_recomendaciones_cache(usuario_id, limite=15)
#         if not recos:
#             recos = engine_ml.generar_recomendaciones(usuario_id, limite=15)
        
#         if recos:
#             for rank, rec in enumerate(recos[:15], 1):
#                 titulo = rec['titulo'][:50]
#                 score = rec['score_final']
#                 print(f"    #{rank:2d}. {titulo}")
#                 print(f"         Score: {score:.2f} | Colab: {rec['score_colaborativo']:.1f} | Contenido: {rec['score_contenido']:.1f} | Popularidad: {rec['score_popularidad']:.1f}")
#                 print(f"         Razón: {rec['razon'][:50]}")
#         else:
#             print("      Sin recomendaciones disponibles")
        
#         print()
    
#     print(" Paso 3 completado\n")
    
# finally:
#     session.close()

# FIN
print("=" * 80)
print("✅ EJECUCIÓN COMPLETADA EXITOSAMENTE")
print("=" * 80)
print(f"Finalización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
