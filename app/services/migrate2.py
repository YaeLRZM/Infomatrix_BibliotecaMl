#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import re
import sys
import os
from datetime import datetime
from typing import Dict, Optional

import pandas as pd
import unidecode
from passlib.context import CryptContext
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# Ajustar path para encontrar el paquete 'app'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.database.base import Base
from app.models.autor import Autor, libros_autores
from app.models.keyword import Keyword, libros_keywords
from app.models.libro import Libro, Editorial, Clasificacion
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.models.prestamo import Prestamo
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.models.carrera import Carrera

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
DEFAULT_PASSWORD = "MyPass123!"
EMAIL_DOMAIN = "@itoaxaca.edu.mx"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SEMESTRE_MAP = { 
    20: "DOCEAVO",
    21: "DECIMO",
    22: "OCTAVO",
    23: "SEXTO",
    24: "CUARTO",
    25: "SEGUNDO",
}

# -----------------------------------------------------------------------------
# FUNCIONES AUXILIARES
# -----------------------------------------------------------------------------
def normalize_text(text: Optional[str]) -> Optional[str]:
    if pd.isna(text) or text is None:
        return None
    text = unidecode.unidecode(str(text))
    text = text.upper().strip()
    return text if text else None

def parse_clasificacion(clasificacion_str: Optional[str]) -> Dict[str, Optional[str]]:
    if pd.isna(clasificacion_str) or not clasificacion_str:
        return {
            "clasificacion_completa": None,
            "dewey_numero": None,
            "color": None,
            "cutter": None,
        }
    clasificacion_completa = str(clasificacion_str).strip()
    parts = clasificacion_completa.split("-", 1)
    if len(parts) == 2:
        before_hyphen = parts[0].strip()
        after_hyphen = parts[1].strip()
        subparts = after_hyphen.split(" ", 1)
        color = subparts[0].strip() if subparts else None
        cutter = subparts[1].strip() if len(subparts) > 1 else None
        dewey_numero = before_hyphen
    else:
        dewey_numero = clasificacion_completa
        color = None
        cutter = None
    return {
        "clasificacion_completa": clasificacion_completa,
        "dewey_numero": dewey_numero,
        "color": color,
        "cutter": cutter,
    }

def split_keywords(keywords_str: Optional[str]) -> list:
    if pd.isna(keywords_str) or not keywords_str:
        return []
    raw_keywords = re.split(r"[;,]\s*", str(keywords_str))
    keywords = []
    for kw in raw_keywords:
        kw = normalize_text(kw)
        if kw:
            keywords.append(kw)
    return keywords

def get_or_create_autor(session: Session, nombre_normalizado: str, nombre_original: Optional[str] = None) -> Autor:
    nombre_normalizado = normalize_text(nombre_normalizado)
    if not nombre_normalizado:
        raise ValueError("El nombre normalizado del autor no puede estar vacío")
    with session.no_autoflush:
        autor = session.query(Autor).filter_by(nombre_normalizado=nombre_normalizado).first()
    if not autor:
        autor = Autor(
            nombre_normalizado=nombre_normalizado,
            nombre_original=nombre_original
        )
        session.add(autor)
        session.flush()  # Obtiene ID, no hace commit
    return autor

def get_or_create_editorial(session: Session, nombre_normalizado: str) -> Editorial:
    nombre_normalizado = normalize_text(nombre_normalizado)
    if not nombre_normalizado:
        raise ValueError("El nombre normalizado de la editorial no puede estar vacío")
    with session.no_autoflush:
        editorial = session.query(Editorial).filter_by(nombre_normalizado=nombre_normalizado).first()
    if not editorial:
        editorial = Editorial(nombre_normalizado=nombre_normalizado)
        session.add(editorial)
        session.flush()
    return editorial

def get_or_create_clasificacion(session: Session, clasificacion_str: str) -> Optional[Clasificacion]:
    if pd.isna(clasificacion_str) or not clasificacion_str:
        return None
    parsed = parse_clasificacion(clasificacion_str)
    with session.no_autoflush:
        clasificacion = session.query(Clasificacion).filter_by(
            clasificacion_completa=parsed["clasificacion_completa"]
        ).first()
    if not clasificacion:
        clasificacion = Clasificacion(
            clasificacion_completa=parsed["clasificacion_completa"],
            dewey_numero=parsed["dewey_numero"],
            color=parsed["color"],
            cutter=parsed["cutter"]
        )
        session.add(clasificacion)
        session.flush()
    return clasificacion

