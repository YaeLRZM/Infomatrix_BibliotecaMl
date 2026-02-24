import os
import requests
import logging
from typing import Dict, List, Optional, Set
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from app.models.libro import Autor,LibroAutor,LibroPortada,Libro,LibroGenero,Genero,Editorial

import uuid
from app.core.config import settings


# Configuración de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# --- Importa tus modelos (ajusta la ruta según tu proyecto) ---
# from app.database.base import Base
# from app.models import Libro, Autor, Editorial, Genero, LibroAutor, LibroGenero, LibroPortada
# Nota: Si no tienes el modelo Editorial, créalo aquí mismo o ajusta.
# Por simplicidad, asumimos que existe una tabla 'editoriales' con columnas: editorial_id, nombre.
# Para este script, crearemos un modelo mínimo de Editorial si no existe.

from sqlalchemy import Column, String, Text, Date, Numeric, Boolean, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

# Configuración de la base de datos (ajusta la URL)
engine = create_engine(settings.DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

# Configuración de la API de Google Books
GOOGLE_BOOKS_API_KEY = os.getenv('GOOGLE_BOOKS_API_KEY', '')  # Opcional
BASE_URL = 'https://www.googleapis.com/books/v1/volumes'

# Términos de búsqueda para obtener variedad de libros (puedes ampliar)
SEARCH_QUERIES = [
    'science', 'history', 'business',
    'programming', 'art','Computers', 'psychology', 'social science'
]

# Número objetivo de libros
TARGET_BOOKS = 10000
BATCH_SIZE = 100  # Número de libros a insertar por lote (commit cada BATCH_SIZE)

def fetch_books_from_api(query: str, start_index: int = 0, max_results: int = 40) -> Optional[Dict]:
    """
    Realiza una consulta a la API de Google Books y devuelve el JSON.
    """
    params = {
        'q': query,
        'startIndex': start_index,
        'maxResults': max_results,
        'printType': 'books',
        'projection': 'full'
    }
    if GOOGLE_BOOKS_API_KEY:
        params['key'] = GOOGLE_BOOKS_API_KEY

    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching books for query '{query}' at index {start_index}: {e}")
        return None

def extract_isbn(industry_identifiers: List[Dict]) -> tuple:
    """
    Extrae ISBN_10 y ISBN_13 de la lista de identificadores.
    Retorna (isbn10, isbn13)
    """
    isbn10 = None
    isbn13 = None
    for id_obj in industry_identifiers or []:
        id_type = id_obj.get('type')
        identifier = id_obj.get('identifier')
        if id_type == 'ISBN_10':
            isbn10 = identifier
        elif id_type == 'ISBN_13':
            isbn13 = identifier
    return isbn10, isbn13

def extract_author_data(author_names: List[str]) -> List[Dict]:
    """
    A partir de una lista de nombres de autores, genera una lista de diccionarios
    con los datos mínimos para crear un autor (puedes enriquecer después).
    """
    authors = []
    for name in author_names:
        # Podrías separar nombre y apellidos si quieres, pero aquí simplificamos
        authors.append({
            'nombre': name.strip(),
            'nombre_completo': name.strip(),
            # Otros campos podrían ser null
        })
    return authors

def extract_genre_data(categories: List[str]) -> List[Dict]:
    """
    Convierte categorías de Google Books en géneros.
    """
    genres = []
    for cat in categories:
        genres.append({
            'nombre': cat.strip(),
            'descripcion': f'Categoría importada de Google Books: {cat}',
        })
    return genres

def get_or_create_author(session: Session, author_data: Dict, cache: Dict) -> Autor:
    """
    Busca un autor por nombre en caché o en BD, si no existe lo crea y lo añade a caché.
    Retorna el objeto Autor.
    """
    nombre = author_data['nombre']
    if nombre in cache:
        return cache[nombre]

    autor = session.query(Autor).filter_by(nombre=nombre).first()
    if not autor:
        autor = Autor(**author_data)
        session.add(autor)
        session.flush()  # Para obtener el ID
        logger.debug(f"Created new author: {nombre}")
    cache[nombre] = autor
    return autor

def get_or_create_editorial(session: Session, nombre: str, cache: Dict) -> Optional[Editorial]:
    """
    Similar a autores, para editoriales.
    """
    if not nombre:
        return None
    if nombre in cache:
        return cache[nombre]

    editorial = session.query(Editorial).filter_by(nombre=nombre).first()
    if not editorial:
        editorial = Editorial(nombre=nombre)
        session.add(editorial)
        session.flush()
        logger.debug(f"Created new editorial: {nombre}")
    cache[nombre] = editorial
    return editorial

def get_or_create_genero(session: Session, genero_data: Dict, cache: Dict) -> Genero:
    """
    Similar a autores, para géneros.
    """
    nombre = genero_data['nombre']
    if nombre in cache:
        return cache[nombre]

    genero = session.query(Genero).filter_by(nombre=nombre).first()
    if not genero:
        genero = Genero(**genero_data)
        session.add(genero)
        session.flush()
        logger.debug(f"Created new genre: {nombre}")
    cache[nombre] = genero
    return genero

def process_book_item(item: Dict, session: Session, author_cache: Dict, editorial_cache: Dict, genre_cache: Dict) -> Optional[Libro]:
    """
    Procesa un ítem de libro del JSON, crea o recupera entidades relacionadas,
    y retorna el objeto Libro listo para ser añadido a la sesión.
    Si el libro ya existe (por google_books_id), retorna None.
    """
    volume_info = item.get('volumeInfo', {})
    google_id = item.get('id')
    if not google_id:
        return None

    # Verificar si el libro ya existe por google_books_id
    existing = session.query(Libro).filter_by(google_books_id=google_id).first()
    if existing:
        logger.debug(f"Book {google_id} already exists. Skipping.")
        return None

    # Título (obligatorio)
    titulo = volume_info.get('title')
    if not titulo:
        return None

    # Subtítulo
    subtitulo = volume_info.get('subtitle')

    # Autores
    author_names = volume_info.get('authors', [])
    autores_objs = []
    for idx, auth_data in enumerate(extract_author_data(author_names)):
        autor = get_or_create_author(session, auth_data, author_cache)
        autores_objs.append((autor, idx+1))  # guardamos (autor, orden)

    # Autor principal (primero de la lista, si hay)
    autor_principal = autores_objs[0][0] if autores_objs else None

    # Editorial
    editorial_nombre = volume_info.get('publisher')
    editorial_obj = get_or_create_editorial(session, editorial_nombre, editorial_cache) if editorial_nombre else None

    # Fecha publicación
    fecha_pub_str = volume_info.get('publishedDate')
    fecha_publicacion = None
    if fecha_pub_str:
        try:
            # Google Books puede devolver solo año, o año-mes, o completo
            if len(fecha_pub_str) == 4:
                from datetime import date
                fecha_publicacion = date(int(fecha_pub_str), 1, 1)
            else:
                # Intentar parsear formato ISO
                from dateutil import parser
                fecha_publicacion = parser.parse(fecha_pub_str).date()
        except:
            pass
  
    # ISBNs
    industry_ids = volume_info.get('industryIdentifiers', [])
    isbn10, isbn13 = extract_isbn(industry_ids)

    # Descripción / sinopsis
    descripcion = volume_info.get('description')
    sinopsis = descripcion  # por simplicidad
    # Páginas
    paginas = volume_info.get('pageCount')

    # Idioma
    idioma = volume_info.get('language')

    # Categorías (géneros)
    categories = volume_info.get('categories', [])
    generos_objs = []
    for cat_data in extract_genre_data(categories):
        genero = get_or_create_genero(session, cat_data, genre_cache)
        generos_objs.append(genero)

    # Portadas
    image_links = volume_info.get('imageLinks', {})
    portadas_data = []
    for size, url in image_links.items():
        # size puede ser 'smallThumbnail', 'thumbnail', etc.
        tamano_map = {
            'smallThumbnail': 'pequena',
            'thumbnail': 'mediana',
            'small': 'mediana',
            'medium': 'grande',
            'large': 'grande',
            'extraLarge': 'grande'
        }
        tipo_map = {
            'smallThumbnail': 'thumbnail',
            'thumbnail': 'thumbnail',
            'small': 'small',
            'medium': 'medium',
            'large': 'large',
            'extraLarge': 'large'
        }
        portadas_data.append({
            'url_portada': url,
            'tamano': tamano_map.get(size, 'mediana'),
            'tipo': tipo_map.get(size, size),
            'es_principal': (size == 'thumbnail')  # por ejemplo
        })

    # Crear el objeto Libro
    libro = Libro(
        google_books_id=google_id,
        isbn=isbn10,
        isbn13=isbn13,
        titulo=titulo,
        subtitulo=subtitulo,
        autor_principal=autor_principal,
        editorial=editorial_obj,
        descripcion=descripcion,
        sinopsis=sinopsis,
        paginas=paginas,
        idioma=idioma,
        fecha_publicacion=fecha_publicacion,
        fuente_datos='api',
        verificado=False,
        activo=True
    )
    session.add(libro)
    session.flush()  # para obtener libro_id

    # Ahora crear relaciones muchos a muchos
    for autor, orden in autores_objs:
        libro_autor = LibroAutor(
            libro_id=libro.libro_id,
            autor_id=autor.autor_id,
            tipo_autor='principal' if orden == 1 else 'coautor',
            orden=orden
        )
        session.add(libro_autor)

    for genero in generos_objs:
        libro_genero = LibroGenero(
            libro_id=libro.libro_id,
            genero_id=genero.genero_id,
            fuente='api'
        )
        session.add(libro_genero)

    for portada in portadas_data:
        portada_obj = LibroPortada(
            libro_id=libro.libro_id,
            **portada
        )
        session.add(portada_obj)

    logger.debug(f"Processed book: {titulo}")
    return libro

def load_books():
    """
    Función principal que orquesta la descarga y carga de libros.
    """
    # Crear sesión
    session = SessionLocal()
    try:
        # Cachés
        author_cache = {}
        editorial_cache = {}
        genre_cache = {}

        # Precargar autores, editoriales y géneros existentes en caché
        for autor in session.query(Autor).all():
            author_cache[autor.nombre] = autor
        for editorial in session.query(Editorial).all():
            editorial_cache[editorial.nombre] = editorial
        for genero in session.query(Genero).all():
            genre_cache[genero.nombre] = genero

        logger.info(f"Loaded {len(author_cache)} existing authors, {len(editorial_cache)} editorials, {len(genre_cache)} genres.")

        total_processed = 0
        total_errors = 0
        batch_counter = 0

        # Iterar sobre cada término de búsqueda
        for query in SEARCH_QUERIES:
            if total_processed >= TARGET_BOOKS:
                break

            start_index = 0
            max_results = 40  # Google Books permite hasta 40 por página

            while total_processed < TARGET_BOOKS:
                logger.info(f"Fetching query '{query}' startIndex={start_index}")
                data = fetch_books_from_api(query, start_index, max_results)
                if not data:
                    break

                items = data.get('items', [])
                total_items = data.get('totalItems', 0)
                if not items:
                    logger.info(f"No more items for query '{query}'")
                    break

                for item in items:
                    try:
                        libro = process_book_item(item, session, author_cache, editorial_cache, genre_cache)
                        if libro:
                            total_processed += 1
                            batch_counter += 1
                    except Exception as e:
                        logger.error(f"Error processing item {item.get('id')}: {e}")
                        total_errors += 1
                        session.rollback()  # rollback this item's partial changes
                        continue

                    # Commit por lotes
                    if batch_counter >= BATCH_SIZE:
                        session.commit()
                        logger.info(f"Committed batch of {batch_counter} books. Total so far: {total_processed}")
                        batch_counter = 0
                        # Limpiar la sesión para liberar memoria (opcional)
                        session.expunge_all()

                # Avanzar al siguiente lote de API
                start_index += max_results
                if start_index >= total_items or start_index >= 200:  # Google Books no devuelve más de 200-500 páginas
                    break

                # Pequeña pausa para no saturar la API
                import time
                time.sleep(0.5)

        # Commit final del lote restante
        if batch_counter > 0:
            session.commit()
            logger.info(f"Final commit of {batch_counter} books. Total processed: {total_processed}")

        logger.info(f"Loading completed. Total books processed: {total_processed}, errors: {total_errors}")

    except Exception as e:
        logger.error(f"Fatal error: {e}")
        session.rollback()
    finally:
        session.close()

if __name__ == '__main__':
    load_books()