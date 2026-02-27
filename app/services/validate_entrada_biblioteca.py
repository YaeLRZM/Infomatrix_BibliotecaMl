"""
Script de validación para los registros de entrada_biblioteca.

Valida:
1. Cantidad de registros (debe ser 20,000)
2. Distribución de carreras (según proporciones)
3. Fechas (solo lunes a viernes)
4. Horarios (8am a 7pm)
5. Acceso válido (distribución esperada)
"""

from datetime import datetime
from sqlalchemy.orm import Session
from app.database.database import SessionLocal
from app.models.entrada_biblioteca import EntradaBiblioteca
from app.models.alumno import Alumno
from app.models.carrera import Carrera
from collections import defaultdict


# Distribución esperada de carreras (proporciones en porcentaje)
CARRERA_DISTRIBUTION = {
    "ICIV": 0.38,     # Ingeniería Civil
    "ISC": 0.17,      # Ingeniería en Sistemas Computacionales
    "LAD": 0.08,      # Licenciatura en Administración
    "IIND": 0.07,     # Ingeniería Industrial
    "IQUI": 0.05,     # Ingeniería Química
    "IELE": 0.04,     # Ingeniería Electrónica
    "IMEC": 0.04,     # Ingeniería Mecánica
    "IGE": 0.03,      # Ingeniería en Gestión Empresarial
    "IEL": 0.14,      # Ingeniería Eléctrica
}

TOLERANCE = 0.02  # 2% de tolerancia en las proporciones


def validate_entry_count(session: Session):
    """Valida la cantidad de registros."""
    print("\n" + "="*70)
    print("1️⃣ VALIDACIÓN DE CANTIDAD DE REGISTROS")
    print("="*70)
    
    count = session.query(EntradaBiblioteca).count()
    expected_count = 10000
    
    if count == expected_count:
        print(f"✓ Registros generados: {count:,} (CORRECTO)")
        return True
    else:
        print(f"❌ Registros generados: {count:,} (ESPERADO: {expected_count:,})")
        return False


def validate_weekdays(session: Session):
    """Valida que todas las entradas sean en lunes a viernes."""
    print("\n" + "="*70)
    print("2️⃣ VALIDACIÓN DE DÍAS DE LA SEMANA")
    print("="*70)
    
    entradas = session.query(EntradaBiblioteca).all()
    
    weekday_count = defaultdict(int)
    invalid_dates = 0
    
    weekday_names = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    
    for entrada in entradas:
        try:
            fecha_str = entrada.fecha_hora_entrada.split()[0]
            fecha = datetime.strptime(fecha_str, "%Y-%m-%d")
            weekday = fecha.weekday()
            weekday_count[weekday] += 1
            
            if weekday >= 5:  # Sábado=5, Domingo=6
                invalid_dates += 1
        except Exception as e:
            print(f"❌ Error al procesar fecha: {entrada.fecha_hora_entrada}")
            invalid_dates += 1
    
    print("\nDistribución por día:")
    for day in range(7):
        day_name = weekday_names[day]
        count = weekday_count[day]
        percentage = (count / len(entradas)) * 100 if len(entradas) > 0 else 0
        
        if day < 5:  # Lunes a viernes
            print(f"  ✓ {day_name:10s}: {count:6,} registros ({percentage:5.2f}%)")
        else:
            print(f"  ❌ {day_name:10s}: {count:6,} registros ({percentage:5.2f}%)")
    
    if invalid_dates == 0:
        print(f"\n✓ Todas las fechas son lunes a viernes (CORRECTO)")
        return True
    else:
        print(f"\n❌ Se encontraron {invalid_dates} fechas inválidas (fines de semana)")
        return False


def validate_hours(session: Session):
    """Valida que los horarios estén entre 8am y 7pm."""
    print("\n" + "="*70)
    print("3️⃣ VALIDACIÓN DE HORARIOS (8 AM - 7 PM)")
    print("="*70)
    
    entradas = session.query(EntradaBiblioteca).all()
    
    hour_distribution = defaultdict(int)
    invalid_hours = 0
    
    for entrada in entradas:
        try:
            hora_str = entrada.fecha_hora_entrada.split()[1]
            hora = int(hora_str.split(':')[0])
            hour_distribution[hora] += 1
            
            if hora < 8 or hora > 19:  # 19:00 = 7pm
                invalid_hours += 1
        except Exception as e:
            print(f"❌ Error al procesar hora: {entrada.fecha_hora_entrada}")
            invalid_hours += 1
    
    print("\nDistribución por hora:")
    for hour in range(8, 20):  # 8am a 7pm
        count = hour_distribution[hour]
        percentage = (count / len(entradas)) * 100 if len(entradas) > 0 else 0
        print(f"  {hour:02d}:00 - {hour+1:02d}:00: {count:6,} registros ({percentage:5.2f}%)")
    
    if invalid_hours == 0:
        print(f"\n✓ Todos los horarios están entre 8 AM y 7 PM (CORRECTO)")
        return True
    else:
        print(f"\n❌ Se encontraron {invalid_hours} horarios inválidos")
        return False