def get_or_create_keyword(session: Session, palabra: str) -> Keyword:
    palabra = normalize_text(palabra)
    if not palabra:
        raise ValueError("La keyword no puede estar vacía")
    with session.no_autoflush:
        keyword = session.query(Keyword).filter_by(palabra=palabra).first()
    if not keyword:
        keyword = Keyword(palabra=palabra)
        session.add(keyword)
        session.flush()
    return keyword

def ensure_roles(session: Session):
    roles = ["alumno", "bibliotecario", "administrador"]
    for nombre in roles:
        rol = session.query(Rol).filter_by(nombre=nombre).first()
        if not rol:
            rol = Rol(nombre=nombre, descripcion=f"Rol de {nombre}")
            session.add(rol)
    session.commit()

def extraer_primeros_dos_digitos(num_cuenta: str) -> Optional[int]:
    if pd.isna(num_cuenta):
        return None
    num_str = str(num_cuenta).strip()
    match = re.match(r"(\d{2})", num_str)
    if match:
        return int(match.group(1))
    return None

def semestre_desde_num_cuenta(num_cuenta: str) -> Optional[str]:
    digitos = extraer_primeros_dos_digitos(num_cuenta)
    if digitos and digitos in SEMESTRE_MAP:
        return SEMESTRE_MAP[digitos]
    return None

def add_autor_relacion(session, libro_id, autor_id):
    with session.no_autoflush:
        existe = session.query(libros_autores).filter_by(
            libro_id=libro_id, autor_id=autor_id
        ).first()
    if not existe:
        session.add(libros_autores(libro_id=libro_id, autor_id=autor_id, orden=1))

def add_keyword_relacion(session, libro_id, keyword_id):
    with session.no_autoflush:
        existe = session.query(libros_keywords).filter_by(
            libro_id=libro_id, keyword_id=keyword_id
        ).first()
    if not existe:
        session.add(libros_keywords(libro_id=libro_id, keyword_id=keyword_id))

def get_col_value(row, posibles_nombres, default=None):
    for nombre in posibles_nombres:
        if nombre in row.index and pd.notna(row[nombre]) and str(row[nombre]).strip():
            return str(row[nombre]).strip()
    return default

