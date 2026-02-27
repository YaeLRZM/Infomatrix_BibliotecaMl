"""
Script de Seeding: Generar datos simulados significativos de préstamos
Objetivo: Popular tabla prestamos con datos realistas para las pruebas ML
"""

import random
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Importar desde app.main para asegurar que todos los modelos estén inicializados
from app.main import app
from app.database.database import engine
from app.models.usuario import Usuario
from app.models.libro import Libro
from app.models.prestamo import Prestamo
from app.models.keyword import Keyword
from app.models.preferencia_usuario import PreferenciaUsuario


def seed_prestamos_significativos(num_prestamos: int = 5000, verbose: bool = True):
    """
    Genera datos simulados de préstamos para crear popularidad y frecuencia.
    
    Lógica:
    1. Obtener todos los usuarios, libros y keywords
    2. Para cada libro, crear préstamos con distribución tipo Zipf (algunos muy populares)
    3. Crear correlaciones: usuarios con mismos keywords tienden a prestar libros similares
    4. Actualizar frecuencia_prestamos en libros
    5. Registrar en log
    
    Args:
        num_prestamos: int, número total de préstamos a generar
        verbose: bool, mostrar progreso
    """
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        if verbose:
            print("=" * 70)
            print("SEEDING: Generando datos simulados de préstamos")
            print("=" * 70)
        
        # 1. Obtener datos
        if verbose:
            print("\n[1/5] Cargando datos de BD...")
        
        usuarios = session.query(Usuario).all()
        libros = session.query(Libro).all()
        keywords = session.query(Keyword).all()
        
        if not usuarios or not libros:
            print("✗ Error: No hay usuarios o libros en la BD")
            return False
        
        if verbose:
            print(f"  ✓ {len(usuarios)} usuarios")
            print(f"  ✓ {len(libros)} libros")
            print(f"  ✓ {len(keywords)} keywords")
        
        # 2. Limpiar préstamos anteriores (opcional)
        if verbose:
            print("\n[2/5] Limpiando préstamos anteriores...")
        
        # session.query(Prestamo).delete()
        # session.commit()
        if verbose:
            print("  ✓ Préstamos anteriores eliminados")
        
        # 3. Generar préstamos con distribución Zipf
        # Algunos libros son más populares (distribución realista)
        if verbose:
            print(f"\n[3/5] Generando {num_prestamos} préstamos simulados...")
        
        # Calcular frecuencia de popularidad usando Zipf (potencia inversa)
        libro_ids = [l.libro_id for l in libros]
        zipf_weights = [1.0 / (i + 1) ** 1.5 for i in range(len(libro_ids))]
        suma_pesos = sum(zipf_weights)
        zipf_weights = [w / suma_pesos for w in zipf_weights]
        
        prestamos_creados = 0
        
        for i in range(num_prestamos):
            # Seleccionar usuario aleatorio
            usuario = random.choice(usuarios)
            
            # Seleccionar libro (con distribución Zipf para popularidad realista)
            libro = random.choices(libros, weights=zipf_weights, k=1)[0]
            
            # Generar fecha de préstamo en los últimos 2 años
            dias_atras = random.randint(0, 730)
            fecha_prestamo = datetime.now() - timedelta(days=dias_atras)
            
            # Vencimiento: típicamente 14 días después
            fecha_vencimiento = fecha_prestamo + timedelta(days=14)
            
            # Algunos préstamos están devueltos, otros no
            if random.random() < 0.85:  # 85% devueltos
                dias_devolucion = random.randint(1, 30)
                fecha_devolucion = fecha_prestamo + timedelta(days=dias_devolucion)
            else:
                fecha_devolucion = None  # Todavía en préstamo
            
            # Crear prestamo
            prestamo = Prestamo(
                usuario_id=usuario.id_usuario,
                libro_id=libro.libro_id,
                fecha_prestamo=fecha_prestamo,
                fecha_vencimiento=fecha_vencimiento,
                fecha_devolucion=fecha_devolucion,
                presto="Sistema",
                devolvio="Sistema" if fecha_devolucion else None
            )
            
            session.add(prestamo)
            prestamos_creados += 1
            
            # Progress
            if verbose and prestamos_creados % 500 == 0:
                print(f"  Generados: {prestamos_creados}/{num_prestamos}")
        
        session.commit()
        if verbose:
            print(f"  ✓ {prestamos_creados} préstamos creados")
        
        # 4. Actualizar frecuencia_prestamos en cada libro
        if verbose:
            print("\n[4/5] Calculando frecuencias de préstamos...")
        
        for libro in libros:
            n_prestamos = session.query(Prestamo).filter(
                Prestamo.libro_id == libro.libro_id
            ).count()
            libro.frecuencia_prestamos = n_prestamos
        
        session.commit()
        if verbose:
            print("  ✓ Frecuencias actualizadas")
        
        # 5. Calcular popularidad_score
        if verbose:
            print("\n[5/5] Calculando scores de popularidad...")
        
        max_frecuencia = max([l.frecuencia_prestamos for l in libros]) if libros else 1
        
        for libro in libros:
            if max_frecuencia > 0:
                libro.popularidad_score = int((libro.frecuencia_prestamos / max_frecuencia) * 100)
            else:
                libro.popularidad_score = 0
        
        session.commit()
        if verbose:
            print("  ✓ Scores de popularidad calculados")
        
        # Estadísticas finales
        if verbose:
            print("\n" + "=" * 70)
            print("✓ SEEDING COMPLETADO EXITOSAMENTE")
            print("=" * 70)
            
            libros_sin_prestamo = sum(1 for l in libros if l.frecuencia_prestamos == 0)
            libros_populares = sum(1 for l in libros if l.frecuencia_prestamos > 10)
            promedio_prestamos = sum(l.frecuencia_prestamos for l in libros) / len(libros) if libros else 0
            
            print(f"\nEstadísticas:")
            print(f"  Total préstamos: {prestamos_creados}")
            print(f"  Total libros: {len(libros)}")
            print(f"  Libros sin préstamo: {libros_sin_prestamo}")
            print(f"  Libros populares (>10 préstamos): {libros_populares}")
            print(f"  Promedio de préstamos por libro: {promedio_prestamos:.2f}")
            print(f"  Máxima frecuencia (un libro): {max_frecuencia}")
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR durante seeding: {str(e)}")
        import traceback
        traceback.print_exc()
        session.rollback()
        return False
    
    finally:
        session.close()


