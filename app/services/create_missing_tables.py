#!/usr/bin/env python3
"""
Script para crear/actualizar tablas faltantes en la BD
Específicamente: scores_libros, entrenamiento_ml, preferencia_usuario
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

print("Importando modelos para registrar en Base...")

# Importar TODOS los modelos para que SQLAlchemy los registre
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

from app.database.base import Base
from app.database.database import engine
from sqlalchemy import text, inspect

print("✓ Modelos importados correctamente\n")

# Obtener inspector para ver tablas existentes
inspector = inspect(engine)
tablas_existentes = set(inspector.get_table_names())

print(f"Tablas existentes en la BD: {len(tablas_existentes)}")
print(f"  {', '.join(sorted(tablas_existentes)[:10])}")
print(f"  ... y más")

# Tablas que necesitamos
tablas_requeridas = {
    'scores_libros': 'Score de recomendaciones por usuario',
    'entrenamiento_ml': 'Auditoría de entrenamientos ML',
    'preferencia_usuario': 'Preferencias (keywords) de usuarios'
}

print("\nTablas requeridas para ML:")
for tabla, descripcion in tablas_requeridas.items():
    existe = tabla in tablas_existentes
    status = "✓ EXISTE" if existe else "x FALTA"
    print(f"  {status}: {tabla} ({descripcion})")

# Crear tablas faltantes
tablas_faltantes = set(tablas_requeridas.keys()) - tablas_existentes

if tablas_faltantes:
    print(f"\n  Creando {len(tablas_faltantes)} tabla(s) faltante(s)...")
    
    try:
        # Esto creará todas las tablas del Base que no existan
        Base.metadata.create_all(engine)
        print(" Tablas creadas exitosamente!")
        
        # Verificar que se crearon
        inspector = inspect(engine)
        tablas_ahora = set(inspector.get_table_names())
        
        for tabla in tablas_faltantes:
            if tabla in tablas_ahora:
                print(f"  ✓ {tabla} creada")
            else:
                print(f"   {tabla} no se creó correctamente")
                
    except Exception as e:
        print(f" Error creando tablas: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
else:
    print("\n Todas las tablas requeridas existen correctamente")

print("\n" + "="*80)
print("Estado de la BD después de crear tablas:")
print("="*80)

# Verificar índices
connection = engine.connect()
try:
    # Verificar si las tablas se crearon con sus índices
    for tabla in ['scores_libros', 'entrenamiento_ml', 'preferencia_usuario']:
        try:
            result = connection.execute(text(f"""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_name = '{tabla}'
            """))
            existe = result.scalar() > 0
            status = "✓" if existe else "x"
            print(f"{status} {tabla}: existe={existe}")
        except Exception as e:
            print(f"  {tabla}: error al verificar ({type(e).__name__})")

finally:
    connection.close()

print("\n Script de creación de tablas completado")