# -----------------------------------------------------------------------------
# PROCESAMIENTO DEL CATÁLOGO DE BIBLIOTECA
# -----------------------------------------------------------------------------
def procesar_catalogo(csv_path: str, session: Session):
    logger.info("Iniciando migración del catálogo de biblioteca...")
    df = pd.read_csv(csv_path, encoding="utf-8-sig", keep_default_na=False)
    logger.info(f"Columnas: {list(df.columns)}")
    total_filas = len(df)
    logger.info(f"Total de filas: {total_filas}")

    stats = {
        "autores_creados": 0,
        "editoriales_creadas": 0,
        "clasificaciones_creadas": 0,
        "keywords_creadas": 0,
        "libros_creados": 0,
        "libros_omitidos_por_duplicado": 0,
        "errores": 0,
    }

    cache_autores = {}
    cache_editoriales = {}
    cache_clasificaciones = {}
    cache_keywords = {}

    for idx, row in df.iterrows():
        # Iniciar savepoint para esta fila
        savepoint = session.begin_nested()
        try:
            # ---------- Editorial ----------
            editorial_nombre = get_col_value(row, ['editorial_normalizada', 'editorial', 'Editorial'])
            editorial = None
            if editorial_nombre:
                try:
                    editorial_norm = normalize_text(editorial_nombre)
                    if editorial_norm not in cache_editoriales:
                        editorial = get_or_create_editorial(session, editorial_nombre)
                        cache_editoriales[editorial_norm] = editorial
                        stats["editoriales_creadas"] += 1
                    else:
                        editorial = cache_editoriales[editorial_norm]
                except Exception as e:
                    logger.warning(f"Fila {idx}: Error al procesar editorial '{editorial_nombre}': {e}")

            # ---------- Clasificación ----------
            clasif_str = get_col_value(row, ['clasificacion', 'Clasificacion'])
            clasificacion = None
            if clasif_str:
                try:
                    clasif_norm = normalize_text(clasif_str)
                    if clasif_norm not in cache_clasificaciones:
                        clasificacion = get_or_create_clasificacion(session, clasif_str)
                        if clasificacion:
                            cache_clasificaciones[clasif_norm] = clasificacion
                            stats["clasificaciones_creadas"] += 1
                    else:
                        clasificacion = cache_clasificaciones[clasif_norm]
                except Exception as e:
                    logger.warning(f"Fila {idx}: Error al procesar clasificación '{clasif_str}': {e}")

            # ---------- Libro ----------
            adquisicion_id = get_col_value(row, ['ficha_no', 'Ficha No', 'adquisicion_id'])
            if not adquisicion_id:
                adquisicion_id = f"AUTO_{idx}"
                logger.warning(f"Fila {idx}: ficha_no vacío, se asigna '{adquisicion_id}'")

            libro_existente = session.query(Libro).filter_by(adquisicion_id=adquisicion_id).first()
            if libro_existente:
                libro = libro_existente
                logger.info(f"Fila {idx}: Libro con adquisicion_id '{adquisicion_id}' ya existe, se procesarán relaciones.")
                stats["libros_omitidos_por_duplicado"] += 1
            else:
                titulo = get_col_value(row, ['titulo', 'Título', 'Titulo'])
                if not titulo:
                    titulo = "Sin título"

                isbn_issn = get_col_value(row, ['isbn/issn', 'ISBN/ISSN', 'isbn_issn'])
                isbn = None
                issn = None
                if isbn_issn:
                    if re.search(r"\d{4}-\d{4}", isbn_issn) or "issn" in isbn_issn.lower():
                        issn = isbn_issn
                    else:
                        isbn = isbn_issn

                año_str = get_col_value(row, ['fecha1', 'año_publicacion', 'Año'])
                año = None
                if año_str:
                    try:
                        año = int(float(año_str))
                    except:
                        pass

                url_imagen = get_col_value(row, ['url_imagen', 'URL imagen'])

                libro = Libro(
                    adquisicion_id=adquisicion_id,
                    titulo=titulo,
                    isbn=isbn,
                    issn=issn,
                    tipo=get_col_value(row, ['tipo', 'Tipo']),
                    año_publicacion=año,
                    resumen=get_col_value(row, ['resumen', 'Resumen']),
                    url_imagen=url_imagen,
                    clasificacion_id=clasificacion.clasificacion_id if clasificacion else None,
                    editorial_id=editorial.editorial_id if editorial else None,
                )
                session.add(libro)
                session.flush()
                stats["libros_creados"] += 1

            # ---------- Autores ----------
            autor_norm = get_col_value(row, ['autor_normalizado', 'autor', 'Autor'])
            if autor_norm:
                try:
                    autor_norm_key = normalize_text(autor_norm)
                    if autor_norm_key not in cache_autores:
                        autor = get_or_create_autor(session, autor_norm, autor_norm)
                        cache_autores[autor_norm_key] = autor
                        stats["autores_creados"] += 1
                    else:
                        autor = cache_autores[autor_norm_key]
                    add_autor_relacion(session, libro.libro_id, autor.autor_id)
                except Exception as e:
                    logger.warning(f"Fila {idx}: Error al procesar autor '{autor_norm}': {e}")

            # ---------- Keywords ----------
            keywords_str = get_col_value(row, ['keywords', 'Keywords', 'palabras_clave'])
            if keywords_str:
                keywords_list = split_keywords(keywords_str)
                for kw in keywords_list:
                    try:
                        kw_norm = normalize_text(kw)
                        if kw_norm not in cache_keywords:
                            keyword = get_or_create_keyword(session, kw)
                            cache_keywords[kw_norm] = keyword
                            stats["keywords_creadas"] += 1
                        else:
                            keyword = cache_keywords[kw_norm]
                        add_keyword_relacion(session, libro.libro_id, keyword.keyword_id)
                    except Exception as e:
                        logger.warning(f"Fila {idx}: Error al procesar keyword '{kw}': {e}")

            # Confirmar savepoint (éxito de la fila)
            savepoint.commit()

            # Progreso y commit periódico
            if (idx + 1) % 100 == 0:
                session.commit()
                logger.info(f"Procesadas {idx + 1} filas del catálogo...")

        except Exception as e:
            logger.error(f"Error en fila {idx}: {e}", exc_info=True)
            stats["errores"] += 1
            # Revertir solo esta fila
            savepoint.rollback()
            # Continuar con la siguiente

    # Commit final de lo que quede
    session.commit()
    logger.info("Migración del catálogo completada. Estadísticas:")
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")

