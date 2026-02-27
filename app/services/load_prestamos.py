
"""
Script para cargar préstamos históricos a partir del archivo datos_historicos.csv.
El CSV contiene las columnas: No. Cuenta, Usuario, Titulo.
Para cada fila se crea un registro en la tabla prestamos, relacionando el alumno (a través de su usuario)
con el libro cuyo título coincida (insensible a mayúsculas/minúsculas).

Uso: python cargar_prestamos_v4.py
"""

import logging
import sys
import os

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.database.base import Base
from app.models.alumno import Alumno
from app.models.usuario import Usuario
from app.models.persona import Persona
from app.models.libro import Libro
from app.models.prestamo import Prestamo
from app.models.carrera import Carrera
from app.models.autor import Autor, libros_autores
from app.models.keyword import Keyword, libros_keywords

# -----------------------------------------------------------------------------
# CONFIGURACIÓN
# -----------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",  
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

DATABASE_URL = "postgresql://load_data:MyPass123!@localhost:5432/biblioteca_db2"
CSV_PATH = "datos_historicos.csv"      


def get_usuario_from_num_control(session: Session, num_cta: str):
    """
    Dado un número de control, retorna el objeto Usuario correspondiente.
    Primero busca el Alumno por num_control, luego el Usuario asociado a su persona.
    """
    alumno = session.query(Alumno).filter(Alumno.num_control == num_cta).first()
    if not alumno:
        return None
    usuario = session.query(Usuario).filter(Usuario.id_persona == alumno.id_persona).first()
    return usuario

def get_libro_by_titulo(session: Session, titulo: str):
    """
    Busca un libro por título (case-insensitive). Si hay múltiples coincidencias,
    retorna el primero y emite una advertencia.
    """
    titulo_clean = titulo.strip()
    libros = session.query(Libro).filter(Libro.titulo.ilike(titulo_clean)).all()
    if not libros:
        return None
    if len(libros) > 1:
        logger.warning(f"Múltiples libros con título '{titulo_clean}'. Se usará el primero (ID: {libros[0].libro_id})")
    return libros[0]


def cargar_prestamos(csv_path: str, session: Session):
    logger.info("Iniciando carga de préstamos desde %s", csv_path)

    df = pd.read_csv(csv_path, encoding="utf-8-sig", keep_default_na=False)
    total_filas = len(df)
    logger.info(f"Total de filas en CSV: {total_filas}")

    stats = {
        "prestamos_creados": 0,
        "alumnos_no_encontrados": 0,
        "libros_no_encontrados": 0,
        "errores": 0,
    }

    for idx, row in df.iterrows():
        with session.begin_nested():
            try:
                num_cta = str(row["No. Cuenta"]).strip()
                titulo = str(row["Titulo"]).strip()

                if not num_cta or not titulo:
                    logger.warning(f"Fila {idx}: número de cuenta o título vacío, se omite.")
                    stats["errores"] += 1
                    continue   

                usuario = get_usuario_from_num_control(session, num_cta)
                if not usuario:
                    logger.warning(f"Fila {idx}: alumno con cuenta '{num_cta}' no encontrado.")
                    stats["alumnos_no_encontrados"] += 1
                    continue

                libro = get_libro_by_titulo(session, titulo)
                if not libro:
                    logger.warning(f"Fila {idx}: libro con título '{titulo}' no encontrado.")
                    stats["libros_no_encontrados"] += 1
                    continue

                prestamo = Prestamo(
                    usuario_id=usuario.id_usuario,
                    libro_id=libro.libro_id
                )
                session.add(prestamo)
                stats["prestamos_creados"] += 1


            except Exception as e:
                logger.error(f"Error en fila {idx}: {e}", exc_info=True)
                stats["errores"] += 1

        if (idx + 1) % 100 == 0:
            session.commit()
            logger.info(f"Procesadas {idx + 1} filas...")
    session.commit()
    logger.info("Carga completada. Estadísticas:")
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")

def main():
    logger.info("Conectando a la base de datos...")
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    try:
        logger.info("Iniciando proceso...")
        cargar_prestamos(CSV_PATH, session)
        logger.info("Proceso finalizado.")
    except Exception as e:
        logger.error(f"Error fatal: {e}", exc_info=True)
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == "__main__":
    main()