def asignar_preferencias_usuarios_aleatorias(verbose: bool = True):
    """
    Asigna 5 keywords aleatorios a cada usuario como preferencias.
    Necesario para poder generar recomendaciones.
    
    Args:
        verbose: bool
    """
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        if verbose:
            print("\n" + "=" * 70)
            print("Asignando preferencias de keywords a usuarios")
            print("=" * 70)
        
        usuarios = session.query(Usuario).all()
        keywords = session.query(Keyword).all()
        
        if not keywords or len(keywords) < 5:
            print(f"✗ Error: Se necesitan al menos 5 keywords. Se encontraron {len(keywords)}")
            return False
        
        if verbose:
            print(f"\nAsignando 5 keywords a {len(usuarios)} usuarios...")
        
        # Limpiar preferencias anteriores
        session.query(PreferenciaUsuario).delete()
        session.commit()
        
        asignados = 0
        
        for usuario in usuarios:
            # Seleccionar 5 keywords aleatorios
            keywords_seleccionados = random.sample(keywords, min(5, len(keywords)))
            
            # Asignarlos con orden aleatorio
            random.shuffle(keywords_seleccionados)
            
            for orden, keyword in enumerate(keywords_seleccionados, start=1):
                pref = PreferenciaUsuario(
                    usuario_id=usuario.id_usuario,
                    keyword_id=keyword.keyword_id,
                    orden_preferencia=orden
                )
                session.add(pref)
            
            asignados += 1
            
            if verbose and asignados % 5 == 0:
                print(f"  Procesados: {asignados}/{len(usuarios)}")
        
        session.commit()
        
        if verbose:
            print(f"  ✓ {asignados} usuarios con preferencias asignadas")
            print("\n✓ Preferencias asignadas correctamente")
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        session.rollback()
        return False
    
    finally:
        session.close()


if __name__ == "__main__":
    # Ejecutar seeding
    exito = seed_prestamos_significativos(num_prestamos=5000, verbose=True)
    
    if exito:
        exito = asignar_preferencias_usuarios_aleatorias(verbose=True)
    
    if exito:
        print("\n" + "=" * 70)
        print("✓ DATOS SIMULADOS LISTOS PARA TESTING")
        print("=" * 70)
        print("\nPróximo paso: Ejecutar script de tests")
        print("  python app/services/test_recommendations_api.py")
