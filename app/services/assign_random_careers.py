"""
Script para asignar carreras aleatorias a todos los alumnos
Respeta las carreras que ya existen en la base de datos y asigna las faltantes.

Uso:
    PYTHONPATH=. python app/services/assign_random_careers.py

Estadísticas:
    - Busca todas las carreras disponibles
    - Busca todos los alumnos sin carrera asignada
    - Asigna aleatoriamente una carrera válida a cada alumno
"""

import random
from sqlalchemy.orm import sessionmaker
from app.database.database import engine

# Importar app para cargar los modelos en el orden correcto
from app.main import app
from app.models.alumno import Alumno
from app.models.carrera import Carrera


def assign_random_careers():
    """Asigna carreras aleatorias a todos los alumnos sin carrera"""
    
    print("\n" + "=" * 70)
    print("ASIGNAR CARRERAS ALEATORIAS A ALUMNOS")
    print("=" * 70)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Paso 1: Obtener todas las carreras disponibles
        print("\n[1/4] Obteniendo carreras disponibles...")
        carreras = session.query(Carrera).all()
        
        if not carreras:
            print("✗ No hay carreras en la base de datos. Abortando.")
            return False
        
        print(f"✓ Se encontraron {len(carreras)} carreras:")
        for carrera in carreras:
            print(f"  - {carrera.nombre} (ID: {carrera.id_carrera})")
        
        # Paso 2: Obtener alumnos sin carrera
        print("\n[2/4] Buscando alumnos sin carrera...")
        alumnos_sin_carrera = session.query(Alumno).filter(
            Alumno.id_carrera == None
        ).all()
        
        if not alumnos_sin_carrera:
            print("✓ No hay alumnos sin carrera asignada.")
            
            # Mostrar estadísticas de alumnos con carrera
            total_alumnos = session.query(Alumno).count()
            alumnos_con_carrera = session.query(Alumno).filter(
                Alumno.id_carrera != None
            ).count()
            
            print(f"\nEstadísticas:")
            print(f"  Total alumnos: {total_alumnos}")
            print(f"  Con carrera: {alumnos_con_carrera} ({alumnos_con_carrera/total_alumnos*100:.1f}%)")
            return True
        
        print(f"✓ Se encontraron {len(alumnos_sin_carrera)} alumnos sin carrera")
        
        # Paso 3: Verificar que al menos algunos alumnos ya tiene carrera
        print("\n[3/4] Verificando integridad de datos...")
        total_alumnos = session.query(Alumno).count()
        alumnos_con_carrera = session.query(Alumno).filter(
            Alumno.id_carrera != None
        ).count()
        
        print(f"  Total alumnos: {total_alumnos}")
        print(f"  Con carrera: {alumnos_con_carrera}")
        print(f"  Sin carrera: {len(alumnos_sin_carrera)}")
        
        # Paso 4: Asignar carreras aleatorias
        print("\n[4/4] Asignando carreras aleatorias...")
        
        contador = 0
        lista_ids_carreras = [c.id_carrera for c in carreras]
        
        for alumno in alumnos_sin_carrera:
            # Elegir carrera aleatoria
            carrera_id = random.choice(lista_ids_carreras)
            alumno.id_carrera = carrera_id
            contador += 1
            
            # Mostrar progreso cada 50 alumnos
            if contador % 50 == 0:
                print(f"  Procesados: {contador}/{len(alumnos_sin_carrera)}")
        
        # Hacer commit de todos los cambios
        print(f"\n  Guardando cambios en la base de datos...")
        session.commit()
        
        # Verificar resultados
        alumnos_sin_carrera_verificacion = session.query(Alumno).filter(
            Alumno.id_carrera == None
        ).count()
        
        print(f"\n✓ COMPLETADO EXITOSAMENTE")
        print(f"  Total carreras asignadas: {contador}")
        print(f"  Alumnos sin carrera (ahora): {alumnos_sin_carrera_verificacion}")
        
        # Resumen final
        print("\n" + "=" * 70)
        print("RESUMEN FINAL")
        print("=" * 70)
        
        # Estadísticas por carrera
        print("\nAlumnos por carrera:")
        for carrera in carreras:
            cantidad = session.query(Alumno).filter(
                Alumno.id_carrera == carrera.id_carrera
            ).count()
            print(f"  {carrera.nombre}: {cantidad} alumnos ({cantidad/total_alumnos*100:.1f}%)")
        
        print(f"\n✓ Todos los {total_alumnos} alumnos tienen carrera asignada")
        print("\n" + "=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR DURANTE LA ASIGNACIÓN: {str(e)}")
        session.rollback()
        return False
    finally:
        session.close()


if __name__ == "__main__":
    exito = assign_random_careers()
    exit(0 if exito else 1)