# -----------------------------------------------------------------------------
# FUNCIONES PARA ALUMNOS Y PRÉSTAMOS (sin cambios)
# -----------------------------------------------------------------------------
# (Mantén las mismas funciones get_or_create_persona, get_or_create_usuario, get_or_create_alumno, procesar_historicos, verificar_conteos, main)
# Solo asegúrate de copiarlas desde tu script anterior. Por brevedad, no las repito aquí.
# Pero debes incluirlas completas en el archivo final.

# ... (pegar aquí las funciones de alumnos y préstamos, y el main)
# -----------------------------------------------------------------------------
def get_or_create_persona(session: Session, num_cta: str, nombre_normalizado: str) -> Persona:
    correo = f"{num_cta}{EMAIL_DOMAIN}"
    persona = session.query(Persona).filter_by(correo=correo).first()
    if not persona:
        persona = Persona(
            correo=correo,
            nombre=nombre_normalizado,
            fecha_creacion=datetime.now().date()
        )
        session.add(persona)
        session.flush()
    return persona

def get_or_create_usuario(session: Session, persona: Persona) -> Usuario:
    usuario = session.query(Usuario).filter_by(id_persona=persona.id_persona).first()
    if not usuario:
        hashed_pw = pwd_context.hash(DEFAULT_PASSWORD)
        usuario = Usuario(
            id_persona=persona.id_persona,
            password=hashed_pw,
            activo=True
        )
        session.add(usuario)
        session.flush()
    return usuario

def get_or_create_alumno(session: Session, persona: Persona, num_cta: str) -> Alumno:
    alumno = session.query(Alumno).filter_by(num_control=num_cta).first()
    if not alumno:
        semestre = semestre_desde_num_cuenta(num_cta)
        alumno = Alumno(
            id_persona=persona.id_persona,
            id_carrera=None,
            num_control=num_cta,
            semestre=semestre
        )
        session.add(alumno)
        session.flush()
    return alumno

