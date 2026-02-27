"""
Script para resetear las contraseñas de TODOS LOS ALUMNOS
Encripta la contraseña usando bcrypt (la misma lógica del programa)
y la actualiza en la base de datos.

Uso:
    PYTHONPATH=. python app/services/reset_student_passwords.py

ADVERTENCIA: Este script modifica TODAS las contraseñas de alumnos
"""

from sqlalchemy.orm import sessionmaker
from app.database.database import engine
from app.core.security import hash_password
from datetime import datetime

# Importar app para cargar todos los modelos en el orden correcto
from app.main import app
from app.models.usuario import Usuario
from app.models.alumno import Alumno

# Configuración
PASSWORD_NUEVA = "MyPass123!"  # Contraseña nueva para todos los alumnos


def reset_passwords():
    """Resetea todas las contraseñas de alumnos con la nueva contraseña encriptada"""
    
    print("\n" + "=" * 70)
    print("RESET DE CONTRASEÑAS - TODOS LOS ALUMNOS")
    print("=" * 70)
    print(f"\nContraseña nueva: {PASSWORD_NUEVA}")
    print("Método de encriptación: bcrypt (passlib.context.CryptContext)")
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Paso 1: Buscar TODOS los alumnos
        print("\n[1/3] Buscando alumnos en la base de datos...")
        alumnos = session.query(Alumno).all()
        
        if not alumnos:
            print("✗ No se encontraron alumnos. Abortando.")
            return False
        
        print(f"✓ Se encontraron {len(alumnos)} alumnos")
        
        # Paso 2: Encriptar la contraseña
        print("\n[2/3] Encriptando contraseña con bcrypt...")
        password_encriptada = hash_password(PASSWORD_NUEVA)
        print(f"✓ Contraseña encriptada correctamente")
        print(f"  Hash: {password_encriptada[:50]}...")
        
        # Paso 3: Actualizar contraseñas
        print("\n[3/3] Actualizando contraseñas en base de datos...")
        
        contador = 0
        for alumno in alumnos:
            try:
                usuario = session.query(Usuario).filter_by(
                    id_persona=alumno.id_persona
                ).first()
                
                if usuario:
                    usuario.password = password_encriptada
                    contador += 1
                    
                    # Mostrar progreso cada 50 alumnos
                    if contador % 50 == 0:
                        print(f"  Procesados: {contador}/{len(alumnos)}")
            except Exception as e:
                print(f"✗ Error al actualizar alumno {alumno.id_alumno}: {str(e)}")
        
        # Hacer commit de todos los cambios
        print("\n  Guardando cambios en la base de datos...")
        session.commit()
        
        print(f"\n✓ COMPLETADO EXITOSAMENTE")
        print(f"  Total alumnos actualizados: {contador}/{len(alumnos)}")
        
        # Resumen
        print("\n" + "=" * 70)
        print("RESUMEN")
        print("=" * 70)
        print(f"\n✓ Todas las contraseñas de alumnos han sido encriptadas y actualizadas")
        print(f"\nAhora todos los alumnos pueden acceder con:")
        print(f"  Usuario: <su correo>")
        print(f"  Contraseña: {PASSWORD_NUEVA}")
        print(f"\nTotal alumnos con acceso restaurado: {contador}")
        print("\n" + "=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR DURANTE LA ACTUALIZACIÓN: {str(e)}")
        session.rollback()
        return False
    finally:
        session.close()


def verificar_contraseña(usuario_id: int, password_a_probar: str) -> bool:
    """
    Verifica que una contraseña sea correcta para un usuario
    (Útil para testing después de resetear)
    """
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        usuario = session.query(Usuario).filter_by(id_usuario=usuario_id).first()
        if not usuario:
            return False
        
        # Verificar la contraseña usando la lógica del programa
        from app.core.security import verify_password
        return verify_password(password_a_probar, usuario.password)
    finally:
        session.close()


if __name__ == "__main__":
    import sys
    
    # Confirmación de seguridad
    print("\n⚠️  ADVERTENCIA")
    print("=" * 70)
    print("Este script MODIFICARÁ TODAS las contraseñas de alumnos")
    print("La nueva contraseña será: MyPass123!")
    print("=" * 70)
    
    confirmacion = input("\n¿Estás seguro de que quieres continuar? (sí/no): ").strip().lower()
    
    if confirmacion not in ['sí', 'si', 'yes']:
        print("\n✗ Operación cancelada.")
        sys.exit(1)
    
    # Ejecutar reset
    exito = reset_passwords()
    
    if exito:
        # Testing opcional
        prueba = input("\n¿Deseas verificar que una contraseña fue actualizada? (sí/no): ").strip().lower()
        
        if prueba in ['sí', 'si', 'yes']:
            try:
                usuario_id = int(input("Ingresa ID de usuario para verificar: "))
                
                if verificar_contraseña(usuario_id, PASSWORD_NUEVA):
                    print(f"✓ La contraseña '{PASSWORD_NUEVA}' es correcta para usuario {usuario_id}")
                else:
                    print(f"✗ La contraseña no coincide para usuario {usuario_id}")
            except ValueError:
                print("✗ ID inválido")
        
        sys.exit(0)
    else:
        sys.exit(1)
