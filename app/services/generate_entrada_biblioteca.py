"""
Script para generar 10,000 registros simulados para entrada_biblioteca.

Simula datos de los últimos 2 meses (lunes a viernes).
Asigna carreras a alumnos según proporciones específicas.
Horarios: 8am a 7pm.
"""

import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database.database import engine, SessionLocal
from models.entrada_biblioteca import EntradaBiblioteca
from models.alumno import Alumno
from  models.motivo import Motivo
from models.metodos_acceso import MetodoAcceso
from models.biblioteca import Biblioteca
from models.carrera import Carrera
import sys
import os
from datetime import datetime, timedelta



# Distribución de carreras (proporciones en porcentaje)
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


def get_random_date_in_workweek(start_date, end_date):
    """Genera una fecha aleatoria entre start_date y end_date, solo lunes a viernes."""
    while True:
        random_date = start_date + timedelta(
            days=random.randint(0, (end_date - start_date).days)
        )
        # 0=Monday, 6=Sunday
        if random_date.weekday() < 5:  # Lunes a viernes
            return random_date


def get_random_time():
    """Genera una hora aleatoria entre 8am y 7pm."""
    hour = random.randint(8, 19)
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return f"{hour:02d}:{minute:02d}:{second:02d}"


def assign_carrera_to_student(alumnos_por_carrera):
    """Elige una carrera según la distribución de probabilidades."""
    carreras_list = list(CARRERA_DISTRIBUTION.keys())
    probabilidades = list(CARRERA_DISTRIBUTION.values())
    return random.choices(carreras_list, weights=probabilidades, k=1)[0]


def create_fake_alumnos(session: Session, num_alumnos: int = 500):
    """
    Crea alumnos simulados si no existen suficientes.
    Asigna carreras según las proporciones.
    """
    existing_alumnos = session.query(Alumno).count()
    
    if existing_alumnos >= num_alumnos:
        print(f"✓ Ya existen {existing_alumnos} alumnos. Usando existentes.")
        return
    
    print(f"⚠ Solo existen {existing_alumnos} alumnos. Creando {num_alumnos - existing_alumnos} nuevos.")
    
    carreras = session.query(Carrera).filter(
        Carrera.codigo.in_(CARRERA_DISTRIBUTION.keys())
    ).all()
    
    carrera_map = {c.codigo: c.id_carrera for c in carreras}
    
    from app.models.persona import Persona
    
    for i in range(num_alumnos - existing_alumnos):
        # Crear persona
        persona = Persona(
            nombre=f"Alumno_{i+1}",
            apellido=f"Simulado_{i+1}",
            email=f"alumno_{i+1}@.edu",
            telefono=f"555{random.randint(1000, 9999)}"
        )
        session.add(persona)
        session.flush()
        
        # Asignar carrera según distribución
        carrera_codigo = assign_carrera_to_student({})
        id_carrera = carrera_map.get(carrera_codigo)
        
        if not id_carrera:
            print(f"⚠ No encontrada carrera con código {carrera_codigo}")
            continue
        
        alumno = Alumno(
            id_persona=persona.id_persona,
            id_carrera=id_carrera,
            num_control=f"NC{i+1:06d}",
            semestre="3"
        )
        session.add(alumno)
    
    session.commit()
    print(f"✓ Alumnos creados exitosamente.")


def generate_entradas_biblioteca(session: Session, num_records: int = 1000):
    """
    Genera num_records registros simulados para entrada_biblioteca.
    """
    print(f"\n{'='*70}")
    print(f"Generando {num_records:,} registros de entrada_biblioteca")
    print(f"{'='*70}\n")
    
    # Obtener datos existentes
    alumnos = session.query(Alumno).all()
    motivos = session.query(Motivo).all()
    metodos_acceso = session.query(MetodoAcceso).all()
    bibliotecas = session.query(Biblioteca).all()
    
    if not alumnos:
        print("❌ No hay alumnos en la base de datos.")
        return False
    
    if not motivos:
        print("❌ No hay motivos en la base de datos.")
        return False
    
    if not metodos_acceso:
        print("❌ No hay métodos de acceso en la base de datos.")
        return False
    
    if not bibliotecas:
        print("❌ No hay bibliotecas en la base de datos.")
        return False
    
    print(f"✓ Datos encontrados:")
    print(f"  - Alumnos: {len(alumnos):,}")
    print(f"  - Motivos: {len(motivos)}")
    print(f"  - Métodos de acceso: {len(metodos_acceso)}")
    print(f"  - Bibliotecas: {len(bibliotecas)}\n")
    
    # Calcular rango de fechas (últimos 2 meses)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=60)
    
    print(f"Rango de fechas: {start_date.date()} a {end_date.date()}")
    print(f"Horarios: 8:00 AM a 7:00 PM\n")
    
    # Generar registros
    batch_size = 1000
    entradas = []
    
    print("Generando registros...")
    for i in range(num_records):
        fecha = get_random_date_in_workweek(start_date, end_date)
        tiempo = get_random_time()
        fecha_hora = f"{fecha.date()} {tiempo}"
        
        entrada = EntradaBiblioteca(
            id_biblioteca=random.choice(bibliotecas).id_biblioteca,
            id_motivo=random.choice(motivos).id_motivo,
            id_alumno=random.choice(alumnos).id_alumno,
            id_metodo_acceso=random.choice(metodos_acceso).id_metodo_acceso,
            fecha_hora_entrada=fecha_hora,
            Acceso_valido=random.choice([True, True, True, False])  # 75% acceso válido
        )
        entradas.append(entrada)
        
        # Guardar en lotes
        if (i + 1) % batch_size == 0:
            session.add_all(entradas)
            session.commit()
            entradas = []
            print(f"  ✓ {i + 1:,}/{num_records:,} registros creados")
    
    # Guardar últimos registros
    if entradas:
        session.add_all(entradas)
        session.commit()
    
    print(f"\n✓ {num_records:,} registros generados exitosamente!")
    return True


def main():
    """Función principal."""
    session = SessionLocal()
    try:
        # Generar registros de entrada usando alumnos existentes
        success = generate_entradas_biblioteca(session, num_records=10000)
        
        if success:
            print("\n✅ Proceso completado exitosamente!")
        else:
            print("\n❌ El proceso no se completó.")
    
    except Exception as e:
        print(f"\n❌ Error durante la generación: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        session.close()


if __name__ == "__main__":
    main()
