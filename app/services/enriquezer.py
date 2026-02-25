#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Enriquecedor de catálogo bibliotecario usando Google Books API y Open Library.
Autor: Asistente IA
Fecha: 2025
"""

import pandas as pd
import requests
import json
import time
import os
import re
from urllib.parse import quote

# ============================================================
# CONFIGURACIÓN
# ============================================================
CSV_ENTRADA = "libros.csv"          # Nombre del archivo de entrada
CSV_SALIDA  = "biblioteca_enriquecida.csv"
CACHE_FILE  = "cache_api.json"
SLEEP_TIME  = 0                  # Segundos entre consultas (para no saturar API)
USAR_OPEN_LIBRARY_COMO_FALLBACK = True    # Si Google no encuentra, probar Open Library

# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def limpiar_isbn(isbn_str):
    """Extrae solo dígitos y X (para ISBN-10) de una cadena."""
    if pd.isna(isbn_str) or not isbn_str:
        return None
    # Eliminar posibles prefijos como "ISBN" o guiones
    limpio = re.sub(r'[^0-9X]', '', str(isbn_str).upper())
    # Validar longitud: 10 o 13 dígitos (con X solo en 10)
    if len(limpio) == 10 or len(limpio) == 13:
        return limpio
    return None

def normalizar_autor(autor_str):
    """
    Convierte de "APELLIDO, NOMBRE" a "Nombre Apellido".
    Si no tiene coma, devuelve el original con primera letra mayúscula en cada palabra.
    """
    if pd.isna(autor_str) or not autor_str:
        return ""
    autor = autor_str.strip()
    if ',' in autor:
        partes = autor.split(',', 1)
        apellido = partes[0].strip().title()
        nombre = partes[1].strip().title() if len(partes) > 1 else ""
        return f"{nombre} {apellido}".strip()
    else:
        # Si no hay coma, solo aplicar title() a cada palabra
        return ' '.join(p.capitalize() for p in autor.split())

def normalizar_editorial(edit_str):
    """Convierte editorial a formato título (primera letra mayúscula por palabra)."""
    if pd.isna(edit_str) or not edit_str:
        return ""
    return ' '.join(p.capitalize() for p in edit_str.split())

def cargar_cache():
    """Carga el archivo de caché o devuelve un dict vacío."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def guardar_cache(cache):
    """Guarda el caché en disco."""
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def buscar_google_books(isbn=None, titulo=None, autor=None):
    """
    Consulta Google Books API.
    Retorna el diccionario 'volumeInfo' si encuentra algo, o None.
    """
    if isbn:
        query = f"isbn:{isbn}"
    elif titulo and autor:
        query = f"intitle:{quote(titulo)}+inauthor:{quote(autor)}"
    elif titulo:
        query = f"intitle:{quote(titulo)}"
    else:
        return None

    url = f"https://www.googleapis.com/books/v1/volumes?q={query}&maxResults=1"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get('totalItems', 0) > 0:
                return data['items'][0].get('volumeInfo', {})
        else:
            print(f"  ⚠️ Google Books error {resp.status_code}")
    except Exception as e:
        print(f"  ⚠️ Excepción en Google Books: {e}")
    return None

def buscar_open_library(isbn=None, titulo=None, autor=None):
    """
    Consulta Open Library API (respaldo).
    Devuelve un dict con campos similares a volumeInfo o None.
    """
    # Open Library tiene endpoints diferentes: por ISBN es más directo
    if isbn:
        url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}&format=json&jscmd=data"
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                key = f"ISBN:{isbn}"
                if key in data:
                    return transformar_openlib_a_volumeinfo(data[key])
        except:
            pass
    # Si no hay ISBN, se podría buscar por título pero es más complejo (requiere /search.json)
    # Por simplicidad, en esta versión solo usamos Open Library para ISBN.
    return None

def transformar_openlib_a_volumeinfo(ol_data):
    """Convierte la respuesta de Open Library a un formato similar a volumeInfo de Google."""
    volume = {}
    if 'title' in ol_data:
        volume['title'] = ol_data['title']
    if 'authors' in ol_data:
        volume['authors'] = [a['name'] for a in ol_data['authors']]
    if 'publishers' in ol_data:
        volume['publisher'] = ol_data['publishers'][0]['name']
    if 'publish_date' in ol_data:
        volume['publishedDate'] = ol_data['publish_date']
    if 'description' in ol_data:   # Open Library a veces tiene descripción en 'description'
        volume['description'] = ol_data.get('description', {}).get('value', '') if isinstance(ol_data.get('description'), dict) else ol_data.get('description', '')
    if 'subjects' in ol_data:
        volume['categories'] = [s['name'] for s in ol_data['subjects']]
    if 'cover' in ol_data:
        volume['imageLinks'] = {'thumbnail': ol_data['cover'].get('small', '')}
    return volume

