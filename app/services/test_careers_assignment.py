"""
Script de verificación: TEST de relación Alumno-Carrera
Valida que todos los alumnos tengan carrera y que la relación funcione correctamente

Uso:
    PYTHONPATH=. python app/services/test_careers_assignment.py
"""

from sqlalchemy.orm import sessionmaker
from sqlalchemy import func
from app.database.database import engine

# Importar app para cargar modelos
from app.main import app
from app.models.alumno import Alumno
from app.models.carrera import Carrera
from app.models.persona import Persona


def test_careers_assignment():
    """Test para validar que las carreras fueron asignadas correctamente"""
    
    print("\n" + "=" * 70)
    print("TEST: VERIFICACIÓN DE CARRERAS ASIGNADAS")
    print("=" * 70)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Test 1: Contar alumnos sin carrera
        print("\n[TEST 1] Verificar que NO hay alumnos sin carrera...")
        alumnos_sin_carrera = session.query(Alumno).filter(
            Alumno.id_carrera == None
        ).count()
        
        if alumnos_sin_carrera == 0:
            print("✓ PASS - Todos los alumnos tienen carrera asignada")
        else:
            print(f"✗ FAIL - {alumnos_sin_carrera} alumnos sin carrera")
            return False
        
        # Test 2: Contar total de alumnos
        print("\n[TEST 2] Contar total de alumnos...")
        total_alumnos = session.query(Alumno).count()
        print(f"✓ PASS - Total alumnos: {total_alumnos}")
        
        # Test 3: Verificar que todas las carreras tienen alumnos
        print("\n[TEST 3] Verificar que todas las carreras tienen alumnos...")
        carreras = session.query(Carrera).all()
        carreras_sin_alumnos = []
        
        for carrera in carreras:
            alumnos_carrera = session.query(Alumno).filter(
                Alumno.id_carrera == carrera.id_carrera
            ).count()
            
            if alumnos_carrera == 0:
                carreras_sin_alumnos.append(carrera.nombre)
        
        if not carreras_sin_alumnos:
            print(f"✓ PASS - Todas las {len(carreras)} carreras tienen alumnos")
        else:
            print(f"✗ FAIL - Carreras sin alumnos: {carreras_sin_alumnos}")
            return False
        
        # Test 4: Verificar relaciones con JOIN (prueba de integridad)
        print("\n[TEST 4] Verificar integridad de relaciones (JOIN)...")
        alumnos_con_relacion = session.query(Alumno).join(Carrera).count()
        
        if alumnos_con_relacion == total_alumnos:
            print(f"✓ PASS - {alumnos_con_relacion} alumnos con carrera relacionada")
        else:
            print(f"✗ FAIL - Solo {alumnos_con_relacion}/{total_alumnos} relaciones válidas")
            return False
        
        # Test 5: Verificar que puedo acceder a la carrera desde el alumno
        print("\n[TEST 5] Verificar acceso a carrera desde alumno...")
        alumno_test = session.query(Alumno).first()
        
        try:
            carrera_nombre = alumno_test.carrera.nombre
            print(f"✓ PASS - Alumno ID {alumno_test.id_alumno} -> Carrera: {carrera_nombre}")
        except Exception as e:
            print(f"✗ FAIL - Error al acceder a carrera: {str(e)}")
            return False
        
        # Test 6: Consulta compleja: Alumno + Persona + Carrera
        print("\n[TEST 6] Verificar relación triple (Alumno-Persona-Carrera)...")
        consulta = session.query(
            Alumno.id_alumno,
            Persona.nombre,
            Carrera.nombre.label('carrera_nombre')
        ).join(Persona).join(Carrera).limit(5)
        
        resultados = consulta.all()
        
        if len(resultados) == 5:
            print(f"✓ PASS - Consulta triple funciona correctamente:")
            for alumno_id, nombre, carrera in resultados:
                print(f"    - ID {alumno_id}: {nombre[:30]:30} → {carrera}")
        else:
            print(f"✗ FAIL - La consulta retornó {len(resultados)} registros")
            return False
        
        # Test 7: Estadísticas por carrera
        print("\n[TEST 7] Estadísticas de distribución...")
        estadisticas = session.query(
            Carrera.nombre,
            func.count(Alumno.id_alumno).label('cantidad')
        ).join(Alumno).group_by(Carrera.id_carrera).order_by(
            func.count(Alumno.id_alumno).desc()
        ).all()
        
        print(f"✓ PASS - Distribución de alumnos por carrera:")
        for carrera_nombre, cantidad in estadisticas:
            porcentaje = (cantidad / total_alumnos) * 100
            print(f"    - {carrera_nombre:40} {cantidad:4} alumnos ({porcentaje:5.1f}%)")
        
        # Test 8: Validar integridad de IDs foráneos
        print("\n[TEST 8] Validar integridad de IDs foráneos...")
        carreras_ids = session.query(Carrera.id_carrera).all()
        carreras_ids_set = {c[0] for c in carreras_ids}
        
        alumnos_carreras_ids = session.query(Alumno.id_carrera).distinct().all()
        alumnos_carreras_ids_set = {c[0] for c in alumnos_carreras_ids}
        
        if alumnos_carreras_ids_set.issubset(carreras_ids_set):
            print(f"✓ PASS - Todos los ID de carrera en alumnos son válidos")
        else:
            invalidos = alumnos_carreras_ids_set - carreras_ids_set
            print(f"✗ FAIL - IDs de carrera inválidos: {invalidos}")
            return False
        
        # Resumen
        print("\n" + "=" * 70)
        print("RESUMEN DE TESTS")
        print("=" * 70)
        print(f"\n✓ TODOS LOS TESTS PASARON (8/8)")
        print(f"\nEstadísticas Finales:")
        print(f"  Total alumnos: {total_alumnos}")
        print(f"  Total carreras disponibles: {len(carreras)}")
        print(f"  Alumnos sin carrera: {alumnos_sin_carrera}")
        print(f"  Alumnos con carrera válida: {alumnos_con_relacion}")
        print(f"\n✓ Las relaciones Alumno-Carrera están correctamente asignadas")
        print("\n" + "=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR DURANTE EL TEST: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        session.close()


if __name__ == "__main__":
    exito = test_careers_assignment()
    exit(0 if exito else 1)
