#!/usr/bin/env python3
"""
Script de Diagnóstico - Verificar estado actual de la BD
Revisa: préstamos, scores, entrenamientos, popularidad, etc.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Importar modelos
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
from sqlalchemy import text

Session = sessionmaker(bind=engine)
session = Session()

print("\n" + "=" * 80)
print("DIAGNÓSTICO DE BASE DE DATOS - Estado actual")
print("=" * 80)

try:
    # 1. CONTADOR DE PRÉSTAMOS
    print("\n1️⃣  TABLA PRÉSTAMOS:")
    total_prestamos = session.query(Prestamo).count()
    print(f"   Total de préstamos: {total_prestamos:,}")
    
    # Distribución por usuario
    result = session.execute(text("""
        SELECT usuario_id, COUNT(*) as cnt 
        FROM prestamos 
        GROUP BY usuario_id 
        ORDER BY cnt DESC 
        LIMIT 5
    """)).fetchall()
    
    if result:
        print("   Top 5 usuarios más activos:")
        for usuario_id, cnt in result:
            print(f"     - Usuario {usuario_id}: {cnt} préstamos")
    
    # Distribución por libro
    result = session.execute(text("""
        SELECT libro_id, COUNT(*) as cnt 
        FROM prestamos 
        GROUP BY libro_id 
        ORDER BY cnt DESC 
        LIMIT 5
    """)).fetchall()
    
    if result:
        print("   Top 5 libros más prestados:")
        for libro_id, cnt in result:
            print(f"     - Libro {libro_id}: {cnt} préstamos")
    
    # 2. ESTADO DE FRECUENCIA_PRESTAMOS EN LIBROS
    print("\n2️⃣  TABLA LIBROS - Frecuencia de préstamos:")
    libros_con_freq = session.query(Libro).filter(Libro.frecuencia_prestamos > 0).count()
    libros_sin_freq = session.query(Libro).filter(Libro.frecuencia_prestamos == 0).count()
    print(f"   Libros con frecuencia > 0: {libros_con_freq:,}")
    print(f"   Libros con frecuencia = 0: {libros_sin_freq:,}")
    
    # Máxima frecuencia
    max_libro = session.query(Libro).order_by(Libro.frecuencia_prestamos.desc()).first()
    if max_libro:
        print(f"   Máximo frecuencia: Libro {max_libro.libro_id} con {max_libro.frecuencia_prestamos} préstamos")
    
    # 3. ESTADO DE SCORES (POPULARIDAD)
    print("\n3️⃣  TABLA LIBROS - Scores de popularidad:")
    libros_con_score = session.query(Libro).filter(Libro.popularidad_score > 0).count()
    libros_sin_score = session.query(Libro).filter(Libro.popularidad_score == 0).count()
    print(f"   Libros con popularidad_score > 0: {libros_con_score:,}")
    print(f"   Libros con popularidad_score = 0: {libros_sin_score:,}")
    
    # Libros con mayores scores
    libros_top = session.query(Libro).order_by(Libro.popularidad_score.desc()).limit(3).all()
    if libros_top:
        print("   Top 3 libros por popularidad_score:")
        for libro in libros_top:
            print(f"     - Libro {libro.libro_id}: score={libro.popularidad_score}, freq={libro.frecuencia_prestamos}")
    
    # 4. TABLA SCORES_LIBRO (CACHÉ DE RECOMENDACIONES)
    print("\n4️⃣  TABLA SCORES_LIBRO (Caché de recomendaciones):")
    total_scores = session.query(ScoreLibro).count()
    print(f"   Total scores guardados: {total_scores:,}")
    
    # Usuarios con scores
    usuarios_con_scores = session.execute(text("""
        SELECT COUNT(DISTINCT usuario_id) as cnt
        FROM score_libro
    """)).scalar()
    print(f"   Usuarios con scores: {usuarios_con_scores}")
    
    # 5. TABLA ENTRENAMIENTO_ML (AUDITORÍA)
    print("\n5️⃣  TABLA ENTRENAMIENTO_ML (Auditoría de entrenamientos):")
    total_entrenamientos = session.query(EntrenabilidadML).count()
    print(f"   Total registros: {total_entrenamientos}")
    
    if total_entrenamientos > 0:
        ultimo_entrenamiento = session.query(EntrenabilidadML).order_by(
            EntrenabilidadML.fecha_inicio.desc()
        ).first()
        
        print(f"   Último entrenamiento:")
        print(f"     - Estado: {ultimo_entrenamiento.estado}")
        print(f"     - Fecha inicio: {ultimo_entrenamiento.fecha_inicio}")
        print(f"     - Fecha fin: {ultimo_entrenamiento.fecha_fin}")
        print(f"     - Usuarios procesados: {ultimo_entrenamiento.usuarios_procesados}")
        print(f"     - Libros procesados: {ultimo_entrenamiento.libros_procesados}")
        print(f"     - Scores generados: {ultimo_entrenamiento.scores_generados}")
        if ultimo_entrenamiento.mensaje_error:
            print(f"     - Error: {ultimo_entrenamiento.mensaje_error}")
    
    # 6. VERIFICACIÓN DE PREFERENCIAS DE USUARIO
    print("\n6️⃣  TABLA PREFERENCIA_USUARIO:")
    total_prefs = session.query(PreferenciaUsuario).count()
    usuarios_con_prefs = session.execute(text("""
        SELECT COUNT(DISTINCT usuario_id) as cnt
        FROM preferencia_usuario
    """)).scalar() or 0
    
    print(f"   Total preferencias: {total_prefs:,}")
    print(f"   Usuarios con preferencias: {usuarios_con_prefs:,}")
    
    # 7. RESUMEN GENERAL
    print("\n7️⃣  RESUMEN GENERAL:")
    total_usuarios = session.query(Usuario).count()
    total_libros = session.query(Libro).count()
    total_keywords = session.query(Keyword).count()
    
    print(f"   Total usuarios: {total_usuarios:,}")
    print(f"   Total libros: {total_libros:,}")
    print(f"   Total keywords: {total_keywords:,}")
    print(f"   Total préstamos: {total_prestamos:,}")
    
    # 8. ESTADO DEL SISTEMA
    print("\n  ESTADO DEL SISTEMA ML:")
    if total_prestamos > 0 and libros_con_score > 0 and total_scores > 0:
        print("   Sistema PREPARADO:")
        print("      - Préstamos: ✓")
        print("      - Scores de popularidad: ✓")
        print("      - Caché de recomendaciones: ✓")
    elif total_prestamos > 0 and libros_con_score > 0:
        print("    Sistema PARCIALMENTE preparado:")
        print("      - Préstamos: ✓")
        print("      - Scores de popularidad: ✓")
        print("      - Caché de recomendaciones: (falta generar)")
    elif total_prestamos > 0:
        print("    Sistema INCOMPLETO:")
        print("      - Préstamos: ✓")
        print("      - Scores de popularidad: (falta calcular)")
        print("      - Caché de recomendaciones: (falta generar)")
    else:
        print("   Sistema VACÍO: No hay préstamos")
    
    print("\n" + "=" * 80)
    
finally:
    session.close()