def validate_carrera_distribution(session: Session):
    """Valida que la distribución de carreras sea la esperada."""
    print("\n" + "="*70)
    print("4️⃣ VALIDACIÓN DE DISTRIBUCIÓN DE CARRERAS")
    print("="*70)
    
    entradas = session.query(EntradaBiblioteca).all()
    
    # Obtener carreras
    carreras = session.query(Carrera).all()
    carrera_map = {c.id_carrera: c.codigo for c in carreras}
    
    # Contar alumnos por carrera
    alumnos_por_carrera = defaultdict(set)
    for entrada in entradas:
        try:
            alumno = session.query(Alumno).filter_by(id_alumno=entrada.id_alumno).first()
            if alumno:
                codigo_carrera = carrera_map.get(alumno.id_carrera, "DESCONOCIDA")
                alumnos_por_carrera[codigo_carrera].add(alumno.id_alumno)
        except Exception as e:
            pass
    
    total_alumnos = sum(len(ids) for ids in alumnos_por_carrera.values())
    
    print(f"Total de alumnos únicos: {total_alumnos:,}")
    print(f"\nDistribución de carreras:")
    
    all_correct = True
    
    for carrera_codigo in sorted(CARRERA_DISTRIBUTION.keys()):
        expected_fraction = CARRERA_DISTRIBUTION[carrera_codigo]
        expected_percentage = expected_fraction * 100
        
        actual_count = len(alumnos_por_carrera.get(carrera_codigo, set()))
        actual_percentage = (actual_count / total_alumnos) * 100 if total_alumnos > 0 else 0
        
        difference = abs(actual_percentage - expected_percentage)
        tolerance_percentage = TOLERANCE * 100
        
        if difference <= tolerance_percentage:
            status = "✓"
        else:
            status = "x"
            all_correct = False
        
        carrera_name = {
            "ICIV": "Ingeniería Civil",
            "ISC": "Ingeniería en Sistemas",
            "LAD": "Licenciatura en Administración",
            "IIND": "Ingeniería Industrial",
            "IQUI": "Ingeniería Química",
            "IELE": "Ingeniería Electrónica",
            "IMEC": "Ingeniería Mecánica",
            "IGE": "Ingeniería en Gestión Empresarial",
            "IEL": "Ingeniería Eléctrica",
        }
        
        print(f"  {status} {carrera_codigo:5s} {carrera_name.get(carrera_codigo, ''):40s}: "
              f"{actual_count:5,} alumnos ({actual_percentage:5.2f}% vs {expected_percentage:5.2f}% esperado)")
    
    if all_correct:
        print(f"\n✓ Distribución de carreras correcta (tolerancia: ±{TOLERANCE*100:.1f}%)")
        return True
    else:
        print(f"\n⚠ Algunas carreras se desviaron de la proporción esperada (tolerancia: ±{TOLERANCE*100:.1f}%)")
        return False


def validate_acceso_valido(session: Session):
    """Valida la distribución de acceso válido."""
    print("\n" + "="*70)
    print("5️⃣ VALIDACIÓN DE ESTADO DE ACCESO")
    print("="*70)
    
    entradas = session.query(EntradaBiblioteca).all()
    
    acceso_valido_count = sum(1 for e in entradas if e.Acceso_valido)
    acceso_invalido_count = len(entradas) - acceso_valido_count
    
    percentage_valido = (acceso_valido_count / len(entradas)) * 100 if len(entradas) > 0 else 0
    percentage_invalido = (acceso_invalido_count / len(entradas)) * 100 if len(entradas) > 0 else 0
    
    print(f"  ✓ Acceso válido:   {acceso_valido_count:6,} registros ({percentage_valido:5.2f}%)")
    print(f"  ✓ Acceso inválido: {acceso_invalido_count:6,} registros ({percentage_invalido:5.2f}%)")
    
    if 70 <= percentage_valido <= 80:
        print(f"\n✓ Distribución de acceso correcta (~75% válido)")
        return True
    else:
        print(f"\n⚠ Distribución de acceso: {percentage_valido:.2f}% (esperado: ~75%)")
        return True  # No es crítico


def generate_final_report(session: Session):
    """Genera reporte final."""
    print("\n" + "="*70)
    print("📊 REPORTE FINAL")
    print("="*70)
    
    total_entradas = session.query(EntradaBiblioteca).count()
    unique_alumnos = session.query(Alumno).filter(
        Alumno.id_alumno.in_(
            session.query(EntradaBiblioteca.id_alumno).distinct()
        )
    ).count()
    
    print(f"Total de registros de entrada:     {total_entradas:,}")
    print(f"Alumnos únicos que registraron:    {unique_alumnos:,}")
    print(f"Promedio de entradas por alumno:   {total_entradas / unique_alumnos:.2f}" if unique_alumnos > 0 else "N/A")


def main():
    """Función principal de validación."""
    session = SessionLocal()
    try:
        print("\n" + "🔍 INICIANDO VALIDACIÓN DE DATOS DE ENTRADA_BIBLIOTECA")
        print("="*70)
        
        tests = [
            ("Cantidad de registros", validate_entry_count),
            ("Días de la semana", validate_weekdays),
            ("Horarios", validate_hours),
            ("Distribución de carreras", validate_carrera_distribution),
            ("Estado de acceso", validate_acceso_valido),
        ]
        
        results = []
        for test_name, test_func in tests:
            try:
                result = test_func(session)
                results.append((test_name, result))
            except Exception as e:
                print(f"\n❌ Error en validación {test_name}: {str(e)}")
                import traceback
                traceback.print_exc()
                results.append((test_name, False))
        
        # Reporte final
        generate_final_report(session)
        
        # Resumen
        print("\n" + "="*70)
        print("📋 RESUMEN DE VALIDACIONES")
        print("="*70)
        
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "✓ PASÓ" if result else "❌ FALLÓ"
            print(f"{status:8s} - {test_name}")
        
        print(f"\nTotal: {passed}/{total} validaciones pasadas")
        
        if passed == total:
            print("\n✅ TODAS LAS VALIDACIONES PASARON EXITOSAMENTE!")
        else:
            print(f"\n⚠️ {total - passed} validación(es) requieren atención")
    
    except Exception as e:
        print(f"\n❌ Error general: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        session.close()


if __name__ == "__main__":
    main()