def extraer_camdesde_volumeinfo(vol):
    """Extrae los campos que nos interesan de un volumeInfo de Google Books."""
    desc = vol.get('description', '')
    if isinstance(desc, dict):  # a veces description viene como objeto con 'text'
        desc = desc.get('text', '')
    keywords = ', '.join(vol.get('categories', []))
    autores = vol.get('authors', [])
    if autores:
        autor_norm = '; '.join(autores)  # separamos por ; si hay varios
    else:
        autor_norm = ''
    editorial = vol.get('publisher', '')
    fecha_pub = vol.get('publishedDate', '')
    imagen = vol.get('imageLinks', {}).get('thumbnail', '')
    return {
        'resumen': desc,
        'keywords': keywords,
        'autor_normalizado': autor_norm,
        'editorial_normalizada': editorial,
        'fecha_publicacion': fecha_pub,
        'url_imagen': imagen
    }

# ============================================================
# PROCESAMIENTO PRINCIPAL
# ============================================================

def main():
    print("📚 Iniciando enriquecimiento de catálogo...")

    # Cargar caché
    cache = cargar_cache()
    print(f"📦 Caché cargada con {len(cache)} entradas.")

    # Leer CSV
    try:
        df = pd.read_csv(CSV_ENTRADA, encoding='utf-8')
    except UnicodeDecodeError:
        print("⚠️ Error con utf-8, intentando con latin1...")
        df = pd.read_csv(CSV_ENTRADA, encoding='latin1')

    # Crear columnas nuevas si no existen
    nuevas_cols = ['resumen', 'keywords', 'autor_normalizado', 'editorial_normalizada', 'url_imagen']
    for col in nuevas_cols:
        if col not in df.columns:
            df[col] = ''

    total = len(df)
    print(f"📄 Total registros: {total}")

    for idx, row in df.iterrows():
        print(f"\n🔍 Procesando registro {idx+1}/{total} (ficha_no: {row.get('ficha_no', 'N/A')})")

        # Obtener campos relevantes
        isbn_raw = row.get('isbn/issn', None)
        titulo = row.get('titulo', None)
        autor_raw = row.get('autor', None)

        # Limpiar ISBN
        isbn_limpio = limpiar_isbn(isbn_raw) if pd.notna(isbn_raw) else None

        # Generar clave de caché
        if isbn_limpio:
            cache_key = f"isbn:{isbn_limpio}"
        elif titulo and pd.notna(titulo) and titulo.strip():
            # Limitar longitud de título para clave (por si es muy largo)
            titulo_short = titulo.strip()[:100]
            autor_short = autor_raw.strip()[:50] if pd.notna(autor_raw) else ''
            cache_key = f"title:{titulo_short}|author:{autor_short}"
        else:
            print("  ⚠️ Sin ISBN ni título, se omite.")
            continue

        # Verificar caché
        if cache_key in cache:
            print("  ✔ Usando datos desde caché.")
            datos = cache[cache_key]
        else:
            print("  🌐 Consultando APIs...")
            datos = None
            vol = None

            # 1. Intentar con ISBN (si existe)
            if isbn_limpio:
                vol = buscar_google_books(isbn=isbn_limpio)
                if not vol and USAR_OPEN_LIBRARY_COMO_FALLBACK:
                    print("  ↪ Google no encontró, probando Open Library...")
                    vol = buscar_open_library(isbn=isbn_limpio)

            # 2. Si no hay ISBN o no se encontró, buscar por título+autor
            if not vol and titulo and pd.notna(titulo) and titulo.strip():
                autor_busqueda = autor_raw if pd.notna(autor_raw) else None
                vol = buscar_google_books(titulo=titulo.strip(), autor=autor_busqueda)
                # (Opcional: también se podría probar Open Library por título, pero es más complejo)

            if vol:
                datos = extraer_camdesde_volumeinfo(vol)
                print(f"  ✅ Encontrado: {vol.get('title', '')[:60]}")
            else:
                print("  ❌ No se encontró información.")
                datos = {k: '' for k in nuevas_cols}  # vacío

            # Guardar en caché
            cache[cache_key] = datos
            guardar_cache(cache)

            # Pausa para respetar límites de API
            time.sleep(SLEEP_TIME)

        # Asignar al DataFrame
        if datos:
            for col in nuevas_cols:
                df.at[idx, col] = datos.get(col, '')

        # También podemos normalizar autor y editorial originales (opcional)
        if pd.notna(row.get('autor')):
            df.at[idx, 'autor_normalizado'] = normalizar_autor(row['autor'])
        if pd.notna(row.get('editorial')):
            df.at[idx, 'editorial_normalizada'] = normalizar_editorial(row['editorial'])

    # Guardar resultado
    df.to_csv(CSV_SALIDA, index=False, encoding='utf-8')
    print(f"\n✅ Proceso completado. Archivo guardado como: {CSV_SALIDA}")

if __name__ == "__main__":
    main()