def procesar_historicos(csv_path: str, session: Session):
    logger.info("Iniciando migración de datos históricos...")
    df = pd.read_csv(csv_path, encoding="utf-8-sig", keep_default_na=False)
    total_filas = len(df)
    logger.info(f"Total de filas: {total_filas}")

    stats = {
        "personas_creadas": 0,
        "personas_existentes": 0,
        "usuarios_creados": 0,
        "usuarios_existentes": 0,
        "alumnos_creados": 0,
        "alumnos_existentes": 0,
        "prestamos_creados": 0,
        "prestamos_omitidos_libro_no_encontrado": 0,
        "errores": 0,
    }

    usuario_por_num_cta = {}
    libro_por_adquisicion = {}

    rol_alumno = session.query(Rol).filter_by(nombre="alumno").first()
    if not rol_alumno:
        logger.error("El rol 'alumno' no existe. Ejecutar ensure_roles primero.")
        return

    # Primera pasada: alumnos únicos
    alumnos_unicos = df[["No. Cuenta", "Usuario"]].drop_duplicates()
    logger.info(f"Alumnos únicos encontrados: {len(alumnos_unicos)}")

    for idx, row in alumnos_unicos.iterrows():
        try:
            num_cta = str(row["No. Cuenta"]).strip()
            nombre_completo = str(row["Usuario"]).strip()

            if not num_cta:
                logger.warning(f"Fila {idx}: Número de cuenta vacío, se omite.")
                continue

            nombre_normalizado = normalize_text(nombre_completo) if nombre_completo else "SIN NOMBRE"

            persona = get_or_create_persona(session, num_cta, nombre_normalizado)
            if session.is_modified(persona):
                stats["personas_creadas"] += 1
            else:
                stats["personas_existentes"] += 1

            usuario = get_or_create_usuario(session, persona)
            if session.is_modified(usuario):
                stats["usuarios_creados"] += 1
            else:
                stats["usuarios_existentes"] += 1

            # Asignar rol de alumno si no tiene
            usuario_rol_existente = session.query(UsuarioRol).filter_by(
                id_usuario=usuario.id_usuario,
                id_rol=rol_alumno.id_rol
            ).first()
            if not usuario_rol_existente:
                session.add(UsuarioRol(id_usuario=usuario.id_usuario, id_rol=rol_alumno.id_rol))

            alumno = get_or_create_alumno(session, persona, num_cta)
            if session.is_modified(alumno):
                stats["alumnos_creados"] += 1
            else:
                stats["alumnos_existentes"] += 1

            usuario_por_num_cta[num_cta] = usuario.id_usuario

            if (idx + 1) % 100 == 0:
                session.commit()
                logger.info(f"Procesados {idx + 1} alumnos únicos...")

        except Exception as e:
            logger.error(f"Error procesando alumno único (fila {idx}): {e}", exc_info=True)
            stats["errores"] += 1
            session.rollback()
            continue

    session.commit()
    logger.info("Estadísticas de alumnos:")
    logger.info(f"  Personas creadas: {stats['personas_creadas']}, existentes: {stats['personas_existentes']}")
    logger.info(f"  Usuarios creados: {stats['usuarios_creados']}, existentes: {stats['usuarios_existentes']}")
    logger.info(f"  Alumnos creados: {stats['alumnos_creados']}, existentes: {stats['alumnos_existentes']}")

    # Segunda pasada: préstamos
    logger.info("Procesando préstamos históricos...")
    for idx, row in df.iterrows():
        try:
            num_cta = str(row["No. Cuenta"]).strip()
            adq_id = str(row["No_adquisicion"]).strip()

            if not num_cta or not adq_id:
                logger.warning(f"Fila {idx}: Número de cuenta o adquisición vacío, se omite.")
                continue

            id_usuario = usuario_por_num_cta.get(num_cta)
            if not id_usuario:
                logger.warning(f"Fila {idx}: Usuario con cuenta {num_cta} no encontrado.")
                stats["prestamos_omitidos_libro_no_encontrado"] += 1
                continue

            if adq_id in libro_por_adquisicion:
                libro_id = libro_por_adquisicion[adq_id]
            else:
                libro = session.query(Libro).filter_by(adquisicion_id=adq_id).first()
                if libro:
                    libro_id = libro.libro_id
                    libro_por_adquisicion[adq_id] = libro_id
                else:
                    logger.warning(f"Fila {idx}: Libro con adquisicion_id '{adq_id}' no encontrado.")
                    stats["prestamos_omitidos_libro_no_encontrado"] += 1
                    continue

            prestamo_existente = session.query(Prestamo).filter_by(
                usuario_id=id_usuario,
                libro_id=libro_id
            ).first()
            if not prestamo_existente:
                session.add(Prestamo(usuario_id=id_usuario, libro_id=libro_id))
                stats["prestamos_creados"] += 1

            if (idx + 1) % 100 == 0:
                session.commit()
                logger.info(f"Procesadas {idx + 1} filas de préstamos...")

        except Exception as e:
            logger.error(f"Error procesando préstamo fila {idx}: {e}", exc_info=True)
            stats["errores"] += 1
            session.rollback()
            continue

    session.commit()
    logger.info("Migración de datos históricos completada. Estadísticas finales:")
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")

# -----------------------------------------------------------------------------
# VERIFICACIÓN FINAL
# -----------------------------------------------------------------------------
def verificar_conteos(session: Session):
    modelos = [
        Persona, Usuario, Alumno, Rol, UsuarioRol,
        Autor, Editorial, Clasificacion, Keyword, Libro,
        Prestamo
    ]
    logger.info("=== VERIFICACIÓN FINAL DE REGISTROS ===")
    for model in modelos:
        try:
            count = session.query(model).count()
            logger.info(f"{model.__tablename__}: {count}")
        except Exception as e:
            logger.error(f"Error contando {model.__tablename__}: {e}")

# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------
def main():
    logger.info("Iniciando proceso de migración")
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    try:
        # Crear tablas si no existen
        Base.metadata.create_all(bind=engine)
        logger.info("Tablas verificadas/creadas")

        # Asegurar roles básicos
        ensure_roles(session)
        logger.info("Roles básicos asegurados")

        # Migrar catálogo de biblioteca
        procesar_catalogo("biblioteca_enriquecida.csv", session)

        # Migrar datos históricos
        procesar_historicos("datos_historicos.csv", session)

        # Verificación final
        verificar_conteos(session)

        logger.info("Migración completada exitosamente")

    except Exception as e:
        logger.error(f"Error fatal durante la migración: {e}", exc_info=True)
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == "__main__":
    main()