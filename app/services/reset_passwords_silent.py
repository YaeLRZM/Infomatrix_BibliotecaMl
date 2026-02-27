"""
Script simple para resetear las contraseñas de TODOS LOS ALUMNOS
Sin preguntas interactivas - ideal para automatización

Uso:
    PYTHONPATH=. python app/services/reset_passwords_silent.py [nueva_contraseña]

Ejemplo:
    PYTHONPATH=. python app/services/reset_passwords_silent.py MyPass123!
    PYTHONPATH=. python app/services/reset_passwords_silent.py  # Usa contraseña por defecto
"""

import sys
from sqlalchemy.orm import sessionmaker
from app.database.database import engine

# Importar app para cargar todos los modelos en el orden correcto
from app.main import app
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.core.security import hash_password


def reset_passwords_silent(password_nueva: str = "MyPass123!"):
    """Resetea todas las contraseñas de alumnos sin preguntas"""
    
    print(f"\n{'='*70}")
    print("RESETEO DE CONTRASEÑAS - ALUMNOS")
    print(f"{'='*70}")
    print(f"\nContraseña nueva: {password_nueva}")
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Buscar alumnos
        print("\n[1/3] Buscando alumnos...")
        alumnos = session.query(Alumno).all()
        print(f"✓ Encontrados {len(alumnos)} alumnos")
        
        # Encriptar contraseña
        print("\n[2/3] Encriptando con bcrypt...")
        password_encriptada = hash_password(password_nueva)
        print(f"✓ Contraseña encriptada")
        
        # Actualizar
        print("\n[3/3] Actualizando base de datos...")
        contador = 0
        
        for alumno in alumnos:
            usuario = session.query(Usuario).filter_by(
                id_persona=alumno.id_persona
            ).first()
            
            if usuario:
                usuario.password = password_encriptada
                contador += 1
        
        session.commit()
        
        print(f"✓ {contador} contraseñas actualizadas\n")
        return True
        
    except Exception as e:
        print(f"✗ ERROR: {str(e)}\n")
        session.rollback()
        return False
    finally:
        session.close()


if __name__ == "__main__":
    # Obtener contraseña del argumento o usar por defecto
    password = sys.argv[1] if len(sys.argv) > 1 else "MyPass123!"
    
    exito = reset_passwords_silent(password)
    sys.exit(0 if exito else 1)
